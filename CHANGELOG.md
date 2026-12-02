# Changelog

Dates are not recorded here because they were not captured during the work.
Items marked "verified" have pasted command output behind them.
Items marked "not yet tested" have not been run end to end.

## Roadmap step 1: Stabilize (verified)

- Batch 1: `.env` holds `GEMINI_MODEL=gemini-3.5-flash-lite`. `.env.example` added with placeholders only. `.gitignore` fixed so `.env` and `venv/` are separate lines.
- Batch 2: `runDemoAnalysis` added in `frontend/src/App.tsx`. Demo results are labelled as sample data. Overview stat cards ignore demo results. `npm run build` and `npm.cmd run lint` exit 0.
- Batch 3 to 6: duplicate test names in `tests/test_evidence_intake.py` removed (the removed copies were shadowed and never ran). `test_schema_validation.py` moved into `tests/`. `.gitignore` gained `*.bak` and `_share_for_ai/`. Suite: 79 passed.
- Batch 7: first Git commit `1bbc936` ("Stabilize frontend build, backend tests and secret hygiene"). Author set to the GitHub noreply address. Nothing pushed yet.

## Roadmap step 2: Real Gemini check and contract tests

- Batch 8: `scripts/gemini_check.py` added. A live call with `gemini-3.5-flash-lite` returned `OK` (verified, exit 0). Committed as `5f526f4`.
- Batch 9: `tests/test_contract.py` added (47 tests). It compares backend Pydantic models with the TypeScript types in `frontend/src/api.ts`: field names, nullability, enum and Literal values, frontend API URLs, and upload form fields (verified: 47 passed).
- Batch 9: `api.ts` now uses `EvidenceSourceType` and `ClaimType` unions instead of `string` for `EvidenceRecord.source_type` and `ApplicationFeature.claim_type`. No `any` used. Build and lint exit 0 (verified).
- Limit: the contract test is text-based. It checks structure, not full TypeScript type checking. Inline types in `ApplicationModel` (`relationships`, `user_roles`) are checked only at the top-level name.

## Not yet implemented

- Login, registration, protected routes, and per-user data isolation (roadmap step 3).
- Persistence. History is currently session-only, in memory.
- Overview and Settings provider status is hardcoded, not read from the backend.
- Ollama provider. `factory.py` raises "not implemented yet".
- Website and GitHub analysis (roadmap steps 6 and 7).
- LangGraph multi-agent pipeline (roadmap step 8).
- Estimates, exports, deployment.
## Unreleased: report pages, repository reader, architecture fix
- Repository reader now reads the notebook (code and notes, no outputs), the CSV column line, and long files in chunks.
- Architecture step accepts uncertainties returned as objects; they are turned into plain sentences.
- New report pages: Dashboard, New report, Report (17 tabs), Settings, Landing page.
- Removed old pages and unused helper files.
- Tested: 259 pytest tests pass; frontend build passes; website-only run (Example Site Test) completed after one retry.
- Not yet tested: Loan Approval repository run (notebook and CSV read).
