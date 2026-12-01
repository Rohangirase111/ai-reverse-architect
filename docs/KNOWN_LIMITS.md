# Known limits of AI Reverse Architect

This project is a student prototype. These limits are real and must be stated in the report and the viva.

## What the tool does not prove

- It reads public text and files only. It is not a penetration test.
- No code from the repository is run. No website is tested or attacked.
- Each finding is a potential concern to check, not a confirmed problem.

## Limits of the analysis

- The validator accepts internal evidence IDs (for example ev_repo_1) as sources. Readable sources are shown in the report, but the validator does not require them. Website items now cite the page URL. Older saved runs may still show internal IDs.
- Repository overview, glossary and beginner checklist are not labelled item by item. The validator passes them without a per-item label.
- Some architecture items come from the list of file names, not from the file contents. The agent reads only a small set of files (up to 8 files, 100,000 bytes each, 40,000 characters total).
- Items marked "unknown" may have no linked source. That is the model output shown as it is.
- The AI can still make mistakes. The student must check every claim.

## Website reading limits

- HTTP and HTTPS only. Private and internal addresses are blocked.
- robots.txt is checked before a page is read.
- Pages behind a login, CAPTCHA or anti-bot check are not read. On 401, 403 or 429 responses, reading stops.
- Time limit 10 seconds. Page size limit 1 MB. Up to 3 redirects.

## Product limits

- Not built: PDF and ZIP export, full UML generator, full OpenAPI generator, SQL generation, comparison mode, RAG with ChromaDB, Playwright, Ollama.
- The older "Analysis history" page keeps history only for the current session. The Multi-agent page saves runs per user.
- Deleting your data from inside the app is not built. The privacy notice says so.
- Each user may run 5 agent analyses per 24 hours. Failed runs count.

## Hosting limits

- Local data is stored in SQLite. On a free host the data may reset when the server restarts.
- On Render's free tier the backend sleeps when idle. The first request can take 30 to 60 seconds.
- Anyone with the live link can use the Gemini free quota. The daily limit reduces this but does not remove it.

## Privacy

- Uploads and repository text may be sent to the Google Gemini API.
- Do not upload confidential or private material.
- The demo account password is public on purpose, so teachers can test the app. It is not a real account.