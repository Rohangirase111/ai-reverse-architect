# Privacy notice

This notice explains what AI Reverse Architect stores and sends. It is written for students and testers.

## What is stored

- Account data: your name, your email address, and a password hash. The password itself is never stored. The hash uses PBKDF2-SHA256 with 100,000 iterations.
- Login sessions: a SHA-256 hash of your session token and an expiry time of 24 hours. The token itself is not stored.
- Saved agent runs: each finished multi-agent run is saved for your account. The saved result holds the report text, the sources read, and the agent trace. A run that fails is saved with no content, so it still counts toward your daily limit.
- Uploaded screenshots (Analysis page): saved in storage/uploads/ on the machine that runs the backend.

## What is sent to Google Gemini

- Text you enter (app name and description).
- Text read from the public website URL you give.
- Text read from the public GitHub files you give (a small selection of files, with secrets redacted where the code can detect them).
- Uploaded screenshots, when they are used in an analysis.

Google processes this content under its Gemini API terms. This project does not control how Google handles it.

## Daily limit

Each account can start 5 multi-agent runs in 24 hours. Failed runs count too. The limit exists because each run uses your Gemini quota.

## Deleting your data

- Deleting your account, your saved runs, and your uploads from inside the app is NOT built yet. Until it is, ask the project owner to delete them for you.

## Rules for students

- Use only public websites and public repositories.
- Do not upload confidential, personal, or private material. This includes passwords, API keys, customer data, and company documents.
- Do not paste your own Gemini API key into the app. The key belongs only in the .env file.
- Output is AI-generated. Check the sources before you rely on it.

## Public use

If the app is put on the internet, this notice must be updated to name the hosting services and where they are located.