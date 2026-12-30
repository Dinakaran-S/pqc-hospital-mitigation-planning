import pytest
from hospmit.phase2_v2 import Phase2Config, run_phase2_summary


def test_phase2_rejects_retired_all_window():
    cfg = Phase2Config(window="all")
    with pytest.raises(ValueError, match="retired 'all' window"):
        run_phase2_summary(cfg)


def test_phase2_is_deterministic_and_isolated():
    cfg = Phase2Config(n_assets=12, seed=19, n_draws=100)
    r1 = run_phase2_summary(cfg)
    r2 = run_phase2_summary(cfg)
    assert r1 == r2
    assert r1["window"] == "before_arrival"