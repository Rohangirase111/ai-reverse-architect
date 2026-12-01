"""Read one public web page: robots.txt first, then visible text only.

Limits: 10-second timeout, 1 MB maximum, 3 redirects, and each redirect is re-checked.
Stops (never bypasses) on 401, 403, and 429. Does not run JavaScript, so pages that
only build their text in a browser will show little text. The app reports that limit.
"""
import http.client
import urllib.error
import truststore
truststore.inject_into_ssl()

import urllib.request
from dataclasses import dataclass, field
from html.parser import HTMLParser
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

from backend.agents.safety import UnsafeAddressError, redact_secrets, validate_public_url

USER_AGENT = "AIReverseArchitect-Student/0.1"
TIMEOUT_SECONDS = 10
MAX_BYTES = 1_000_000
MAX_TEXT_CHARS = 6000
MAX_REDIRECTS = 3


class WebsiteReadError(Exception):
    """A readable message for the user, such as 'robots.txt does not allow reading this page.'"""


@dataclass
class WebsitePage:
    url: str
    title: str
    headings: list[str] = field(default_factory=list)
    text: str = ""


class _VisibleTextParser(HTMLParser):
    """Collects the title, headings, and visible text. Skips scripts, styles, and similar tags."""

    SKIP_TAGS = {"script", "style", "noscript", "svg", "template"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.headings: list[str] = []
        self.chunks: list[str] = []
        self._skip_depth = 0
        self._in_title = False
        self._heading_depth = 0
        self._heading_buffer: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP_TAGS:
            self._skip_depth += 1
        elif tag == "title":
            self._in_title = True
        elif tag in {"h1", "h2", "h3"}:
            self._heading_depth += 1
            self._heading_buffer = []

    def handle_endtag(self, tag):
        if tag in self.SKIP_TAGS and self._skip_depth > 0:
            self._skip_depth -= 1
        elif tag == "title":
            self._in_title = False
        elif tag in {"h1", "h2", "h3"} and self._heading_depth > 0:
            self._heading_depth -= 1
            heading = " ".join("".join(self._heading_buffer).split())
            if heading:
                self.headings.append(heading)

    def handle_data(self, data):
        if self._skip_depth:
            return
        if self._in_title:
            self.title += data
            return
        if self._heading_depth:
            self._heading_buffer.append(data)
        clean = " ".join(data.split())
        if clean:
            self.chunks.append(clean)


def html_to_page(url: str, html: str) -> WebsitePage:
    """Turn raw HTML into a title, headings, and visible text. Secrets are hidden."""
    parser = _VisibleTextParser()
    parser.feed(html)
    parser.close()
    text = " ".join(parser.chunks)
    return WebsitePage(
        url=url,
        title=" ".join(parser.title.split())[:200],
        headings=parser.headings[:30],
        text=redact_secrets(text)[:MAX_TEXT_CHARS],
    )


class _SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Checks every redirect target with the same safety rules as the first address."""

    max_redirections = MAX_REDIRECTS

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        validate_public_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


_opener = urllib.request.build_opener(_SafeRedirectHandler)


def _get(url: str) -> tuple[int, str, bytes]:
    """Fetch a URL and return (status, content type, body). 4xx and 5xx return their status."""
    request = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": "text/html, text/plain;q=0.9"},
    )
    try:
        with _opener.open(request, timeout=TIMEOUT_SECONDS) as response:
            status = response.status
            content_type = response.headers.get("Content-Type", "")
            body = response.read(MAX_BYTES + 1)
    except urllib.error.HTTPError as exc:
        return exc.code, "", b""
    except UnsafeAddressError as exc:
        raise WebsiteReadError(str(exc)) from exc
    except (urllib.error.URLError, OSError, http.client.HTTPException) as exc:
        raise WebsiteReadError("The site could not be reached.") from exc
    if len(body) > MAX_BYTES:
        raise WebsiteReadError("The page is larger than 1 MB, so it was not read.")
    return status, content_type, body


def _robots_allows(page_url: str) -> None:
    """Raise WebsiteReadError if robots.txt does not allow this page. Missing robots.txt means allowed."""
    parts = urlsplit(page_url)
    robots_url = f"{parts.scheme}://{parts.netloc}/robots.txt"
    try:
        status, _, body = _get(robots_url)
    except WebsiteReadError as exc:
        raise WebsiteReadError("robots.txt could not be checked, so the page was not read.") from exc
    if status == 404:
        return
    if status != 200:
        raise WebsiteReadError(f"robots.txt returned status {status}, so the page was not read.")
    parser = RobotFileParser()
    parser.parse(body.decode("utf-8", errors="replace").splitlines())
    if not parser.can_fetch(USER_AGENT, page_url):
        raise WebsiteReadError("robots.txt does not allow reading this page.")


def read_public_page(url: str) -> WebsitePage:
    """Read one public page. Raises UnsafeAddressError or WebsiteReadError with a readable message."""
    clean_url = validate_public_url(url)
    _robots_allows(clean_url)
    status, content_type, body = _get(clean_url)
    if status in (401, 403):
        raise WebsiteReadError(
            f"The site returned {status}, so reading stopped. Paste the page text instead."
        )
    if status == 429:
        raise WebsiteReadError("The site asked us to slow down (429). Try again later.")
    if status != 200:
        raise WebsiteReadError(f"The site returned status {status}, so the page was not read.")
    if "text/html" not in content_type.lower():
        raise WebsiteReadError("This address is not an HTML web page, so it cannot be read.")
    return html_to_page(clean_url, body.decode("utf-8", errors="replace"))


def page_to_evidence(page: WebsitePage) -> dict:
    """Turn the page into one evidence item with its address as the source."""
    lines = [f"Page title: {page.title or '(none found)'}"]
    if page.headings:
        lines.append("Headings: " + " | ".join(page.headings))
    lines.append("Visible text: " + page.text)
    return {
        "evidence_id": "ev_website_1",
        "source_type": "website",
        "description": "\n".join(lines)[:4000],
        "source_reference": page.url,
    }