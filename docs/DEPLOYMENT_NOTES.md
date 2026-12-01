# Deployment notes

## Status (labelled honestly)

- Backend deployed on Render: https://ai-reverse-architect.onrender.com
  - Health check: /health returns {"status":"healthy"} (OBSERVED)
  - CORS allows the Vercel site (OBSERVED with a curl check)
- Frontend deployed on Vercel: https://ai-reverse-architect.vercel.app
  - Login page and account creation reach the dashboard (OBSERVED by the developer)
- Live AI analysis on the deployed site: result recorded below after the test run.
  - Result: NOT YET RECORDED

## Hosting limits (free plans)

- Render free service sleeps when idle. The first request can take 30 to 60 seconds.
- Render free disk is not persistent. The SQLite database may reset when the server restarts.
- The demo account is created again on each start by the Render start command.
- Each user can run 5 analyses per 24 hours. Failed runs count toward the limit. Runs are refused before any Gemini call when the limit is reached.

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