# Codex evidence pack

Record only work that actually happened. Capture the exact model and reasoning effort shown in each Codex session; do not infer them. Redact secrets and private business data from artifacts. The stage order below follows the challenge sequence supplied by the user. The supplied week labels (`11, 12, 13, 24, 2 through 35, 36, 47, 48`) appear inconsistent with a one-month challenge, so only the stage order is treated as authoritative until corrected.

## Project

- **Working title:** LedgerLens: Accounts Payable Reconciliation
- **Problem:** Accounts-payable reviewers compare supplier invoices with purchase orders and goods receipts while checking price/quantity differences, GST field inconsistencies, duplicate invoices, and changed bank details.
- **Boundary:** Human review support only. No payment approval, vendor-master update, fraud determination, or tax/legal advice.
- **Public/demo data:** Synthetic only.
- **Authoritative project documents:** `PROBLEM_SPEC.md`, `ARCHITECTURE.md`, and `AGENTS.md`.

## Lifecycle and model log

| # | Stage | Date | Codex capability/workflow | Prompt/task summary and reason | Model | Reasoning effort | Outcome/evidence |
|---|---|---|---|---|---|---|---|
| 1 | Understand | 2026-11-29 | Conversation and official-source research | Scoped deterministic three-way invoice matching with reviewer control. Consulted CBIC invoice rules for limited GST identity fields and RBI material as background for treating changed payment details as a verification signal. | Not exposed in session record | Not exposed in session record | `PROBLEM_SPEC.md`; official sources linked there. |
| 2 | Plan | 2026-11-29 | Architecture planning in this conversation; Codex UI Plan Mode was not invoked | Defined data flow, module boundaries, contracts, and safety boundaries before changing the prior prototype. The required Plan Mode evidence is still outstanding. | Not exposed in session record | Not exposed in session record | `ARCHITECTURE.md`; this is not a Plan Mode receipt. |
| 3 | Guardrails | 2026-11-29 | Project instruction file edit | Codified test-first work, Decimal-only financial math, secret handling, untrusted document text, model boundaries, and human approval boundaries. | Not exposed in session record | Not exposed in session record | `AGENTS.md`. |
| 4 | Test | 2026-11-29 | Pytest scenario suite written before the new engine | Wrote the initial 14 synthetic scenario fixtures before the engine; expanded to 16 during implementation/review. Added tests for tolerance boundaries, Decimal-only inputs, cumulative quantity, duplicates, prompt-like descriptions, consent gates, and structured LLM output. | Not exposed in session record | Not exposed in session record | Before engine implementation, `venv\\Scripts\\python.exe -m pytest` failed at collection with `ModuleNotFoundError: No module named 'reconcile'`. Before extractor implementation, the LLM suite failed with `ModuleNotFoundError: reconcile.extractor`. Before CSV parser implementation, CSV tests failed with `ModuleNotFoundError: reconcile.csvio`. These red runs are recorded. |
| 5 | Implement | 2026-11-29 | Direct code generation, dependency installation, and Streamlit AppTest | Replaced the receivables prototype with deterministic matching, optional consent-gated extraction/explanation adapters, a controller dashboard, CSV validation, and setup/deploy documentation. The LLM cannot set match status and receives no raw account values in explanations. | Not exposed in session record | Not exposed in session record | Added `src/reconcile/`, project metadata, and upload workflow. After user feedback, added a prominent submit action, review value by currency, a downloadable exception report that omits bank account values, and a branded responsive hero header. |
| 6 | Review | 2026-11-29 and 2026-11-30 | Manual code review, user screenshot feedback, regression tests, and a requested `git diff` comparison | Caught that multiple lines from one supplier invoice could be falsely counted as duplicate documents. Changed duplicate grouping to distinguish invoice documents from line IDs and added a regression test. Later reviewed the AI-panel removal and the requested main-vs-`origin/main` comparison. | Not exposed in session record | Not exposed in session record | Latest UI change was inspected; no actionable issue was found. The requested diff from `ad07f42` was empty because local `main` and `origin/main` were aligned. This is recorded in `evidence/review-2026-11-30.md`; it is not a native `/review` command receipt. A genuine Plan Mode session and native `/review` receipt remain outstanding. |
| 7 | Release | 2026-11-29 and 2026-11-30 | GitHub push, Streamlit deployment, and user-captured screenshots | Pushed the project to the public GitHub repository. The user supplied the live Streamlit URL, linked in `README.md`, and captured screenshots of the app and repository. | Not exposed in session record | Not exposed in session record | GitHub Actions passed on earlier commits. The endpoint previously returned Streamlit's redirect flow; current rendered demo screenshot is `evidence/dashboard.png`. The GitHub screenshot shows the repo is Public and `v1.0.0` exists. Confirm the release tag includes the latest commit before treating it as the latest runnable release. |
| 8 | Automate | 2026-11-29 | GitHub Actions workflow and deterministic batch command | Added tests on push/PR and a scheduled synthetic reconciliation check. | Not exposed in session record | Not exposed in session record | Added `.github/workflows/ci.yml` and `src/reconcile/batch_check.py`. Locally ran `venv\\Scripts\\python.exe -m reconcile.batch_check`: `Synthetic reconciliation OK: 4 lines; 1 match; 3 need review.` Earlier GitHub Actions runs passed; each new push triggers the workflow. |

## Latest local verification

- Command: `venv\\Scripts\\python.exe -m pytest`
- Latest result: **41 passed in 4.99s** (2026-11-30), after removing the AI controls from the dashboard.
- Before the upload-form implementation, `venv\\Scripts\\python.exe -m pytest tests/test_app.py -q` failed because the expected submit button was absent. After the change, the focused app test passed and the full suite passed.
- The suite includes 16 named synthetic invoice scenarios, CSV structure tests, LLM consent/data-boundary tests, engine precision tests, a sample-dashboard smoke test, and a synthetic batch check.
- Added report checks for per-currency review totals, invalid amount handling, exception export content, and exclusion of bank account values.
- Also ran `venv\\Scripts\\python.exe -m reconcile.batch_check`: `Synthetic reconciliation OK: 4 lines; 1 match; 3 need review.`
- Both commands were run locally during release preparation.
- The OpenAI adapter is tested with fake clients and has not been exercised against a live API or model.
- 2026-11-30: Added a provider adapter for local Ollama using its OpenAI-compatible Chat Completions structured-output interface. Added fake-client tests for extraction, explanation privacy, and local endpoint setup. The focused pre-implementation test run failed during collection because `reconcile.llm` did not yet exist; after implementation, the focused suite passed. The full suite then passed: `venv\Scripts\python.exe -m pytest` — **40 passed in 8.42s**. No Ollama service/model was installed or called during verification.
- Ollama setup guidance and provider-specific consent disclosures were added during implementation, then the AI panels were removed from the dashboard. The current web app does not call the optional model adapters.
- 2026-11-30: Removed the optional AI panels from the Streamlit dashboard after the user chose to leave AI out of the workflow. Added a dashboard regression test first; its initial run failed because the AI panels were present. After removal and README clarification, `venv\Scripts\python.exe -m pytest` passed: **41 passed in 4.99s**. The tested backend adapters remain in the repository but the web app does not call them.

## Verification artifacts

| Artifact | Date | What it demonstrates | Notes |
|---|---|---|---|
| `evidence/dashboard.png` | 2026-11-30 | User-captured live dashboard using synthetic demo data; shows 4 lines, 1 match, 3 reviews, and review-value summary | Shows the rendered app; does not prove uploaded real business data works. |
| `evidence/github.png` | 2026-11-30 | User-captured GitHub repository page showing Public visibility, `AGENTS.md`, `EVIDENCE.md`, and a `v1.0.0` release | Confirm that the release tag points to the latest commit if submitting that release. |
| `evidence/review-2026-11-30.md` | 2026-11-30 | Review scope and result for latest UI commit and requested main-vs-origin comparison | Manual review note, not a native Codex `/review` receipt. |
| Live app URL supplied by user: [LedgerLens](https://ledgerlens-finance-controller-mzagr6ol4lcredzau6fzpn.streamlit.app/) | 2026-11-29 | Deployed app entry point | HTTP request reached Streamlit's redirect flow; browser rendering is not independently confirmed here. |
| [GitHub Actions run](https://github.com/PriyankaHundalekar/ledgerlens-finance-controller/actions/runs/46271848912) | 2026-11-29 | CI on commit `77e45a2` | Completed successfully; subsequent documentation-only push also passed. |
| [GitHub Actions run](https://github.com/PriyankaHundalekar/ledgerlens-finance-controller/actions/runs/46274351550) | 2026-11-29 | CI on commit `84c4aa4` | Completed successfully, including the CSV submit-flow change. |
| [GitHub Actions run](https://github.com/PriyankaHundalekar/ledgerlens-finance-controller/actions/runs/46286777956) | 2026-11-29 | CI on commit `1ce1b0e` | Completed successfully, including the review-value summary and exception report. |
| [GitHub Actions run](https://github.com/PriyankaHundalekar/ledgerlens-finance-controller/actions/runs/46287632531) | 2026-11-29 | CI on commit `28f56b3` | Completed successfully, including the branded responsive header. |
| `data/demo/` synthetic CSV set | 2026-11-29 | Four upload-ready PO, receipt, invoice, and vendor files | Fictional identifiers and values; expected outcome is one match and three review cases. |
| `tests/test_reports.py` | 2026-11-29 | Review-value summary and exception CSV behavior | Test-first run failed at collection while report module was absent; both tests pass after implementation. |

## Session entry template

```text
Date:
Lifecycle stage:
Codex capability/workflow (Plan Mode, code edit, /review, etc.):
Prompt/task summary:
Why this model and effort fit:
Model shown in Codex:
Reasoning effort shown in Codex (low / medium / high):
Files or decisions changed:
Verification performed (exact command and result, or not run):
Review finding and resolution:
Evidence artifact paths:
```

## Historical note

The workspace previously received an unverified ClearCollect receivables prototype before this reconciliation scope was supplied. That prototype was superseded. The public GitHub repository is configured as `origin` and contains chronological commits covering project scope/guardrails, synthetic tests, implementation, CI/evidence, release status, and the live demo link. The commits use the provided GitHub no-reply address; the global author email is unchanged. User-captured app and repository screenshots are now present. Genuine Plan Mode evidence and a native Codex `/review` receipt are still outstanding; a GitHub screenshot shows a `v1.0.0` release, whose target commit should be checked against the latest `main` before calling it current.
