# LedgerLens: Accounts Payable Reconciliation

A review dashboard for matching supplier invoice lines against purchase orders and goods receipts. The deterministic engine highlights discrepancies and shows the facts behind each finding. It does not approve invoices or initiate payments.

## Status

Problem scope, architecture, and safety boundaries are documented in [PROBLEM_SPEC.md](PROBLEM_SPEC.md), [ARCHITECTURE.md](ARCHITECTURE.md), and [AGENTS.md](AGENTS.md). The earlier ClearCollect receivables prototype has been replaced by the reconciliation dashboard.

**Live demo:** [Open LedgerLens](https://ledgerlens-finance-controller-mzagr6ol4lcredzau6fzpn.streamlit.app/)

## Safety

- Use synthetic data in this repository and public demo.
- A clean match is not payment authorization or a legal/tax conclusion.
- Duplicate invoices and bank-account changes are risk indicators, not proof of fraud.
- LLM extraction/explanation is optional and must never determine match status.
- No automatic payments, vendor-bank updates, or supplier contact.

## Run locally

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m pytest
python -m streamlit run app.py
```

The `Synthetic demo` workspace runs without an API key. The core matcher is offline and deterministic.

## CSV inputs

Upload four UTF-8 CSV files with these headers:

- **Purchase orders:** `po_id`, `po_line_id`, `supplier_id`, `supplier_gstin`, `buyer_gstin`, `item_code`, `ordered_qty`, `unit_price`, `tax_rate`, `currency`.
- **Goods receipts:** `receipt_id`, `po_id`, `po_line_id`, `received_qty`.
- **Invoices:** `invoice_id`, `invoice_line_id`, `supplier_id`, `supplier_invoice_no`, `po_id`, `po_line_id`, `supplier_gstin`, `buyer_gstin`, `bank_account`, `item_code`, `quantity`, `unit_price`, `taxable_amount`, `tax_rate`, `tax_amount`, `currency`. `invoice_date` and `description` are optional for matching.
- **Vendor master:** `supplier_id`, `supplier_gstin`, `verified_bank_account`.

Use decimal strings for quantities, rates, and money; do not use currency symbols or thousands separators. The default price tolerance is 1.0% against PO unit price. Tax amount has INR 0.01 rounding tolerance. See `PROBLEM_SPEC.md` for exact logic.

For a ready-to-upload fictional example, use the four files in [`data/demo/`](data/demo/README.md): [purchase orders](data/demo/purchase_orders.csv), [receipts](data/demo/receipts.csv), [invoices](data/demo/invoices.csv), and [vendors](data/demo/vendors.csv). They produce one match and three review cases.

In the app, select **Upload four CSVs**, choose all four files, then click **Submit files and run reconciliation**. The results appear after submission.

For finance review, the dashboard also totals invoice value awaiting review separately by currency and offers a downloadable exception report. The report includes finding codes and invoice references but excludes bank account values. The total is the full invoice line amount under review, not an estimated overpayment.

## Optional LLM tools

The invoice text extractor and findings explainer are off until a person opts in. The LLM never decides whether a line matches.

**Use Ollama locally without an API key:** install and start [Ollama](https://ollama.com/download), then download a model that supports structured output (for example, `ollama pull qwen3:8b`). Create `.streamlit/secrets.toml` in your local project (this file is ignored by Git) with:

```toml
LLM_PROVIDER = "ollama"
OLLAMA_BASE_URL = "http://localhost:11434/v1"
OLLAMA_MODEL = "qwen3:8b"
```

Restart the app using `python -m streamlit run app.py`. On first use, open one of the optional AI sections and explicitly opt in. Model speed depends on your computer. Ollama runs on your computer; a public Streamlit server cannot connect to the Ollama service on your laptop through `localhost`. The live demo therefore does not get local AI from your setup.

**Use OpenAI instead:** configure `OPENAI_API_KEY` and `OPENAI_MODEL` in the environment or local `.streamlit/secrets.toml`. On Streamlit Community Cloud, add secrets in the app settings; a key added there is used by the hosted app and may incur usage charges. Never commit or share secrets. See [Streamlit secrets management](https://docs.streamlit.io/develop/concepts/connections/secrets-management). The OpenAI adapter requests Responses API storage off; OpenAI documents default abuse-monitoring log retention of up to 30 days. Read the [API data controls](https://developers.openai.com/api/docs/guides/your-data) before sending any non-synthetic data.

## Verification

Run `python -m pytest`. The test suite uses synthetic fixtures only. GitHub Actions runs it on pushes and pull requests. A separate scheduled job runs the synthetic batch check daily at 02:17 UTC (07:47 India time), on the repository's default branch. See `EVIDENCE.md` for actual test output, review artifacts, and the Codex lifecycle log; planned work is marked separately from completed work.

## Deployment

After the app and verification are complete, deploy the public GitHub repository on [Streamlit Community Cloud](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy), choosing `app.py` as the entrypoint. Do not add private data or secrets to the repository.
