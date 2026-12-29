from hospmit.analysis import ablation_experiment, breakeven_experiment, paired_stats


def test_ablation_orders_action_sets():
    rows = ablation_experiment(seeds=(0, 1))
    blocked = {r["action_set"]: r["mean_relative_exposure"] for r in rows if r["vendor_mode"] == "blocked"}
    assert blocked["all_actions"] <= min(blocked.values()) + 1e-9
    assert blocked["migrate_only"] >= blocked["no_hybridize"]


def test_breakeven_gap_grows_with_effectiveness():
    rows = breakeven_experiment(seeds=(0,), scales=(0.0, 1.0))
    gaps = [r["mean_gap_vs_migrate_only"] for r in rows if r["vendor_mode"] == "blocked"]
    assert gaps[0] >= -1e-9 and gaps[1] > gaps[0]


def test_paired_stats_interval_contains_mean():
    rows = paired_stats(planners=("rank_risk",), seeds=(0, 1, 2, 3), n_boot=200)
    for r in rows:
        assert r["ci95_low"] <= r["mean_diff_vs_optimizer"] <= r["ci95_high"]
        assert "optimizer_wins_share" not in r          # a win count restates "exact solver cannot lose"
        assert r["mean_diff_vs_optimizer"] >= -1e-9
