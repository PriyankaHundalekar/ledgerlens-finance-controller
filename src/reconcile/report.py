"""Privacy-conscious summaries and exports for invoice lines needing review."""

from __future__ import annotations

import csv
import io
from decimal import Decimal, InvalidOperation
from typing import Any

from .engine import MatchResult


def review_value_by_currency(
    invoices: list[dict[str, Any]], results: list[MatchResult]
) -> list[dict[str, str | int]]:
    """Sum invoice totals for review lines without combining currencies."""
    invoice_by_key = {
        (str(invoice.get("invoice_id", "")), str(invoice.get("invoice_line_id", ""))): invoice
        for invoice in invoices
    }
    totals: dict[str, Decimal | None] = {}
    counts: dict[str, int] = {}

    for result in results:
        if result.status != "REVIEW":
            continue
        invoice = invoice_by_key.get((result.invoice_id, result.invoice_line_id), {})
        currency = str(invoice.get("currency", "") or "UNKNOWN").strip().upper()
        line_total = _invoice_total(invoice)
        counts[currency] = counts.get(currency, 0) + 1
        if currency not in totals:
            totals[currency] = line_total
        elif totals[currency] is None or line_total is None:
            totals[currency] = None
        else:
            totals[currency] += line_total

    return [
        {
            "Currency": currency,
            "Review lines": counts[currency],
            "Value awaiting review": (
                format(totals[currency], "f") if totals[currency] is not None else "Not calculated"
            ),
        }
        for currency in sorted(counts)
    ]


def build_exception_report_csv(
    invoices: list[dict[str, Any]], results: list[MatchResult]
) -> str:
    """Create one export row per finding, omitting bank and GST account values."""
    invoice_by_key = {
        (str(invoice.get("invoice_id", "")), str(invoice.get("invoice_line_id", ""))): invoice
        for invoice in invoices
    }
    fields = [
        "invoice_id",
        "invoice_line_id",
        "supplier_invoice_no",
        "po_id",
        "po_line_id",
        "currency",
        "invoice_total",
        "severity",
        "finding_code",
        "finding",
    ]
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=fields, lineterminator="\n")
    writer.writeheader()

    for result in results:
        if result.status != "REVIEW":
            continue
        invoice = invoice_by_key.get((result.invoice_id, result.invoice_line_id), {})
        row = {
            "invoice_id": result.invoice_id,
            "invoice_line_id": result.invoice_line_id,
            "supplier_invoice_no": str(invoice.get("supplier_invoice_no", "")),
            "po_id": str(invoice.get("po_id", "")),
            "po_line_id": str(invoice.get("po_line_id", "")),
            "currency": str(invoice.get("currency", "")),
            "invoice_total": _format_invoice_total(invoice),
        }
        for finding in result.findings:
            writer.writerow({
                **row,
                "severity": finding.severity,
                "finding_code": finding.code,
                "finding": finding.message,
            })
    return output.getvalue()


def _invoice_total(invoice: dict[str, Any]) -> Decimal | None:
    taxable = _decimal_or_none(invoice.get("taxable_amount"))
    tax = _decimal_or_none(invoice.get("tax_amount"))
    if taxable is None or tax is None:
        return None
    return taxable + tax


def _format_invoice_total(invoice: dict[str, Any]) -> str:
    total = _invoice_total(invoice)
    return format(total, "f") if total is not None else ""


def _decimal_or_none(value: Any) -> Decimal | None:
    if value is None or isinstance(value, (bool, float)):
        return None
    try:
        number = Decimal(str(value).strip())
    except (InvalidOperation, ValueError):
        return None
    return number if number.is_finite() else None
