"""Clearly synthetic inputs for the public controller-dashboard demo."""

from __future__ import annotations


def demo_batch() -> dict[str, list[dict[str, str]]]:
    po_common = {
        "supplier_id": "SUP-SYN-ORCHID",
        "supplier_gstin": "SYNTH-GSTIN-ORCHID",
        "buyer_gstin": "SYNTH-GSTIN-BUYER",
        "currency": "INR",
        "tax_rate": "18.00",
    }
    purchase_orders = [
        {**po_common, "po_id": "PO-SYN-410", "po_line_id": "10", "item_code": "PUMP-SYN-1", "ordered_qty": "8", "unit_price": "18000.00"},
        {**po_common, "po_id": "PO-SYN-411", "po_line_id": "20", "item_code": "VALVE-SYN-2", "ordered_qty": "20", "unit_price": "500.00"},
        {**po_common, "po_id": "PO-SYN-412", "po_line_id": "30", "item_code": "CABLE-SYN-3", "ordered_qty": "100", "unit_price": "200.00"},
        {**po_common, "po_id": "PO-SYN-413", "po_line_id": "40", "item_code": "FILTER-SYN-4", "ordered_qty": "12", "unit_price": "2500.00"},
    ]
    receipts = [
        {"receipt_id": "GRN-SYN-801", "po_id": "PO-SYN-410", "po_line_id": "10", "received_qty": "8"},
        {"receipt_id": "GRN-SYN-802", "po_id": "PO-SYN-411", "po_line_id": "20", "received_qty": "20"},
        {"receipt_id": "GRN-SYN-803", "po_id": "PO-SYN-412", "po_line_id": "30", "received_qty": "100"},
        {"receipt_id": "GRN-SYN-804", "po_id": "PO-SYN-413", "po_line_id": "40", "received_qty": "12"},
    ]
    invoice_common = {
        "supplier_id": "SUP-SYN-ORCHID",
        "supplier_gstin": "SYNTH-GSTIN-ORCHID",
        "buyer_gstin": "SYNTH-GSTIN-BUYER",
        "currency": "INR",
        "tax_rate": "18.00",
        "invoice_date": "2026-11-24",
    }
    invoices = [
        {**invoice_common, "invoice_id": "INV-SYN-901", "invoice_line_id": "1", "supplier_invoice_no": "ORC-901", "po_id": "PO-SYN-410", "po_line_id": "10", "bank_account": "SYNTH-ACCOUNT-ORCHID", "item_code": "PUMP-SYN-1", "quantity": "8", "unit_price": "18000.00", "taxable_amount": "144000.00", "tax_amount": "25920.00", "description": "Synthetic pump assembly"},
        {**invoice_common, "invoice_id": "INV-SYN-902", "invoice_line_id": "1", "supplier_invoice_no": "ORC-902", "po_id": "PO-SYN-411", "po_line_id": "20", "bank_account": "SYNTH-ACCOUNT-ORCHID", "item_code": "VALVE-SYN-2", "quantity": "20", "unit_price": "520.00", "taxable_amount": "10400.00", "tax_amount": "1872.00", "description": "Synthetic valve set"},
        {**invoice_common, "invoice_id": "INV-SYN-903", "invoice_line_id": "1", "supplier_invoice_no": "ORC-903", "po_id": "PO-SYN-412", "po_line_id": "30", "bank_account": "SYNTH-ACCOUNT-ORCHID", "item_code": "CABLE-SYN-3", "quantity": "100", "unit_price": "200.00", "taxable_amount": "20000.00", "tax_rate": "5.00", "tax_amount": "1000.00", "description": "Synthetic cable bundle"},
        {**invoice_common, "invoice_id": "INV-SYN-904", "invoice_line_id": "1", "supplier_invoice_no": "ORC-904", "po_id": "PO-SYN-413", "po_line_id": "40", "bank_account": "SYNTH-ACCOUNT-CHANGED", "item_code": "FILTER-SYN-4", "quantity": "12", "unit_price": "2500.00", "taxable_amount": "30000.00", "tax_amount": "5400.00", "description": "Synthetic filter cartridges"},
    ]
    vendors = [{
        "supplier_id": "SUP-SYN-ORCHID",
        "supplier_gstin": "SYNTH-GSTIN-ORCHID",
        "verified_bank_account": "SYNTH-ACCOUNT-ORCHID",
    }]
    return {
        "purchase_orders": purchase_orders,
        "receipts": receipts,
        "invoices": invoices,
        "vendors": vendors,
    }
