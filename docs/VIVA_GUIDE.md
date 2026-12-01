# Viva guide: AI Reverse Architect

Answers are based on the code in this repository. Check the file named in each answer before you rely on it.

## Project basics

1. What does the project do?
It reads a public website and/or a public GitHub repository and produces a plain-English design report: overview, file guide, architecture items, security concerns and a validation result. Each claim shows a label and a source.

2. Who is it for?
Students and junior developers who need to understand an existing application.

3. What are the inputs and outputs?
Inputs: an app name, an optional description, an optional website URL, and an optional GitHub repository URL. At least one URL is needed. Outputs: the results on the page and downloads in Markdown, JSON and a manifest.

4. Why is a missing source not an error?
The blueprint allows either source alone. The trace records the skipped branch, so the report says what was not read.

5. What does "observed", "inferred", "unknown" and "recommended" mean?
Observed means read from a file or page. Inferred means the agent's conclusion. Unknown means not enough evidence. Recommended means a suggestion that is not from the source. The labels are defined in backend/agents/state.py and shown in backend/agents/report.py.

## Architecture

6. What is the architecture?
A modular monolith. A FastAPI backend (backend/main.py) serves API routes, and a React and Vite frontend (frontend/src) calls them. Data is stored in SQLite (backend/database.py).

7. Why a modular monolith and not microservices?
The project is small, the team is one student, and it is simpler to run and explain. Microservices add network calls and deployment steps without a benefit here.

8. Why React and not Streamlit?
The blueprint suggested Streamlit. The project used React, as the team chose, for a closer match to a real product.

9. What is FastAPI?
A Python web framework that defines API routes and checks request data. It is in backend/main.py and backend/api/.

10. What does Pydantic do here?
It defines the shape of requests and responses in backend/schemas/, and it rejects bad data. Tests in tests/test_contract.py check that the frontend types match the backend models.

11. Where is the database?
backend/database.py creates the tables for users, sessions and saved agent runs. Local storage uses SQLite. PostgreSQL on Neon is planned but not yet connected.

## LangGraph and the multi-agent system

12. What is LangGraph?
A Python library for building a workflow as a graph of steps. Each step reads and writes a shared state. It supports parallel branches and loops with a limit.

13. Why use LangGraph?
The task has parallel steps (website and repository), a gate that stops early, a review step, and one controlled retry. LangGraph makes this flow explicit and records a trace of each step.

14. Show the flow.
Start, then the website and repository agents run in parallel. Then the evidence gate, then the architecture analyst, then the security reviewer, then the validator. If the validator finds problems and retries remain, the analyst runs once more with the problems added. Then finish. The graph is in backend/agents/graph.py.

15. What is the evidence gate?
A check after the two readers. If no website or repository text was read, the run stops before any AI call and the status is insufficient_evidence. This prevents a report built on nothing.

16. How many times can the analyst run?
Twice at most. MAX_ANALYST_ATTEMPTS is 2 in backend/agents/state.py.

17. What happens on the retry?
The security reviewer and the validator also run again. This is a deviation from the blueprint that the team accepted.

18. What is the schema retry?
If Gemini's answer is missing required fields, the architecture agent asks once more and names the missing fields. The trace shows it. Other errors are not retried (tests/test_architecture_labels.py).

19. Name the five agents and their outputs.
Website Analysis Agent (website_analysis). Repository and Code Analysis Agent (repository_analysis). Architecture Analyst (architecture_model and evidence_map). Security and Edge-Case Reviewer (security_analysis and edge_cases). Independent Validator (validation_report). The validator is plain Python and does not use AI.

20. Why is the validator not AI?
So its checks are fixed and repeatable. It checks labels, file paths, forbidden phrases such as claims of a penetration test, and that each security concern has a known source.

21. What does the validator reject?
Unlabelled statements, explanations with no file path or URL, security concerns that claim a confirmed vulnerability, and sources that are not in the list of sources read.

## Safety

22. How is SSRF prevented?
backend/agents/safety.py rejects addresses that are private, internal or not HTTP or HTTPS. Only public addresses are fetched.

23. Does the tool respect robots.txt?
Yes. backend/agents/website_reader.py checks robots.txt first. A disallowed page is not read.

24. What does the tool do on 401, 403 or 429?
It stops reading that page. It does not try to get around a login, CAPTCHA or rate limit.

25. Is repository code executed?
No. Repository reading is static. The code only fetches file text through the GitHub API (backend/agents/repo_reader.py).

26. What is prompt injection and how is it handled?
Page and repository text can contain instructions meant for the AI. The prompts mark that text as untrusted and tell the model to ignore instructions inside it (backend/agents/website_agent.py and the repository agent).

27. How are secrets protected?
The Gemini key is kept in a local .env file, which is git-ignored. A committed .env.example has placeholders. safety.py redacts key-like text. Keys are never stored in the database.

28. What does the security reviewer say about itself?
Its disclaimer says it is a reading of public text, not a penetration test, and that no code was run. Each item is a potential concern, not verified.

## AI and data

29. Which AI model is used?
Google Gemini, through the google-genai SDK. The model name is set in .env as GEMINI_MODEL, currently gemini-3.5-flash-lite.

30. Is Ollama supported?
No. The config exists, but the provider raises an error saying it is not implemented. The app does not fall back to it silently.

31. What happens if Gemini fails?
The run fails and shows the error. The app does not replace the answer with demo data.

32. Why not RAG (ChromaDB)?
The blueprint marked it optional. The two sources are small enough to fit in one prompt, so RAG was not needed for this version.

## Login, limits and privacy

33. How are passwords stored?
Hashed with PBKDF2-SHA256, 100,000 iterations and a random salt (backend/security.py). The plain password is never stored.

34. How do sessions work?
A random token is given at login. Only its SHA-256 hash is stored in the database, and the session lasts 24 hours (backend/services/auth_service.py).

35. How is data kept separate between users?
Every query for saved runs filters by user_id (backend/services/agent_store.py). Tests check that users cannot see each other's runs.

36. What is the daily limit?
5 agent analyses per user per 24 hours. The check runs before any Gemini call, and a refused request returns HTTP 429. Failed runs count.

37. What does the privacy notice say?
It lists what is stored, that uploads and repository text may go to the Google Gemini API, that users can delete their data, and that students must not upload confidential material (PRIVACY.md). Deleting data inside the app is not built.

## Report and testing

38. What does the student report contain?
Seventeen sections, from Overview to Limits, including architecture and agent flow diagrams in Mermaid, a folder guide, API endpoints, security and edge cases, and evidence and validation (backend/agents/report.py).

39. Which parts did the team write and which did the AI write?
The report says which parts the system generated. The student writes the introduction, problem statement, literature review, their own testing, and conclusion.

40. How is the project tested?
pytest runs offline tests with fake AI and fake network responses. The last full run had 211 tests passing. Run: python -m pytest tests -q.

41. Do the tests call Gemini?
No. They replace the AI call with a fake. One live run was done separately on the Multi-agent page, using one of the daily runs.

## Deployment and limits

42. Is the project deployed?
Not yet. The planned hosts are Render for the backend and Vercel for the frontend, which needs a CORS change for the Vercel address. Say this honestly in the viva.

43. What are the main limits?
See docs/KNOWN_LIMITS.md. Key ones: the validator accepts internal IDs, some items come from file names, the tool is not a penetration test, and free hosting sleeps when idle.

44. What would you improve next?
PostgreSQL on Neon, item-level labels for the repository overview, a delete-my-data button, PDF export, and deployment with a monitored quota.