"""Deterministic three-way matching rules using Decimal arithmetic only."""

from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Any


CENT = Decimal("0.01")
ZERO = Decimal("0")
DEFAULT_PRICE_TOLERANCE = Decimal("1.00")


@dataclass(frozen=True)
class Finding:
    code: str
    severity: str
    message: str
    expected: str | None = None
    actual: str | None = None


@dataclass(frozen=True)
class MatchResult:
    invoice_id: str
    invoice_line_id: str
    status: str
    findings: tuple[Finding, ...]


def _decimal(value: Any) -> Decimal:
    if isinstance(value, (bool, float)) or value is None:
        raise InvalidOperation
    result = Decimal(str(value).strip())
    if not result.is_finite():
        raise InvalidOperation
    return result


def _text(value: Any) -> str:
    return str(value or "").strip()


def _key(po_id: Any, po_line_id: Any) -> tuple[str, str]:
    return _text(po_id), _text(po_line_id)


def _normalized_invoice_number(value: Any) -> str:
    return re.sub(r"[\s/-]+", "", _text(value).casefold())


def _add(
    findings: list[Finding], code: str, message: str,
    expected: Any = None, actual: Any = None, severity: str = "medium",
) -> None:
    findings.append(Finding(
        code=code,
        severity=severity,
        message=message,
        expected=None if expected is None else str(expected),
        actual=None if actual is None else str(actual),
    ))


def _index_unique(records: list[dict], id_fields: tuple[str, ...]) -> tuple[dict, set]:
    grouped: dict[tuple[str, ...], list[dict]] = {}
    for record in records:
        key = tuple(_text(record.get(field)) for field in id_fields)
        if all(key):
            grouped.setdefault(key, []).append(record)
    duplicates = {key for key, values in grouped.items() if len(values) > 1}
    return {key: values[0] for key, values in grouped.items()}, duplicates


def reconcile_batch(
    purchase_orders: list[dict],
    receipts: list[dict],
    invoices: list[dict],
    vendors: list[dict],
    *,
    price_tolerance_percent: Decimal = DEFAULT_PRICE_TOLERANCE,
) -> list[MatchResult]:
    """Match invoice lines to PO/receipt/vendor data and return explainable results.

    A ``MATCH`` means only that the configured checks found no exception. It is
    never payment authorization. Inputs use decimal strings or ``Decimal`` for
    quantities and money; floats are rejected as an ambiguous finance input.
    """
    try:
        tolerance = _decimal(price_tolerance_percent)
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise ValueError("price_tolerance_percent must be a Decimal or decimal string") from exc
    if tolerance < ZERO:
        raise ValueError("price_tolerance_percent must be non-negative")

    po_index, duplicate_po_keys = _index_unique(purchase_orders, ("po_id", "po_line_id"))
    vendor_index, duplicate_vendor_ids = _index_unique(vendors, ("supplier_id",))

    received: dict[tuple[str, str], Decimal] = {}
    invalid_receipts: set[tuple[str, str]] = set()
    for receipt in receipts:
        po_key = _key(receipt.get("po_id"), receipt.get("po_line_id"))
        if not all(po_key):
            continue
        try:
            quantity = _decimal(receipt.get("received_qty"))
            if quantity < ZERO:
                raise InvalidOperation
        except (InvalidOperation, ValueError):
            invalid_receipts.add(po_key)
            continue
        received[po_key] = received.get(po_key, ZERO) + quantity

    duplicate_numbers: dict[tuple[str, str], set[str]] = {}
    invoice_line_counts: dict[tuple[str, str], int] = {}
    for invoice in invoices:
        invoice_id = _text(invoice.get("invoice_id"))
        line_id = _text(invoice.get("invoice_line_id"))
        if invoice_id and line_id:
            line_key = (invoice_id, line_id)
            invoice_line_counts[line_key] = invoice_line_counts.get(line_key, 0) + 1
        normalized = _normalized_invoice_number(invoice.get("supplier_invoice_no"))
        supplier_id = _text(invoice.get("supplier_id")).casefold()
        if supplier_id and normalized:
            duplicate_numbers.setdefault((supplier_id, normalized), set()).add(invoice_id)

    cumulative_qty: dict[tuple[str, str], Decimal] = {}
    for invoice in invoices:
        po_key = _key(invoice.get("po_id"), invoice.get("po_line_id"))
        if not all(po_key):
            continue
        try:
            quantity = _decimal(invoice.get("quantity"))
            if quantity >= ZERO:
                cumulative_qty[po_key] = cumulative_qty.get(po_key, ZERO) + quantity
        except (InvalidOperation, ValueError):
            continue

    results: list[MatchResult] = []
    for index, invoice in enumerate(invoices, start=1):
        invoice_id = _text(invoice.get("invoice_id")) or f"ROW-{index}"
        line_id = _text(invoice.get("invoice_line_id")) or f"LINE-{index}"
        findings: list[Finding] = []
        po_key = _key(invoice.get("po_id"), invoice.get("po_line_id"))
        po = po_index.get(po_key)
        supplier_id = _text(invoice.get("supplier_id"))
        vendor = vendor_index.get((supplier_id,))

        for field, value in (("invoice_id", invoice.get("invoice_id")),
                             ("invoice_line_id", invoice.get("invoice_line_id")),
                             ("supplier_invoice_no", invoice.get("supplier_invoice_no"))):
            if not _text(value):
                _add(findings, "MISSING_INVOICE_IDENTIFIER",
                     f"Required invoice field {field} is missing.", field, "missing", "high")

        if (supplier_id,) in duplicate_vendor_ids:
            _add(findings, "DUPLICATE_VENDOR_RECORD",
                 "Vendor master contains more than one record for this supplier.",
                 "one vendor record per supplier", supplier_id, "high")

        if invoice_line_counts.get((invoice_id, line_id), 0) > 1:
            _add(findings, "DUPLICATE_INVOICE_LINE", "Invoice line identifier is repeated in this batch.",
                 "unique invoice_id + invoice_line_id", f"{invoice_id}/{line_id}", "high")

        invoice_number_key = (
            supplier_id.casefold(), _normalized_invoice_number(invoice.get("supplier_invoice_no"))
        )
        if (invoice_number_key[0] and invoice_number_key[1]
                and len(duplicate_numbers.get(invoice_number_key, set())) > 1):
            _add(findings, "DUPLICATE_SUPPLIER_INVOICE",
                 "Supplier invoice number repeats in this batch after normalizing case, spaces, hyphens, and slashes.",
                 "one invoice number per supplier", invoice.get("supplier_invoice_no"), "high")

        if not po:
            _add(findings, "PO_NOT_FOUND", "Purchase order line was not found.",
                 "/".join(po_key), None, "high")
        elif po_key in duplicate_po_keys:
            _add(findings, "DUPLICATE_PO_LINE", "Purchase order line key is ambiguous in the input.",
                 "one PO line per key", "/".join(po_key), "high")
        else:
            po_supplier = _text(po.get("supplier_id"))
            if supplier_id != po_supplier:
                _add(findings, "SUPPLIER_MISMATCH", "Invoice supplier does not match the purchase order.",
                     po_supplier, supplier_id, "high")

            item_code = _text(invoice.get("item_code"))
            if item_code != _text(po.get("item_code")):
                _add(findings, "ITEM_MISMATCH", "Invoice item code does not match the purchase order line.",
                     po.get("item_code"), item_code)

            invoice_currency = _text(invoice.get("currency")).upper()
            po_currency = _text(po.get("currency")).upper()
            if len(invoice_currency) != 3 or not invoice_currency.isalpha():
                _add(findings, "INVALID_CURRENCY_CODE", "Invoice currency must be a 3-letter code.",
                     "3 alphabetic characters", invoice_currency, "high")
            if len(po_currency) != 3 or not po_currency.isalpha():
                _add(findings, "INVALID_CURRENCY_CODE", "Purchase order currency must be a 3-letter code.",
                     "3 alphabetic characters", po_currency, "high")
            if invoice_currency != po_currency:
                _add(findings, "CURRENCY_MISMATCH", "Invoice currency does not match the purchase order.",
                     po_currency, invoice_currency, "high")

            if vendor:
                invoice_gstin = _text(invoice.get("supplier_gstin")).upper()
                vendor_gstin = _text(vendor.get("supplier_gstin")).upper()
                if invoice_gstin != vendor_gstin:
                    _add(findings, "SUPPLIER_GSTIN_MISMATCH", "Invoice supplier GSTIN does not match the vendor master.",
                         vendor_gstin, invoice_gstin, "high")
                if vendor_gstin != _text(po.get("supplier_gstin")).upper():
                    _add(findings, "VENDOR_PO_GSTIN_MISMATCH", "Vendor master and purchase order supplier GSTIN differ.",
                         vendor_gstin, po.get("supplier_gstin"), "high")
            elif po_supplier:
                _add(findings, "VENDOR_NOT_FOUND", "Supplier is missing from the vendor master.",
                     "one vendor record", supplier_id, "high")

            invoice_buyer_gstin = _text(invoice.get("buyer_gstin")).upper()
            po_buyer_gstin = _text(po.get("buyer_gstin")).upper()
            if invoice_buyer_gstin != po_buyer_gstin:
                _add(findings, "BUYER_GSTIN_MISMATCH", "Invoice recipient GSTIN does not match the purchase order.",
                     po_buyer_gstin, invoice_buyer_gstin, "high")

            invoice_tax_rate = _safe_decimal(invoice.get("tax_rate"), findings, "INVALID_TAX_RATE", "tax rate")
            po_tax_rate = _safe_decimal(po.get("tax_rate"), findings, "INVALID_PO_TAX_RATE", "PO tax rate")
            if invoice_tax_rate is not None and po_tax_rate is not None and invoice_tax_rate != po_tax_rate:
                _add(findings, "GST_RATE_MISMATCH", "Invoice tax rate differs from the purchase order line.",
                     po_tax_rate, invoice_tax_rate)

            invoice_qty = _safe_decimal(invoice.get("quantity"), findings, "INVALID_INVOICE_QUANTITY", "invoice quantity")
            po_qty = _safe_decimal(po.get("ordered_qty"), findings, "INVALID_PO_QUANTITY", "ordered quantity")
            if invoice_qty is not None and invoice_qty <= ZERO:
                _add(findings, "INVALID_INVOICE_QUANTITY", "Invoice quantity must be greater than zero.",
                     "> 0", invoice_qty)
            if po_qty is not None and po_qty < ZERO:
                _add(findings, "INVALID_PO_QUANTITY", "Purchase order quantity cannot be negative.",
                     ">= 0", po_qty)
            received_qty = received.get(po_key, ZERO)
            if po_key in invalid_receipts:
                _add(findings, "INVALID_RECEIPT_QUANTITY", "At least one receipt quantity for this PO line is invalid.",
                     "valid non-negative receipt quantities", None, "high")
            if invoice_qty is not None and po_qty is not None and invoice_qty > po_qty:
                _add(findings, "INVOICE_QTY_EXCEEDS_ORDERED", "Invoice quantity exceeds the ordered quantity.",
                     po_qty, invoice_qty, "high")
            if invoice_qty is not None and invoice_qty > received_qty:
                _add(findings, "INVOICE_QTY_EXCEEDS_RECEIVED", "Invoice quantity exceeds the quantity received for this PO line.",
                     received_qty, invoice_qty, "high")
            if cumulative_qty.get(po_key, ZERO) > received_qty:
                _add(findings, "CUMULATIVE_QTY_EXCEEDS_RECEIVED",
                     "Invoices in this batch cumulatively exceed the quantity received for this PO line.",
                     received_qty, cumulative_qty[po_key], "high")
            if po_qty is not None and cumulative_qty.get(po_key, ZERO) > po_qty:
                _add(findings, "CUMULATIVE_QTY_EXCEEDS_ORDERED",
                     "Invoices in this batch cumulatively exceed the purchase-order quantity for this line.",
                     po_qty, cumulative_qty[po_key], "high")

            po_price = _safe_decimal(po.get("unit_price"), findings, "INVALID_PO_UNIT_PRICE", "PO unit price")
            invoice_price = _safe_decimal(invoice.get("unit_price"), findings,
                                           "INVALID_INVOICE_UNIT_PRICE", "invoice unit price")
            if po_price is not None and po_price <= ZERO:
                _add(findings, "INVALID_PO_UNIT_PRICE", "Purchase order unit price must be greater than zero.",
                     "> 0", po_price, "high")
            elif po_price is not None and invoice_price is not None:
                variance = abs(invoice_price - po_price) * Decimal("100") / po_price
                if variance > tolerance:
                    _add(findings, "PRICE_VARIANCE_OVER_TOLERANCE",
                         "Invoice unit price variance is above the configured tolerance.",
                         f"at most {tolerance}%", f"{variance.quantize(Decimal('0.0001'), rounding=ROUND_HALF_UP)}%", "high")

            taxable = _safe_decimal(invoice.get("taxable_amount"), findings,
                                    "INVALID_TAXABLE_AMOUNT", "taxable amount")
            tax_amount = _safe_decimal(invoice.get("tax_amount"), findings,
                                       "INVALID_TAX_AMOUNT", "tax amount")
            if invoice_qty is not None and invoice_price is not None and taxable is not None:
                calculated_base = invoice_qty * invoice_price
                if abs(taxable - calculated_base) > CENT:
                    _add(findings, "TAXABLE_AMOUNT_MISMATCH",
                         "Taxable amount differs from invoice quantity multiplied by unit price.",
                         calculated_base.quantize(CENT, rounding=ROUND_HALF_UP), taxable)
            if taxable is not None and invoice_tax_rate is not None and tax_amount is not None:
                calculated_tax = (taxable * invoice_tax_rate / Decimal("100")).quantize(
                    CENT, rounding=ROUND_HALF_UP
                )
                if abs(tax_amount - calculated_tax) > CENT:
                    _add(findings, "GST_AMOUNT_MISMATCH",
                         "Tax amount differs from taxable amount multiplied by the stated tax rate.",
                         calculated_tax, tax_amount)

        if vendor:
            expected_account = _text(vendor.get("verified_bank_account"))
            invoice_account = _text(invoice.get("bank_account"))
            if not invoice_account:
                _add(findings, "BANK_ACCOUNT_MISSING", "Invoice has no remittance account to verify.",
                     expected_account or "known vendor account", "missing", "high")
            elif expected_account and invoice_account != expected_account:
                _add(findings, "BANK_ACCOUNT_MISMATCH",
                     "Invoice remittance account differs from the vendor master; independently verify before payment.",
                     expected_account, invoice_account, "high")

        results.append(MatchResult(
            invoice_id=invoice_id,
            invoice_line_id=line_id,
            status="REVIEW" if findings else "MATCH",
            findings=tuple(findings),
        ))
    return results


def _safe_decimal(value: Any, findings: list[Finding], code: str, label: str) -> Decimal | None:
    try:
        result = _decimal(value)
        if result < ZERO:
            _add(findings, code, f"{label.capitalize()} cannot be negative.", ">= 0", result)
            return None
        return result
    except (InvalidOperation, ValueError, TypeError):
        _add(findings, code, f"{label.capitalize()} must be a finite decimal value.",
             "decimal string", value, "high")
        return None
