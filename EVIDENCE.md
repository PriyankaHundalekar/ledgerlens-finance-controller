# Codex evidence pack

Record only work that actually happened. Capture the exact model and reasoning effort shown in each Codex session; do not infer them. Redact secrets and private business data from artifacts. The stage order below follows the challenge sequence supplied by the user. The supplied week labels (`11, 12, 13, 24, 2 through 35, 36, 47, 48`) appear inconsistent with a one-month challenge, so only the stage order is treated as authoritative until corrected.

## Project

- **Working title:** Finance Controller: Three-Way Match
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
| 5 | Implement | 2026-11-29 | Direct code generation, dependency installation, and Streamlit AppTest | Replaced the receivables prototype with deterministic matching, optional consent-gated extraction/explanation adapters, a controller dashboard, CSV validation, and setup/deploy documentation. The LLM cannot set match status and receives no raw account values in explanations. | Not exposed in session record | Not exposed in session record | Added `src/reconcile/`, `app.py`, `pyproject.toml`, dependency files, and CSV upload workflow. |
| 6 | Review | 2026-11-29 | Manual code review, user screenshot feedback, and regression tests; Codex `/review` unavailable in this session | Caught that multiple lines from one supplier invoice could be falsely counted as duplicate documents. Changed duplicate grouping to distinguish invoice documents from line IDs and added a regression test. After the user's screenshot showed a cramped queue, widened the table and shortened metric labels; AppTest caught a missing newline during that layout edit, which was fixed. | Not exposed in session record | Not exposed in session record | Final suite includes these regressions. A real `/review` receipt is still outstanding; no slash-command tool is available in this session. |
| 7 | Release | 2026-11-29 | GitHub remote setup and public push | Added the user's GitHub URL as `origin`, set repository-local author details to the provided GitHub identity/no-reply email, and pushed four chronological commits on `main`. | Not exposed in session record | Not exposed in session record | GitHub push succeeded; commit history contains no personal email. Local tests and synthetic batch check pass. GitHub Actions result, evidence screenshots/review receipt, Streamlit deployment, and tagged release remain pending. |
| 8 | Automate | 2026-11-29 | GitHub Actions workflow and deterministic batch command | Added tests on push/PR and a scheduled synthetic reconciliation check. | Not exposed in session record | Not exposed in session record | Added `.github/workflows/ci.yml` and `src/reconcile/batch_check.py`. Locally ran `venv\\Scripts\\python.exe -m reconcile.batch_check`: `Synthetic reconciliation OK: 4 lines; 1 match; 3 need review.` GitHub Actions has not run because the repo is not pushed. |

## Latest local verification

- Command: `venv\\Scripts\\python.exe -m pytest`
- Latest result: **33 passed in 8.27s** (2026-11-29).
- The suite includes 16 named synthetic invoice scenarios, CSV structure tests, LLM consent/data-boundary tests, engine precision tests, a sample-dashboard smoke test, and a synthetic batch check.
- Also ran `venv\\Scripts\\python.exe -m reconcile.batch_check`: `Synthetic reconciliation OK: 4 lines; 1 match; 3 need review.`
- Both commands were run locally during release preparation.
- The OpenAI adapter is tested with fake clients and has not been exercised against a live API or model.

## Verification artifacts

| Artifact | Date | What it demonstrates | Notes |
|---|---|---|---|
| _No screenshots, session exports, or `/review` receipts captured yet_ | | | |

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

The workspace previously received an unverified ClearCollect receivables prototype before this reconciliation scope was supplied. That prototype was superseded. The public GitHub repository is configured as `origin` and contains four chronological commits: scope/guardrails, synthetic tests, implementation, then CI/evidence. The commits use the provided GitHub no-reply address; the global author email is unchanged. GitHub CLI is not installed in this workspace. The CI result, Plan Mode, `/review`, and app screenshot evidence still need to be checked or captured as genuine artifacts. No live deployment or `v1.0.0` release exists yet.
