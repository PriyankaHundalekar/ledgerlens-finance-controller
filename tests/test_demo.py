from reconcile.batch_check import EXPECTED_STATUSES, run_synthetic_batch_check


def test_synthetic_dashboard_batch_has_stable_expected_statuses():
    assert run_synthetic_batch_check() == EXPECTED_STATUSES
