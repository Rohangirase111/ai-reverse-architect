# Deployment notes

## Status (labelled honestly)

- Backend deployed on Render: https://ai-reverse-architect.onrender.com
  - Health check: /health returns {"status":"healthy"} (OBSERVED)
  - CORS allows the Vercel site (OBSERVED with a curl check)
- Frontend deployed on Vercel: https://ai-reverse-architect.vercel.app
  - Account creation reaches the dashboard (OBSERVED by the developer)
  - Demo account login works (OBSERVED by the developer)
- Live multi-agent analysis: WORKING ON THE LIVE SITE (run 4, OBSERVED by the developer)
  - Status complete, validator passed 18 checks, 0 problems
  - Known weaknesses are listed below

## Live run log (deployed site, developer's own account)

Run 1 (commit 938402c and earlier):
- Status shown: complete
- Repository agent: failed, the AI reply was not valid JSON (OBSERVED)
- Validator passed, because it did not check requested sources (OBSERVED). Fixed in dd1e553.

Run 2 (commit d236ece):
- Status shown: failed
- Repository agent: done on attempt 1, 2 files read (OBSERVED)
- Architecture analyst: failed. Required workflow step field "action" was missing after the retry (OBSERVED). Fixed in 5ab7905.
- Validator: problems found, "Architecture analysis is missing." (OBSERVED). The validator fix works.

Run 3 (after commit 5ab7905):
- Status shown: failed
- Architecture analyst: failed with "AI provider returned invalid JSON" (OBSERVED). Retry added in 5ac404a.

Run 4 (after commit 5ac404a):
- Status shown: complete
- Repository agent: done, 2 files read (OBSERVED)
- Website agent: done, 5 labelled items (OBSERVED)
- Architecture analyst: done on attempt 1. The first reply was not valid JSON, and the retry succeeded (OBSERVED)
- Security reviewer: done, 1 potential concern (pickle model loading, README) and 1 edge case, none verified (OBSERVED)
- Validator: passed, 18 checks, 0 problems (OBSERVED)

Daily runs used on this account: about 4 of 5. Check the saved runs list to confirm.

## Known weaknesses seen in run 4

- Features and Components are often labelled unknown or inferred, and their sources say "not linked to one source". The model lists them from the combined evidence but does not name the exact file for each one.
- Gemini sometimes returns invalid JSON. One retry fixes it in some runs (runs 3 and 4). If both attempts fail, the architecture step fails and the run is marked failed.
- The validator checks labels and source references. It does not check whether a feature is correct. A passed validation is a rule check, not proof of accuracy.
- Repository and website overview text is not labelled item by item (see docs/KNOWN_LIMITS.md).

## Hosting limits (free plans)

- Render free service sleeps when idle. The first request can take 30 to 60 seconds.
- Render free disk is not persistent. The SQLite database may reset when the server restarts.
- The demo account is re-created on each start by the Render start command.
- Each user can run 5 analyses per 24 hours. Failed runs count. Runs are refused before any Gemini call when the limit is reached.

## Environment variables (names only, no secret values)

Render:
- AI_PROVIDER = gemini
- GEMINI_MODEL = gemini-3.5-flash-lite
- GEMINI_API_KEY (set in the Render dashboard only, never in code or chat)
- CORS_ORIGINS = https://ai-reverse-architect.vercel.app
- PYTHON_VERSION = 3.12.10

Vercel:
- VITE_API_BASE_URL = https://ai-reverse-architect.onrender.com (Config type, Production). Vite reads it at build time, so redeploy after any change.

## Start command on Render

python scripts/create_demo_user.py; uvicorn backend.main:app --host 0.0.0.0 --port $PORT

## Demo account

- Email: demo@reversearchitect.local
- Password: demo-password-123
- The password is public in the README. Everyone who uses it shares its daily limit. Students should create their own account.

## Known limits and privacy

- See docs/KNOWN_LIMITS.md for what is not built and what is only partly done.
- See PRIVACY.md for what is stored and what is sent to the Gemini API.