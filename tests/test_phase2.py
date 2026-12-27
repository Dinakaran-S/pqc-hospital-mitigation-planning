import numpy as np
import pytest

from pqcplan import phase2 as P


def test_latin_hypercube_has_one_point_per_stratum():
    u = P.latin_hypercube(50, 4, np.random.default_rng(0))
    for j in range(4):
        assert sorted((u[:, j] * 50).astype(int)) == list(range(50))


def test_draws_stay_inside_declared_ranges_and_are_reproducible():
    a, b = P.draw_parameters(40, seed=3), P.draw_parameters(40, seed=3)
    assert [d["budget_fraction"] for d in a] == [d["budget_fraction"] for d in b]
    for d in a:
        for k, (lo, hi, _) in P.RANGES.items():
            assert lo - 1e-9 <= d[k] <= hi + 1e-9
        assert d["vendor_mode"] in ("blocked", "delayed") and d["window"] in ("before_arrival", "all")


def test_lead_is_never_negative_because_the_menu_contains_migration():
    for i, p in enumerate(P.draw_parameters(25, seed=1)):
        assert P.run_draw(p, 100 + i, n_assets=30)["lead"] >= -1e-9


def test_run_draw_restores_module_globals():
    from pqcplan import model
    before = (dict(model.TRANSIT_SHARE), model.SIG_EQUIVALENT_YEARS)
    P.run_draw(P.draw_parameters(1, seed=0)[0], 7, n_assets=20)
    assert (model.TRANSIT_SHARE, model.SIG_EQUIVALENT_YEARS) == before


def test_structured_inventory_is_deterministic_and_respects_blocked_share():
    p = P.draw_parameters(1, seed=5)[0]
    p["blocked_share"] = 0.25
    a, b = P.structured_inventory(40, 9, p), P.structured_inventory(40, 9, p)
    assert a == b and sum(x.vendor_blocked for x in a) == 10


def test_spearman_detects_monotone_relationship():
    x = np.arange(30)
    assert P.spearman(x, x ** 3) == pytest.approx(1.0)
    assert P.spearman(x, -x) == pytest.approx(-1.0)


def test_failure_aware_planning_matches_naive_at_zero_failure():
    rows = P.failure_experiment(qs=(0.0,), seeds=range(2))
    by = {(r["seed"], r["plan"]): r["mean_rel_exposure"] for r in rows if r["failure_model"] == "independent per asset"}
    for s in range(2):
        assert by[(s, "shared_optimizer_naive")] == pytest.approx(by[(s, "shared_optimizer_failure_aware")], abs=1e-9)


def test_correlated_failure_raises_the_tail_not_the_mean():
    rows = P.failure_experiment(qs=(0.25,), seeds=range(3))
    def pick(model, plan, key):
        return np.mean([r[key] for r in rows if r["failure_model"] == model and r["plan"] == plan])
    plan = "shared_optimizer_naive"
    assert pick("one event per zone", plan, "cvar95_rel_exposure") > pick("independent per asset", plan, "cvar95_rel_exposure")
    assert pick("one event per zone", plan, "mean_rel_exposure") == pytest.approx(
        pick("independent per asset", plan, "mean_rel_exposure"), abs=0.02)


def test_shapley_gains_sum_to_total_gain():
    rows = P.decomposition(seeds=range(2))
    shap = sum(r["gain"] for r in rows if r["row"] == "shapley_gain")
    total = next(r["gain"] for r in rows if r["row"] == "total_gain")
    assert shap == pytest.approx(total, abs=2e-3)
