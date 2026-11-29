# Synthetic CSV test data

These four files are fictional examples for trying the CSV upload workflow. They contain no real supplier, tax, invoice, or bank data.

Upload all four files together in the app's **Upload four CSVs** mode:

- `purchase_orders.csv`
- `receipts.csv`
- `invoices.csv`
- `vendors.csv`

Expected result: one clean match and three review cases (price variance, GST-rate mismatch, and changed remittance account).
