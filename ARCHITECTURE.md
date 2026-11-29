# Architecture plan

## Data flow

```mermaid
flowchart TD
    A[PO CSV] --> V[Schema validation]
    B[Goods receipt CSV] --> V
    C[Invoice CSV or optional document text] --> V
    D[Vendor master CSV] --> V
    V --> N[Normalize IDs, dates, quantities, and money]
    N --> E[Deterministic three-way match engine]
    E --> F[Rule findings with source values]
    F --> G[Finance Controller Streamlit dashboard]
    F --> H[Optional LLM explanation of structured findings]
    C -. explicit opt-in only .-> X[Optional LLM field extractor]
    X --> V
    G --> I[Human review; no payment action]
```

The engine is usable without an LLM or network access. Optional LLM extraction and explanation are isolated adapters; they cannot set or override a match status. Invoice text is untrusted input. External calls require an explicit user action and disclosure. Requests use Structured Outputs and `store=False`; this does not disable default abuse-monitoring logs, which OpenAI documents may retain for up to 30 days. The UI links to the provider's data-controls page and recommends synthetic data for the public demo.

## Proposed layout

```text
.
├── app.py
├── src/
│   └── reconcile/
│       ├── __init__.py
│       ├── schemas.py          # input/result contracts and validation
│       ├── engine.py           # deterministic Decimal-based rules
│       ├── extractor.py        # optional, schema-constrained LLM adapter
│       └── explanations.py     # optional explanation of existing findings
├── tests/
│   ├── conftest.py
│   ├── test_engine.py
│   ├── test_extraction_guards.py
│   └── fixtures/               # 12+ synthetic scenario JSON files
├── data/demo/                  # synthetic CSVs only
├── evidence/                   # redacted screenshots/review receipts
├── AGENTS.md
├── PROBLEM_SPEC.md
├── ARCHITECTURE.md
├── EVIDENCE.md
├── README.md
└── requirements*.txt
```

## Python contracts

The engine contract is designed as:

```python
reconcile_batch(
    purchase_orders: list[dict],
    receipts: list[dict],
    invoices: list[dict],
    vendors: list[dict],
    *,
    price_tolerance_percent: Decimal = Decimal("1.00"),
) -> list[MatchResult]
```

`MatchResult` contains `invoice_id`, `invoice_line_id`, a `MATCH` or `REVIEW` status, and ordered `Finding` records. Each finding contains a stable code, severity, plain-language message, and relevant expected/actual values. Inputs are normalized and validated at the boundary. Invalid rows produce explicit errors; they are not coerced into a passing match.

The extractor contract is `extract_invoice_fields(untrusted_text) -> validated structured fields`. It has no access to the matcher or payment workflow. The explainer contract is `explain_findings(structured_findings) -> text`; its output is advisory display copy, never a new finding or decision. The adapters use OpenAI's [Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs?api-mode=responses) schema support and still validate parsed output locally.

## Streamlit interface

- Four explicit data inputs: purchase-order lines, receipts, invoice lines, and vendor master.
- A dashboard shows match/review totals, an exception queue, and the source values and rule behind each exception.
- A line-level detail view supports human review.
- Synthetic demo inputs are the default; uploaded data is processed in memory for the session.
- No approve/pay buttons, vendor-bank edits, or automatic external actions.

## Failure handling and privacy

- Use `Decimal` for all quantities/money comparisons and explicit rounding rules for tax arithmetic.
- Reject ambiguous headers, duplicate keys, missing records, malformed numbers, and inconsistent schemas with actionable row-level feedback.
- Keep API keys in environment variables or Streamlit secrets; never in source, fixtures, logs, or commits.
- Do not retain raw documents in logs or send them to an LLM without explicit opt-in.
- LLM output must be schema-validated and treated as untrusted. Deterministic rules remain authoritative.
