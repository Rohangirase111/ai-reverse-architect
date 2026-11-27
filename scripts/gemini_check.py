"""Safe Gemini check. Prints only success or failure. Never prints the API key."""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

api_key = os.getenv("GEMINI_API_KEY", "")
model = os.getenv("GEMINI_MODEL", "")

if not api_key:
    print("FAIL: GEMINI_API_KEY is missing from .env")
    raise SystemExit(1)
if not model:
    print("FAIL: GEMINI_MODEL is missing from .env")
    raise SystemExit(1)

print(f"Model from .env: {model}")

try:
    from google import genai

    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model=model,
        contents="Reply with exactly one word: OK",
    )
    text = (response.text or "").strip()
    print(f"Reply: {text}")
    print("SUCCESS" if text else "FAIL: empty response")
except Exception as exc:
    # Remove the key from any error text before printing it
    message = str(exc).replace(api_key, "[REDACTED]")[:300]
    print(f"FAIL: {type(exc).__name__}: {message}")
    raise SystemExit(1)