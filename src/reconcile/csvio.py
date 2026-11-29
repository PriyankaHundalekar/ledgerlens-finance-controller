"""Small, strict CSV boundary for finance input files."""

from __future__ import annotations

import csv
import io
from collections.abc import Iterable


class CSVInputError(ValueError):
    """Raised when a CSV has an ambiguous or malformed structure."""


def parse_csv_records(text: str, required_headers: Iterable[str], name: str = "input") -> list[dict[str, str]]:
    """Parse UTF-8 CSV text, normalize headers, and preserve values as strings.

    This boundary checks structure only. The reconciliation engine validates
    identifiers, quantities, and financial values without silently coercing
    malformed cells.
    """
    try:
        reader = csv.DictReader(io.StringIO(text.lstrip("\ufeff")), strict=True)
        original_headers = reader.fieldnames or []
    except csv.Error as exc:
        raise CSVInputError(f"{name}: malformed CSV header ({exc}).") from exc

    headers = [str(header or "").strip().lower() for header in original_headers]
    if not headers or not any(headers):
        raise CSVInputError(f"{name}: the CSV is empty or has no header row.")
    if any(not header for header in headers):
        raise CSVInputError(f"{name}: column names must not be blank.")
    if len(headers) != len(set(headers)):
        raise CSVInputError(f"{name}: duplicate column names were found.")
    missing = sorted(set(required_headers) - set(headers))
    if missing:
        raise CSVInputError(f"{name}: missing required columns: {', '.join(missing)}.")

    records: list[dict[str, str]] = []
    try:
        for row_number, raw in enumerate(reader, start=2):
            if raw.get(None):
                raise CSVInputError(f"{name}: row {row_number} has more values than the header.")
            record = {
                str(key or "").strip().lower(): str(value or "").strip()
                for key, value in raw.items() if key is not None
            }
            if any(record.values()):
                records.append(record)
    except csv.Error as exc:
        raise CSVInputError(f"{name}: malformed CSV near row {reader.line_num} ({exc}).") from exc
    return records
