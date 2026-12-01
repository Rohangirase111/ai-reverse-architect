# Deployment notes

## Status (labelled honestly)

- Backend deployed on Render: https://ai-reverse-architect.onrender.com
  - Health check: /health returns {"status":"healthy"} (OBSERVED)
  - CORS allows the Vercel site (OBSERVED with a curl check)
- Frontend deployed on Vercel: https://ai-reverse-architect.vercel.app
  - Account creation reaches the dashboard (OBSERVED by the developer)
  - Demo account login works (OBSERVED by the developer)
- Live multi-agent analysis: PARTLY WORKING (see the live run log below)
  - Website and repository readers work (OBSERVED)
  - Architecture analyst does not yet return a valid result on the live site (OBSERVED)

## Live run log (deployed site, developer's own account)

Run 1 (before the repository retry fix, commit 938402c and earlier):
- Status shown: complete
- Repository agent: failed, the AI reply was not valid JSON (OBSERVED)
- Website agent: done, 5 labelled items (OBSERVED)
- Validator: passed, because it did not check requested sources (OBSERVED). Fixed later.

Run 2 (after the repository retry fix, commit d236ece):
- Status shown: failed
- Repository agent: done on attempt 1, 2 files read (OBSERVED)
- Website agent: done, 4 labelled items (OBSERVED)
- Architecture analyst: failed. The AI reply was still missing the required field workflows steps action after the retry (OBSERVED)
- Security reviewer: done, 1 potential concern and 1 edge case, none verified (OBSERVED)
- Validator: problems found, "Architecture analysis is missing." (OBSERVED). The validator fix works.

Daily runs used on this account: 2 of 5 (from the saved run list).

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