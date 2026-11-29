from reconcile.demo import demo_batch
from reconcile.engine import reconcile_batch
from reconcile.report import build_exception_report_csv, review_value_by_currency


def test_review_value_is_summed_by_currency():
    batch = demo_batch()
    batch["invoices"][1]["currency"] = "USD"
    results = reconcile_batch(**batch)

    assert review_value_by_currency(batch["invoices"], results) == [
        {"Currency": "INR", "Review lines": 2, "Value awaiting review": "56400.00"},
        {"Currency": "USD", "Review lines": 1, "Value awaiting review": "12272.00"},
    ]


def test_exception_report_has_findings_but_never_exports_bank_accounts():
    batch = demo_batch()
    results = reconcile_batch(**batch)

    report = build_exception_report_csv(batch["invoices"], results)

    assert "PRICE_VARIANCE_OVER_TOLERANCE" in report
    assert "GST_RATE_MISMATCH" in report
    assert "BANK_ACCOUNT_MISMATCH" in report
    assert "INV-SYN-902" in report
    assert "SYNTH-ACCOUNT-ORCHID" not in report
    assert "SYNTH-ACCOUNT-CHANGED" not in report


def test_review_value_is_not_reported_as_complete_when_an_amount_is_invalid():
    batch = demo_batch()
    batch["invoices"][1]["tax_amount"] = "not-a-number"
    results = reconcile_batch(**batch)

    assert review_value_by_currency(batch["invoices"], results) == [
        {"Currency": "INR", "Review lines": 3, "Value awaiting review": "Not calculated"},
    ]
