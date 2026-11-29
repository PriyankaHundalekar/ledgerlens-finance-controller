from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest


FIXTURE_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture
def clean_batch():
    """A fully synthetic, internally consistent three-way match."""
    return {
        "purchase_orders": [{
            "po_id": "PO-SYN-1001",
            "po_line_id": "LINE-1",
            "supplier_id": "SUP-SYN-1",
            "supplier_gstin": "SYNTH-SUPPLIER-GSTIN-A",
            "buyer_gstin": "SYNTH-BUYER-GSTIN-A",
            "item_code": "SKU-SYN-1",
            "ordered_qty": "10",
            "unit_price": "1000.00",
            "tax_rate": "18.00",
            "currency": "INR",
        }],
        "receipts": [{
            "receipt_id": "GRN-SYN-1",
            "po_id": "PO-SYN-1001",
            "po_line_id": "LINE-1",
            "received_qty": "10",
        }],
        "invoices": [{
            "invoice_id": "INV-SYN-1",
            "invoice_line_id": "INV-LINE-1",
            "supplier_id": "SUP-SYN-1",
            "supplier_invoice_no": "SYN-INV-001",
            "invoice_date": "2026-11-20",
            "po_id": "PO-SYN-1001",
            "po_line_id": "LINE-1",
            "supplier_gstin": "SYNTH-SUPPLIER-GSTIN-A",
            "buyer_gstin": "SYNTH-BUYER-GSTIN-A",
            "bank_account": "SYNTH-BANK-ACCOUNT-001",
            "item_code": "SKU-SYN-1",
            "quantity": "10",
            "unit_price": "1000.00",
            "taxable_amount": "10000.00",
            "tax_rate": "18.00",
            "tax_amount": "1800.00",
            "currency": "INR",
            "description": "Synthetic industrial fasteners",
        }],
        "vendors": [{
            "supplier_id": "SUP-SYN-1",
            "supplier_gstin": "SYNTH-SUPPLIER-GSTIN-A",
            "verified_bank_account": "SYNTH-BANK-ACCOUNT-001",
        }],
    }


def apply_fixture(batch: dict, fixture: dict) -> dict:
    result = copy.deepcopy(batch)
    for mutation in fixture.get("mutations", []):
        record = mutation["record"]
        index = mutation.get("index", 0)
        result[record][index].update(mutation["set"])
    for record, values in fixture.get("append", {}).items():
        result[record].extend(values)
    return result


@pytest.fixture(params=sorted(FIXTURE_DIR.glob("*.json")), ids=lambda path: path.stem)
def scenario(request, clean_batch):
    fixture = json.loads(request.param.read_text(encoding="utf-8"))
    return fixture, apply_fixture(clean_batch, fixture)
