"""Scheduled synthetic reconciliation smoke check for CI."""

from __future__ import annotations

from .demo import demo_batch
from .engine import reconcile_batch


EXPECTED_STATUSES = {
    "INV-SYN-901": "MATCH",
    "INV-SYN-902": "REVIEW",
    "INV-SYN-903": "REVIEW",
    "INV-SYN-904": "REVIEW",
}


def run_synthetic_batch_check() -> dict[str, str]:
    results = reconcile_batch(**demo_batch())
    actual = {result.invoice_id: result.status for result in results}
    if actual != EXPECTED_STATUSES:
        raise SystemExit(f"Synthetic batch statuses changed: expected {EXPECTED_STATUSES}, got {actual}")
    return actual


if __name__ == "__main__":
    statuses = run_synthetic_batch_check()
    print(f"Synthetic reconciliation OK: {len(statuses)} lines; {sum(s == 'MATCH' for s in statuses.values())} match; {sum(s == 'REVIEW' for s in statuses.values())} need review.")
