# AI Reverse Architect

AI Reverse Architect is a college Generative AI project. It reads a PUBLIC website and/or a PUBLIC GitHub repository, then produces a design report that a student can use to understand how the system is built.

Five AI agents run as a LangGraph workflow:
1. Website Analysis Agent: reads public pages.
2. Repository and Code Analysis Agent: reads a small selection of public files.
3. Architecture Analyst: combines the evidence into a model.
4. Security and Edge-Case Reviewer: lists POTENTIAL concerns, never verified.
5. Validator: plain Python checks, no AI.

Every statement in the output shows a label (observed, inferred, or unknown) and a source.

## Live site

- Frontend (Vercel): https://ai-reverse-architect.vercel.app
- Backend (Render): https://ai-reverse-architect.onrender.com (health check: /health)
- Status of each part, and the result of the live analysis run, is recorded in docs/DEPLOYMENT_NOTES.md.
- The free backend sleeps when idle. The first request can take 30 to 60 seconds.
- On the live site, data may reset when the free server restarts. The demo account is created again at startup.
- The demo password is public. Everyone who uses it shares its daily run limit. Create your own account.
- Do not upload confidential material.

## What works

- Account registration, login, and logout (email and password).
- Multi-agent analysis from a public website URL, a public GitHub repository URL, or both.
- The agent trace, so you can see each step and whether it passed.
- Saved runs: each finished run is saved to your account and listed on the Multi-agent analysis page. Each account can start 5 runs in 24 hours.
- Report downloads: Markdown, JSON, and manifest.json, with Mermaid diagrams.
- Automated tests. Offline tests need no Gemini key and use a temporary database.

## What is not built yet

- Full UML, OpenAPI, and SQL generation.
- Users and journeys, business rules, and cost estimates (estimates would be labelled heuristic).
- Comparison with other apps.
- PDF and ZIP export.
- Deleting your account or saved runs from inside the app.
- Penetration testing. The security reviewer only reads public text and files.
- Figma input, RAG (ChromaDB), Playwright, and Ollama (not implemented).

## Requirements

- Windows 11 with PowerShell.
- Python 3.12.
- Node.js (the project uses npm.cmd).
- A Gemini API key from Google AI Studio (free tier).

## Install

From the project root, run these lines one at a time:

python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
copy .env.example .env

Open the .env file in a text editor and set GEMINI_API_KEY to your key. Never share this file.

## Run

Window 1, from the project root (keep it open):

python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000

Window 2, from the project root:

cd frontend
npm.cmd install
npm.cmd run dev
cd ..

Then open http://localhost:5173 in your browser.

## Demo account

From the project root:

python scripts\create_demo_user.py

Email: demo@reversearchitect.local
Password: demo-password-123

Demo data is labelled as demo. It is never shown as AI output.

## Deployment

The live site runs the backend on Render and the frontend on Vercel. Render's start command creates the demo account before the server starts. Environment variable names (not values) and the hosting limits are listed in docs/DEPLOYMENT_NOTES.md.

## Tests

From the project root:

python -m pytest tests -q

The tests use temporary databases, so they do not change storage/app.db.

## Data and resets

- Local data is stored in storage/app.db (SQLite). It may reset. Do not rely on it for anything you need to keep.
- On the live site, data may reset when the free server restarts.
- Screenshots you upload are stored in storage/uploads/.
- Saved runs are stored in the same database.
- Do not upload confidential material. See PRIVACY.md.

## Limits

- Each account can start 5 multi-agent runs in 24 hours. Failed runs count too.
- The Gemini free tier has a daily quota. Each agent run makes several Gemini calls.
- Only public pages and public GitHub files are read.
- Output is AI-generated and checked by rules. Read it critically and check the sources.
- See docs/KNOWN_LIMITS.md for the full list.