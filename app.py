from __future__ import annotations

import csv
import io
from decimal import Decimal
from typing import Any

import pandas as pd
import streamlit as st

from reconcile.demo import demo_batch
from reconcile.csvio import parse_csv_records
from reconcile.engine import MatchResult, reconcile_batch
from reconcile.explainer import explain_findings
from reconcile.extractor import extract_invoice_fields
from reconcile.report import build_exception_report_csv, review_value_by_currency
from reconcile.llm import get_setting


st.set_page_config(
    page_title="LedgerLens | AP Reconciliation",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    :root { --ink:#172b35; --muted:#64757b; --teal:#087f78; --line:#dfe8e6; --paper:#f5f8f6; }
    .stApp { background:var(--paper); color:var(--ink); }
    .block-container { max-width:1380px; padding-top:2.3rem; padding-bottom:3rem; }
    h1,h2,h3 { color:var(--ink); letter-spacing:-.035em; }
    h1 { font-size:2.45rem !important; }
    [data-testid="stSidebar"] { background:#edf3ef; border-right:1px solid var(--line); }
    [data-testid="stMetric"] { background:#fff; border:1px solid var(--line); border-radius:14px; padding:.85rem 1rem; }
    [data-testid="stMetricLabel"] { color:var(--muted); }
    .eyebrow { color:var(--teal); font-size:.73rem; font-weight:700; letter-spacing:.13em; text-transform:uppercase; }
    .hero-panel { position:relative; overflow:hidden; margin:.25rem 0 1rem; padding:1.45rem 1.65rem 1.55rem; border:1px solid #d7e8e4; border-radius:20px; background:linear-gradient(125deg,#e8f7f3 0%,#f8fbff 62%,#eef1ff 100%); box-shadow:0 12px 32px rgba(23,43,53,.055); }
    .hero-panel:after { content:""; position:absolute; width:230px; height:230px; right:-85px; top:-128px; border-radius:50%; background:rgba(8,127,120,.09); }
    .hero-kicker { position:relative; z-index:1; display:inline-flex; align-items:center; gap:.5rem; color:var(--teal); font-size:.72rem; font-weight:750; letter-spacing:.14em; text-transform:uppercase; }
    .hero-kicker span { width:8px; height:8px; border-radius:50%; background:#16a394; box-shadow:0 0 0 4px rgba(22,163,148,.13); }
    .hero-panel h1 { position:relative; z-index:1; margin:.55rem 0 .35rem; color:#172b35; font-size:2.55rem !important; line-height:1.12; }
    .hero-panel p { position:relative; z-index:1; max-width:780px; margin:0; color:#5d7177; font-size:1.05rem; line-height:1.65; }
    .subtle { color:var(--muted); }
    .notice { background:#fff9eb; border-left:3px solid #dfa943; padding:.8rem 1rem; border-radius:4px 11px 11px 4px; color:#64532f; font-size:.9rem; }
    .rulebox { background:#fff; border:1px solid var(--line); padding:1rem 1.15rem; border-radius:13px; color:var(--muted); }
    div[data-testid="stDataFrame"] { border:1px solid var(--line); border-radius:12px; overflow:hidden; }
    .stButton button,.stDownloadButton button { border-radius:10px; font-weight:650; }
    div[data-testid="stFormSubmitButton"] button { min-height:2.75rem; background:linear-gradient(100deg,#087f78,#0a9488); border:0; box-shadow:0 5px 14px rgba(8,127,120,.17); }
    div[data-testid="stFormSubmitButton"] button:hover { background:linear-gradient(100deg,#066a65,#087f78); border:0; }
    @media (max-width: 760px) { .hero-panel { padding:1.1rem 1.15rem; } .hero-panel h1 { font-size:1.9rem !important; } }
</style>
""", unsafe_allow_html=True)


REQUIRED_HEADERS = {
    "purchase_orders": {"po_id", "po_line_id", "supplier_id", "supplier_gstin", "buyer_gstin", "item_code", "ordered_qty", "unit_price", "tax_rate", "currency"},
    "receipts": {"receipt_id", "po_id", "po_line_id", "received_qty"},
    "invoices": {"invoice_id", "invoice_line_id", "supplier_id", "supplier_invoice_no", "po_id", "po_line_id", "supplier_gstin", "buyer_gstin", "bank_account", "item_code", "quantity", "unit_price", "taxable_amount", "tax_rate", "tax_amount", "currency"},
    "vendors": {"supplier_id", "supplier_gstin", "verified_bank_account"},
}


def read_csv_upload(upload: Any, name: str) -> list[dict[str, str]]:
    """Read a CSV upload without writing the file to disk."""
    try:
        text = upload.getvalue().decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError(f"{name}: save the file as UTF-8 CSV and upload it again.") from exc
    return parse_csv_records(text, REQUIRED_HEADERS[name], name)


def records_as_csv(records: list[dict[str, str]]) -> str:
    if not records:
        return ""
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=list(records[0].keys()))
    writer.writeheader()
    writer.writerows(records)
    return output.getvalue()


def severity_for(result: MatchResult) -> str:
    order = {"high": 0, "medium": 1, "low": 2}
    return min((item.severity for item in result.findings), key=lambda value: order.get(value, 9), default="—").upper()


def amount_label(value: Any, currency: Any) -> str:
    try:
        amount = Decimal(str(value))
        if amount.is_finite():
            return f"{str(currency or '').upper()} {amount:,.2f}".strip()
    except Exception:
        pass
    return f"Invalid: {value}" if value not in (None, "") else "—"


def quantity_label(records: list[dict], key: tuple[str, str]) -> str:
    total = Decimal("0")
    found = False
    try:
        for record in records:
            if (str(record.get("po_id", "")), str(record.get("po_line_id", ""))) == key:
                total += Decimal(str(record.get("received_qty", "")))
                found = True
    except Exception:
        return "Invalid receipt data"
    return str(total) if found else "0"


with st.sidebar:
    st.markdown('<div class="eyebrow">LedgerLens</div>', unsafe_allow_html=True)
    st.markdown("### AP Reconciliation")
    st.caption("A transparent review queue for supplier invoices.")
    st.divider()
    data_mode = st.radio("Workspace data", ["Synthetic demo", "Upload four CSVs"], index=0)
    tolerance_value = st.number_input("Price tolerance (%)", min_value=0.0, max_value=20.0, value=1.0, step=0.1, format="%.1f")
    st.caption("A price variance exactly at the threshold is within tolerance.")
    st.divider()
    st.caption("CSV uploads stay in memory for this app session. The deterministic matcher does not call an LLM.")

st.markdown('''
<div class="hero-panel">
  <div class="hero-kicker"><span></span> LedgerLens · Accounts payable</div>
  <h1>Catch invoice mismatches before payment.</h1>
  <p>Compare what was ordered, what arrived, and what was billed—then focus on the exceptions that need a human review.</p>
</div>
''', unsafe_allow_html=True)
st.markdown('<div class="notice">This tool flags configured discrepancies for a finance reviewer. A "MATCH" is not payment approval, a fraud finding, or a GST compliance certificate. Use synthetic or approved data in this demo.</div>', unsafe_allow_html=True)
st.write("")

uploads = {}
run_requested = False
if data_mode == "Upload four CSVs":
    with st.container(border=True):
        st.subheader("Upload your four CSV files")
        st.caption("Choose purchase orders, receipts, invoices, and vendor records. Then click the button to run the check.")
        with st.form("csv_upload_form"):
            upload_columns = st.columns(2)
            upload_fields = [
                ("purchase_orders", "Purchase order lines"),
                ("receipts", "Goods receipt lines"),
                ("invoices", "Supplier invoice lines"),
                ("vendors", "Vendor master"),
            ]
            uploads = {
                name: upload_columns[index % 2].file_uploader(label, type=["csv"], key=f"upload_{name}")
                for index, (name, label) in enumerate(upload_fields)
            }
            run_requested = st.form_submit_button(
                "Submit files and run reconciliation",
                type="primary",
                width="stretch",
            )

if "uploaded_batch" not in st.session_state:
    st.session_state["uploaded_batch"] = None

batch = None
load_error = None
if data_mode == "Synthetic demo":
    batch = demo_batch()
elif run_requested and all(uploads.values()):
    try:
        batch = {name: read_csv_upload(uploads[name], name) for name in REQUIRED_HEADERS}
        st.session_state["uploaded_batch"] = batch
    except ValueError as exc:
        load_error = str(exc)
        st.session_state["uploaded_batch"] = None
elif run_requested:
    st.session_state["uploaded_batch"] = None
else:
    batch = st.session_state["uploaded_batch"]

if load_error:
    st.error(load_error)
    st.stop()
if batch is None:
    st.info("Choose all four CSV files above, then click **Submit files and run reconciliation**.")
    st.stop()
if not batch["invoices"]:
    st.warning("No invoice rows were found in the selected data.")
    st.stop()

try:
    results = reconcile_batch(**batch, price_tolerance_percent=Decimal(str(tolerance_value)))
except Exception as exc:
    st.error(f"Reconciliation could not complete ({type(exc).__name__}). Check the input fields and try again.")
    st.stop()

invoice_by_key = {
    (str(item.get("invoice_id", "")), str(item.get("invoice_line_id", ""))): item
    for item in batch["invoices"]
}
po_by_key = {
    (str(item.get("po_id", "")), str(item.get("po_line_id", ""))): item
    for item in batch["purchase_orders"]
}
matched = sum(result.status == "MATCH" for result in results)
review = len(results) - matched
high_risk = sum(any(item.severity == "high" for item in result.findings) for result in results)
review_results = [result for result in results if result.status == "REVIEW"]

metric_cols = st.columns(4)
metric_cols[0].metric("Lines", f"{len(results)}", help="Invoice lines in this batch.")
metric_cols[1].metric("Matched", f"{matched}", help="No configured rule exceptions were found.")
metric_cols[2].metric("Review", f"{review}", help="At least one configured rule needs a person's attention.")
metric_cols[3].metric("High risk", f"{high_risk}", help="Lines with at least one high-severity flag.")

if review_results:
    value_col, export_col = st.columns([2, 1])
    with value_col:
        st.subheader("Invoice value awaiting review")
        st.caption("Full invoice line value (taxable amount + tax), grouped by currency. This is not an estimated overpayment.")
        review_values = review_value_by_currency(batch["invoices"], results)
        st.dataframe(pd.DataFrame(review_values), hide_index=True, width="stretch")
    with export_col:
        st.subheader("Review handoff")
        st.caption("Export exception codes and invoice references. Bank account values are excluded.")
        st.download_button(
            "Download exception report (CSV)",
            data=build_exception_report_csv(batch["invoices"], results),
            file_name="ledgerlens_exception_report.csv",
            mime="text/csv",
            width="stretch",
        )

st.subheader("Batch overview")
overview_rows = []
for result in sorted(results, key=lambda value: (value.status != "REVIEW", severity_for(value), value.invoice_id, value.invoice_line_id)):
    invoice = invoice_by_key.get((result.invoice_id, result.invoice_line_id), {})
    po_key = (str(invoice.get("po_id", "")), str(invoice.get("po_line_id", "")))
    po = po_by_key.get(po_key, {})
    overview_rows.append({
        "Status / level": f"{result.status} / {severity_for(result)}",
        "Invoice": result.invoice_id,
        "PO / line": f"{po_key[0] or 'N/A'} / {po_key[1] or 'N/A'}",
        "Qty I/O/R": " / ".join([
            str(invoice.get("quantity", "N/A") or "N/A"),
            str(po.get("ordered_qty", "N/A") or "N/A"),
            quantity_label(batch["receipts"], po_key),
        ]),
        "Price / PO": f"{amount_label(invoice.get('unit_price'), invoice.get('currency'))} / {amount_label(po.get('unit_price'), po.get('currency'))}",
        "Taxable": amount_label(invoice.get("taxable_amount"), invoice.get("currency")),
        "Flags": len(result.findings),
    })
status_counts = pd.DataFrame(overview_rows)
st.dataframe(status_counts, hide_index=True, width="stretch", height=min(420, 52 + 42 * len(status_counts)))

synthetic = demo_batch()
with st.expander("Download synthetic CSV examples"):
    download_cols = st.columns(4)
    for col, (name, rows) in zip(download_cols, synthetic.items()):
        col.download_button(
            f"{name.replace('_', ' ').title()}.csv",
            records_as_csv(rows),
            file_name=f"synthetic_{name}.csv",
            mime="text/csv",
            key=f"download_{name}",
            width="stretch",
        )

with st.expander("How matching works"):
    st.markdown("""
    - **Ordered:** supplier, item, currency, invoice quantity, and unit price are compared with the PO.
    - **Received:** invoice quantity is checked against receipts and cumulative billing on each PO line.
    - **Tax and identity:** GSTINs, stated tax rates, taxable amount, and tax amount are cross-checked.
    - **Risk indicators:** duplicate supplier invoice numbers and changed remittance accounts require review.
    - **Tolerance:** default price variance is 1.0% of PO unit price; tax rounding allows INR 0.01.

    These checks are review signals, not payment approval, fraud findings, or a GST compliance certificate.
    """)

st.write("")
st.subheader("Exception review")
if not review_results:
    st.success("No configured rule exceptions in this batch. Review source records before any payment decision.")
else:
    labels = {
        f"{result.invoice_id} · line {result.invoice_line_id} · {len(result.findings)} flag(s)": result
        for result in review_results
    }
    selected_result = labels[st.selectbox("Select a line to inspect", list(labels.keys()))]
    for finding in selected_result.findings:
        with st.container(border=True):
            st.markdown(f"**{finding.severity.upper()} · `{finding.code}`**")
            st.write(finding.message)
            c1, c2 = st.columns(2)
            if finding.expected is not None:
                c1.caption(f"Expected: {finding.expected}")
            if finding.actual is not None:
                c2.caption(f"Found: {finding.actual}")

    st.caption("The deterministic rule findings above are authoritative for this tool. An LLM explanation is optional display copy only.")
    with st.expander("Ask AI to explain these rule codes"):
        llm_provider = get_setting("LLM_PROVIDER").casefold() or "openai"
        if llm_provider == "ollama":
            st.warning("This sends generic finding codes and rule messages to the configured Ollama server. Confirm that server is under your control before opting in.")
        else:
            st.warning("This sends generic finding codes and rule messages to the configured OpenAI API. Do not use confidential data unless your organization has approved this processing.")
            st.markdown("OpenAI API content may appear in abuse-monitoring logs retained for up to 30 days by default. [Data controls](https://developers.openai.com/api/docs/guides/your-data).")
        explain_consent = st.checkbox("I approve sending these generic findings to the configured model.", key="explain_consent")
        if st.button("Generate explanation", disabled=not explain_consent, key="explain_button"):
            try:
                explanation = explain_findings(
                    list(selected_result.findings), confirmed_external_processing=True
                )
                st.session_state[f"explanation_{selected_result.invoice_id}_{selected_result.invoice_line_id}"] = explanation
            except Exception as exc:
                st.error(f"Explanation unavailable ({type(exc).__name__}). Check model setup; no result status was changed.")
        explanation = st.session_state.get(f"explanation_{selected_result.invoice_id}_{selected_result.invoice_line_id}")
        if explanation:
            st.markdown("**AI explanation · verify against the findings above**")
            st.write(explanation["summary"])
            for step in explanation["review_steps"]:
                st.markdown(f"- {step}")

st.caption(f"Showing {len(results)} invoice line(s) from {'synthetic examples' if data_mode == 'Synthetic demo' else 'the uploaded files'}.")
with st.expander("Optional invoice extractor", expanded=False):
    st.subheader("Extract candidate fields from invoice text")
    st.write("The model returns candidate fields for review. It does not decide whether an invoice matches.")
    llm_provider = get_setting("LLM_PROVIDER").casefold() or "openai"
    if llm_provider == "ollama":
        st.warning("The invoice text will be sent to the configured Ollama server only after you opt in. Check that the server is local or otherwise approved; do not use confidential data without approval.")
        st.markdown("Structured extraction uses a schema-constrained response, followed by deterministic validation.")
    else:
        st.warning("The document text will be sent to the configured OpenAI API only after you opt in. API content may appear in abuse-monitoring logs for up to 30 days by default. Do not send confidential data unless approved.")
        st.markdown("[OpenAI API data controls](https://developers.openai.com/api/docs/guides/your-data) · Structured extraction uses a schema-constrained response, followed by deterministic validation.")
    sample_text = (
        "SYNTHETIC SAMPLE INVOICE\nSupplier: Supplier Orchid (synthetic)\n"
        "Invoice: ORC-905\nDate: 2026-11-29\nPO: PO-SYN-410\n"
        "Item: PUMP-SYN-1, quantity 1, unit price INR 18000.00\n"
        "Taxable amount INR 18000.00, GST rate 18%, tax INR 3240.00\n"
        "All identifiers and values on this page are fictional."
    )
    invoice_text = st.text_area("Invoice text (synthetic sample prefilled)", value=sample_text, height=230)
    extract_consent = st.checkbox("I approve sending this text to the configured model for field extraction.", key="extract_consent")
    if st.button("Extract candidate fields", disabled=not extract_consent, key="extract_button"):
        try:
            st.session_state["extraction_preview"] = extract_invoice_fields(
                invoice_text, confirmed_external_processing=True
            )
        except Exception as exc:
            st.error(f"Extraction unavailable ({type(exc).__name__}). Check model setup and try again.")
    if st.session_state.get("extraction_preview"):
        st.markdown("**Candidate extraction · review every field before use**")
        st.json(st.session_state["extraction_preview"])
        st.caption("Extracted values are not automatically inserted into the reconciliation batch.")
with st.expander("Rule notes and limitations", expanded=False):
    st.subheader("What this prototype checks")
    st.markdown("""
    - PO/line/supplier/item/currency linkage and supplier/recipient GSTIN consistency.
    - Quantity against ordered and received amounts; cumulative invoice quantity per PO line.
    - Unit-price variance, using the selected tolerance and PO price as the denominator.
    - Taxable amount arithmetic and tax amount calculated from the stated rate.
    - Duplicate supplier invoice numbers after normalizing case, spaces, hyphens, and slashes.
    - Invoice remittance account compared with the supplied vendor master.

    GST checks are cross-document screening checks, not tax compliance advice. Risk indicators are not proof of fraud. See `PROBLEM_SPEC.md` for exact rules and limitations.
    """)

st.divider()
st.caption("LedgerLens is a human-review aid. Confirm invoice, purchase, receipt, tax, and vendor records using your approved finance controls before payment.")
