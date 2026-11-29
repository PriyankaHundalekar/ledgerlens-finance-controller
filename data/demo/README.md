# Synthetic CSV test data

These four files are fictional examples for trying the CSV upload workflow. They contain no real supplier, tax, invoice, or bank data.

Select **Upload four CSVs** in the app, choose all four files, then click **Submit files and run reconciliation**:

- `purchase_orders.csv`
- `receipts.csv`
- `invoices.csv`
- `vendors.csv`

Expected result: one clean match and three review cases (price variance, GST-rate mismatch, and changed remittance account).
