from __future__ import annotations

import pytest

from reconcile.csvio import CSVInputError, parse_csv_records


REQUIRED = {"invoice_id", "amount"}


def test_csv_parser_normalizes_header_case_and_utf8_bom():
    records = parse_csv_records("\ufeffInvoice_ID, Amount \nINV-SYN-1,10.00\n", REQUIRED, "invoice")
    assert records == [{"invoice_id": "INV-SYN-1", "amount": "10.00"}]


def test_csv_parser_rejects_missing_required_headers():
    with pytest.raises(CSVInputError, match="missing required columns"):
        parse_csv_records("invoice_id\nINV-SYN-1\n", REQUIRED, "invoice")


def test_csv_parser_rejects_duplicate_headers_after_normalization():
    with pytest.raises(CSVInputError, match="duplicate column names"):
        parse_csv_records("invoice_id,INVOICE_ID,amount\nINV-1,INV-2,10\n", REQUIRED, "invoice")


def test_csv_parser_rejects_rows_with_extra_values():
    with pytest.raises(CSVInputError, match="row 2 has more values"):
        parse_csv_records("invoice_id,amount\nINV-1,10,extra\n", REQUIRED, "invoice")


def test_csv_parser_skips_blank_rows_and_preserves_missing_cells_for_validation():
    records = parse_csv_records("invoice_id,amount,description\n\nINV-1,,Synthetic\n", REQUIRED, "invoice")
    assert records == [{"invoice_id": "INV-1", "amount": "", "description": "Synthetic"}]
