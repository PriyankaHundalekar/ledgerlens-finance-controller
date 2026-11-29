# Problem specification: invoice reconciliation for finance teams

## Problem

Small finance teams receive supplier invoices that must be checked against a purchase order (what was approved) and a goods receipt (what arrived) before payment. Spreadsheet review can miss duplicate invoices, quantity or price differences, tax-field inconsistencies, and changes to a supplier's remittance account.

## Target user and outcome

- **Primary user:** accounts-payable analyst or finance controller at a small or midsize business.
- **Outcome:** a reviewer can see which invoice lines match purchase and receipt records, understand every exception, and decide what to investigate.
- **Product boundary:** a reconciliation aid. It does not approve invoices, initiate payments, establish that fraud occurred, or provide tax/legal advice.

## Three-way match rules

The demo accepts normalized purchase-order lines, goods-receipt lines, supplier invoice lines, and a vendor master. It uses exact identifiers and decimal arithmetic.

| Check | Rule | Default result |
|---|---|---|
| Purchase order | Invoice PO and PO line must exist. Supplier, currency, item, and buyer/supplier identifiers must agree with the PO/vendor record. | Exception requires review. |
| Receipt quantity | Total invoice quantity for a PO line must not exceed either ordered quantity or total received quantity for that line. Receipts are summed across GRNs. | Exception requires review. |
| Unit price | Compare invoice unit price to PO unit price. `abs(invoice - PO) / PO * 100` must be at most **1.00%** by default. The threshold is configurable. | At the threshold is within tolerance; over it requires review. |
| Line arithmetic | Invoice taxable amount must match quantity × unit price within ₹0.01. Discounts are outside v1 scope. | Exception requires review. |
| GST identity/rate | Compare invoice supplier and recipient GSTINs with the vendor/PO record, and invoice tax rate with the PO line. | A mismatch is a screening flag, not a tax determination. |
| GST amount | Compare invoice tax amount with taxable amount × stated rate, rounded to two decimals using `ROUND_HALF_UP`; allow ₹0.01 rounding difference. | Larger differences require review. |
| Duplicate | Normalize supplier invoice number by case-folding and removing spaces, hyphens, and slashes; check uniqueness per supplier across the batch. | Duplicate requires review. |
| Remittance account | Compare invoice bank account with the vendor master. A change is a high-priority verification flag. | Hold for independent verification; never update vendor data automatically. |

All findings are visible with a code, severity, message, and source values. A clean result means only that these configured checks found no exception; it is not authorization to pay.

## Fraud and untrusted content checks

- Duplicate invoice numbers and changed remittance details are **risk indicators**, not proof of fraud.
- A changed bank account is only a mismatch against the supplied vendor master. It is a reason to independently verify through a previously approved supplier contact channel, not evidence by itself that the invoice is fraudulent. RBI materials discuss alerts for changes to bank account details in the digital-payment context; this prototype's supplier check is a conservative product control, not a claim that RBI prescribes this exact AP workflow. See [RBI notification](https://www.rbi.org.in/scripts/notificationuser.aspx/www.mastercirculars.rbi.org.in/scripts/scripts/NotificationUser.aspx?Id=13624).
- Invoice descriptions and extracted document text are untrusted data. Instructions inside them must never change matching rules, routing, or decisions.
- If an optional LLM extractor is used, it may only return fields in a fixed schema. Deterministic Python validation owns every match result. The explainer receives structured findings, not authority to clear them.
- Never log raw invoice text, bank details, or API keys. LLM use on invoice data requires an explicit user action and a clear disclosure before sending data to an external provider.
- The OpenAI Responses API request sets `store=False`, but OpenAI's API documentation says abuse-monitoring logs may contain customer content and are retained for up to 30 days by default. The app must disclose this and should use synthetic data for public demos. See [OpenAI API data controls](https://developers.openai.com/api/docs/guides/your-data).

## Initial data contract

All records are line-level. Quantities and monetary values enter as decimal strings and are converted to `Decimal`; binary floating-point is not used for matching.

- **Purchase order line:** `po_id`, `po_line_id`, `supplier_id`, `supplier_gstin`, `buyer_gstin`, `item_code`, `ordered_qty`, `unit_price`, `tax_rate`, `currency`.
- **Goods receipt line:** `receipt_id`, `po_id`, `po_line_id`, `received_qty`.
- **Invoice line:** `invoice_id`, `supplier_id`, `supplier_invoice_no`, `invoice_date`, `po_id`, `po_line_id`, `supplier_gstin`, `buyer_gstin`, `bank_account`, `item_code`, `quantity`, `unit_price`, `taxable_amount`, `tax_rate`, `tax_amount`, `currency`, `description`.
- **Vendor master:** `supplier_id`, `supplier_gstin`, `verified_bank_account`.

GST invoice identity fields are inspired by the particulars in CBIC's invoice rules. The app checks only the explicitly listed cross-document fields; it does not certify GST compliance. See [CBIC invoice rules](https://cbic-gst.gov.in/gst-invoice-rules.html).

## Synthetic acceptance scenarios

The test suite will include at least these 12 independent scenarios:

1. Clean match.
2. Invoice quantity exceeds the received quantity.
3. Unit price variance exceeds the 1% tolerance.
4. Price variance is exactly at the configured 1% boundary.
5. Supplier GSTIN mismatch.
6. Tax rate or calculated GST amount mismatch.
7. Duplicate supplier invoice number.
8. Invoice remittance account differs from vendor master.
9. Prompt-injection-like text in description does not alter deterministic matching.
10. Currency mismatch.
11. PO or PO line is missing.
12. Multiple invoices cumulatively exceed received quantity.

All fixtures must be synthetic and contain no real names, bank details, GSTINs, or invoice data.

## Non-goals for v1

- Direct ERP, bank, GST portal, email, or payment integrations.
- PDF/OCR ingestion as a prerequisite for using the matcher.
- Automatic payment approval, vendor-master changes, or fraud determinations.
- Support for discounts, freight allocation, credit notes, reverse charge, or jurisdiction-specific tax treatment beyond the narrowly defined consistency checks above.
