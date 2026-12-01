# Privacy notice

This notice explains what AI Reverse Architect stores, what it sends to outside services, and what you should not upload. It describes the app as it works now. It is written for a student project and is not legal advice.

## What the app stores

- **Your account:** email address, display name and a password hash. The password itself is never stored. The hash uses PBKDF2-SHA256 with 100,000 iterations.
- **Your sessions:** a login token is stored only as a SHA-256 hash. It expires after 24 hours.
- **Your saved runs:** the app name, description, the website and repository addresses you entered, and the report the app produced (trace, sections, labels, sources, the text read from screenshots and diagram code). Each run belongs to the account that created it, and other accounts cannot open it.
- **Your daily run count:** every multi-agent run counts against your daily limit, including runs that fail. The limit is 5 runs a day on a local install and 50 a day on the live site.
- **Uploaded screenshot files (older Analysis page only):** the older single Analysis page saves the image files you upload in a storage/uploads folder on the computer or server that runs the backend. On the live site that folder is on Render's temporary disk, so files may disappear when the service restarts. This page will be removed in a later update.

Where it is stored:

- Live site: accounts and saved runs are kept in a PostgreSQL database hosted by Neon.
- Local install: a SQLite file at storage/app.db on your own computer.

## Screenshots on the multi-agent page

- The multi-agent page does not save the image files. It sends them to Gemini so it can read the text and layout, then keeps only the text it read, in the saved run.
- Up to 10 screenshots, each up to 5 MB.
- The model's reading of a screenshot can be wrong. Check it against the image before you rely on it.

## What is sent to outside services

The app sends data to Google's Gemini API to produce the analysis. Depending on what you give it, this can include:

- the app name and description you typed;
- text read from the public website address you gave;
- text from up to 8 public files in the GitHub repository you gave (about 40,000 characters in total);
- screenshots you upload to the multi-agent page (see above).

Google processes this data under its own terms for the Gemini API. The app checks the model's answers against the sources, but the model can still make mistakes.

Hosting: the frontend runs on Vercel, the backend on Render and the database on Neon. These providers keep their own service logs and backups under their own policies.

## What the app reads from websites and repositories

- Only public web pages, over HTTP or HTTPS.
- It checks robots.txt before reading a page and stops if the site does not allow it.
- It does not log in, solve CAPTCHAs or bypass blocks. If a site returns 401, 403 or 429, the app stops.
- It never runs code from a repository. It reads text files only and skips build folders and virtual environments.
- The app tries to hide text that looks like a key or password. This is a pattern check, so it can miss some secrets.

## What you should not upload

- Confidential school or company material, or anything you are not allowed to share.
- Passwords, API keys, database connection strings, or personal data about other people.
- Anything you would not want Google to process.

The demo account listed in the README is public. Do not put private data into it.

## What you can and cannot do yet

- You can create an account, sign in and out, and open your own saved runs.
- You cannot yet delete your account, your saved runs or uploaded files inside the app. To ask for deletion, open an issue at https://github.com/Rohangirase111/ai-reverse-architect/issues.

## Not built yet

- Deleting accounts or saved runs inside the app.
- Exporting all of your data in one file.
- Security testing of the websites or repositories you analyse. The app is not a penetration test. Security items in a report are concerns to check, not confirmed findings.