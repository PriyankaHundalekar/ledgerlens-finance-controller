from __future__ import annotations

import copy
from decimal import Decimal

import pytest

from reconcile.engine import reconcile_batch


def test_synthetic_scenarios_have_expected_status_and_findings(scenario):
    fixture, batch = scenario
    results = reconcile_batch(**batch)

    assert results, fixture["name"]
    codes = {finding.code for result in results for finding in result.findings}
    if fixture["expected_status"] == "MATCH":
        assert all(result.status == "MATCH" for result in results)
        assert codes == set()
    else:
        assert fixture["expected_code"] in codes
        assert any(result.status == "REVIEW" for result in results)


def test_price_tolerance_is_configurable(clean_batch):
    clean_batch["invoices"][0].update({
        "unit_price": "1010.00",
        "taxable_amount": "10100.00",
        "tax_amount": "1818.00",
    })
    results = reconcile_batch(**clean_batch, price_tolerance_percent=Decimal("0.50"))
    assert results[0].status == "REVIEW"
    assert any(f.code == "PRICE_VARIANCE_OVER_TOLERANCE" for f in results[0].findings)


def test_non_positive_po_price_is_a_review_finding(clean_batch):
    clean_batch["purchase_orders"][0]["unit_price"] = "0"
    results = reconcile_batch(**clean_batch)
    assert results[0].status == "REVIEW"
    assert any(f.code == "INVALID_PO_UNIT_PRICE" for f in results[0].findings)


def test_float_tolerance_is_rejected_to_keep_finance_math_explicit(clean_batch):
    with pytest.raises(ValueError, match="Decimal or decimal string"):
        reconcile_batch(**clean_batch, price_tolerance_percent=1.0)


def test_multiple_lines_for_one_supplier_invoice_are_not_a_duplicate(clean_batch):
    first = copy.deepcopy(clean_batch["invoices"][0])
    first.update({"quantity": "5", "taxable_amount": "5000.00", "tax_amount": "900.00"})
    second = copy.deepcopy(first)
    second["invoice_line_id"] = "INV-LINE-2"
    clean_batch["invoices"] = [first, second]

    results = reconcile_batch(**clean_batch)

    assert len(results) == 2
    assert all(result.status == "MATCH" for result in results)


def test_tax_rounding_uses_half_up_and_allows_one_cent(clean_batch):
    clean_batch["purchase_orders"][0].update({
        "ordered_qty": "1", "unit_price": "0.05", "tax_rate": "10.00",
    })
    clean_batch["receipts"][0]["received_qty"] = "1"
    clean_batch["invoices"][0].update({
        "quantity": "1", "unit_price": "0.05", "taxable_amount": "0.05",
        "tax_rate": "10.00", "tax_amount": "0.02",
    })
    results = reconcile_batch(**clean_batch)
    assert results[0].status == "MATCH"

    clean_batch["invoices"][0]["tax_amount"] = "0.03"
    results = reconcile_batch(**clean_batch)
    assert results[0].status == "REVIEW"
    assert any(f.code == "GST_AMOUNT_MISMATCH" for f in results[0].findings)


def test_price_variance_just_above_one_percent_is_flagged(clean_batch):
    clean_batch["invoices"][0].update({
        "unit_price": "1010.10", "taxable_amount": "10101.00", "tax_amount": "1818.18",
    })
    results = reconcile_batch(**clean_batch)
    assert any(f.code == "PRICE_VARIANCE_OVER_TOLERANCE" for f in results[0].findings)
