import pytest

from hospmit.regime import (fanout_experiment, gateway_sensitivity,
                            lattice_experiment, regime_map, summarise_fanout)


def test_fanout_shared_aware_beats_ranking_and_has_zero_regret():
    rows = fanout_experiment(seeds=(0, 1), fanouts=(5, 10), budgets=(0.25,), sim_runs=100)
    summ = {(r["fanout"], r["method"]): r for r in summarise_fanout(rows)}
    for f in (5, 10):
        assert summ[(f, "shared_optimizer")]["mean_regret"] == pytest.approx(0.0, abs=1e-9)
        assert summ[(f, "rank_risk")]["mean_regret"] > 0.2


def test_lattice_has_eight_configs_and_shapley_sums_to_total_gain():
    rows = lattice_experiment(seeds=(0, 1))
    cfg = {(r["menu"], r["shared"], r["vendor_aware"]): r["mean_relative_exposure"]
           for r in rows if r["row"] == "config"}
    assert len(cfg) == 8
    shap = sum(r["gain_share_of_defer"] for r in rows if r["row"] == "shapley_gain")
    assert shap == pytest.approx(cfg[(0, 0, 0)] - cfg[(1, 1, 1)], abs=2e-3)


def test_gateway_sensitivity_gain_shrinks_with_price():
    rows = gateway_sensitivity(seeds=(0,), costs=(20, 320), effectiveness=(0.9,))
    cheap, dear = rows
    assert cheap["gain_from_shared_actions"] > dear["gain_from_shared_actions"]
    assert dear["gain_from_shared_actions"] == pytest.approx(0.0, abs=1e-9)


def test_regime_map_shapes():
    rows = regime_map(seeds=(0,), fanouts=(1, 10), blocked=(0.0, 0.3))
    assert len(rows) == 4
    assert all(r["mean_regret_of_ranking"] >= -1e-9 for r in rows)


def test_harvest_sensitivity_shared_aware_advantage_shrinks_when_breaches_dominate():
    from hospmit.regime import harvest_sensitivity
    rows = harvest_sensitivity(seeds=(0, 1), sim_runs=100)
    v = {(r["harvest_world"], r["method"]): r["sim_rel_exposure"] for r in rows}
    gap = {w: v[(w, "migrate_only")] - v[(w, "shared_optimizer")]
           for w in ("assumed", "breach-heavy", "wan-only")}
    assert all(g > 0 for g in gap.values())            # still ahead in every world
    assert gap["breach-heavy"] < gap["assumed"] < gap["wan-only"]
