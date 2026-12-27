import itertools

import numpy as np

import pqcplan
from pqcplan import PLANNER_REGISTRY, VendorPolicy, generate_inventory, make_problem, register_planner
from pqcplan.model import full_migration_cost
from pqcplan.planners import (
    defer_choices, europol_levels, make_plan, migrate_only_optimal, optimizer,
    run_planners, solve_exact,
)

RNG = lambda: np.random.default_rng(0)


def brute_force(options, budget):
    best = float("inf")
    for combo in itertools.product(*options.values()):
        if sum(o.cost for o in combo) <= budget:
            best = min(best, sum(o.exposure for o in combo))
    return best


def test_solver_matches_brute_force_both_vendor_modes():
    for vendor in (VendorPolicy("blocked"), VendorPolicy("delayed", 3.0)):
        for seed in range(3):
            assets = generate_inventory(5, seed=seed, vendor_blocked_share=0.4)
            problem = make_problem(assets, vendor=vendor)
            full = full_migration_cost(assets)
            for frac in (0.0, 0.2, 0.5, 1.0):
                budget = int(frac * full)
                picks = solve_exact(problem.options, budget)
                assert abs(sum(o.exposure for o in picks.values())
                           - brute_force(problem.options, budget)) < 1e-6


def test_zero_budget_means_defer_everything():
    problem = make_problem(generate_inventory(30, seed=2))
    plan = optimizer(problem, 0, RNG())
    assert set(plan.choices.values()) == {"defer"}


def test_more_budget_never_hurts():
    assets = generate_inventory(40, seed=7)
    problem = make_problem(assets)
    full = full_migration_cost(assets)
    values = [optimizer(problem, int(f * full), RNG()).exposure for f in (0.05, 0.1, 0.3, 0.6, 1.0)]
    assert all(a >= b - 1e-9 for a, b in zip(values, values[1:]))


def test_optimizer_dominates_every_planner_and_budgets_hold():
    for vendor in (VendorPolicy("blocked"), VendorPolicy("delayed")):
        for seed in range(4):
            assets = generate_inventory(50, seed=seed)
            problem = make_problem(assets, vendor=vendor)
            budget = int(0.2 * full_migration_cost(assets))
            plans = run_planners(problem, budget, RNG())
            opt = next(p for p in plans if p.method == "optimizer").exposure
            for p in plans:
                assert p.cost <= budget
                assert opt <= p.exposure + 1e-9, p.method


def test_migrate_only_optimal_beats_all_migrate_only_heuristics():
    for seed in range(4):
        assets = generate_inventory(50, seed=seed)
        problem = make_problem(assets)
        budget = int(0.3 * full_migration_cost(assets))
        best = migrate_only_optimal(problem, budget, RNG()).exposure
        for name in ("rank_risk", "rank_lifetime", "rank_weight", "rank_density",
                     "europol_style", "cost_of_delay", "random_migrate", "rank_mosca", "europol_scored", "aivd_handbook", "shaw_cod", "qars"):
            plan = PLANNER_REGISTRY[name](problem, budget, RNG())
            assert set(plan.choices.values()) <= {"defer", "migrate", "migrate_sig"}
            assert best <= plan.exposure + 1e-9, name


def test_blocked_assets_never_get_vendor_actions_in_blocked_mode():
    assets = generate_inventory(60, seed=4, vendor_blocked_share=0.5)
    problem = make_problem(assets)
    budget = int(0.5 * full_migration_cost(assets))
    blocked = {a.asset_id for a in assets if a.vendor_blocked}
    for p in run_planners(problem, budget, RNG()):
        for asset_id in blocked:
            assert p.choices[asset_id] not in ("migrate", "migrate_sig", "hybridize")


def test_europol_levels_span_one_to_five():
    problem = make_problem(generate_inventory(60, seed=1))
    levels = set(europol_levels(problem).values())
    assert levels == {1, 2, 3, 4, 5}


def test_delayed_mode_lets_baselines_migrate_blocked_assets():
    assets = generate_inventory(60, seed=4, vendor_blocked_share=0.5)
    problem = make_problem(assets, vendor=VendorPolicy("delayed"))
    blocked = {a.asset_id for a in assets if a.vendor_blocked}
    plan = PLANNER_REGISTRY["rank_risk"](problem, 10**9, RNG())
    assert any(plan.choices[b] in ("migrate", "migrate_sig") for b in blocked)


def test_plugin_planner_registers_and_runs():
    name = "test_plugin_defer"

    @register_planner(name)
    def plugin(problem, budget, rng):
        return make_plan(name, defer_choices(problem.options))

    try:
        problem = make_problem(generate_inventory(10, seed=0))
        plan = run_planners(problem, 100, RNG(), [name])[0]
        assert plan.cost == 0
    finally:
        del PLANNER_REGISTRY[name]


def test_plugin_action_changes_optimum():
    from dataclasses import replace
    assets = generate_inventory(20, seed=0)
    base_actions = tuple(pqcplan.ACTION_REGISTRY.values())
    cheap = replace(pqcplan.ACTION_REGISTRY["compensate"], name="cheap_comp", cost_factor=0.01)
    budget = int(0.1 * full_migration_cost(assets))
    before = optimizer(make_problem(assets, base_actions), budget, RNG()).exposure
    after = optimizer(make_problem(assets, base_actions + (cheap,)), budget, RNG()).exposure
    assert after < before


def test_qars_matches_paper_table2_formula():
    """Table 2 of the QARS 2025 paper: asset A (X=15, Y=5, Z=12, S=0.9, E=0.3) -> 0.733,
    asset B (X=1, Y=2, Z=12, S=0.1, E=0.8) -> 0.383, equal weights, linear T."""
    def score(x, y, z, s, e):
        return (min(1.0, (x + y) / z) + s + e) / 3.0
    assert round(score(15, 5, 12, 0.9, 0.3), 3) == 0.733
    assert round(score(1, 2, 12, 0.1, 0.8), 3) == 0.383
    # Z = 8 sensitivity example from the paper: T_B = 0.375
    assert round(min(1.0, 3 / 8), 3) == 0.375


def test_europol_scores_reproduce_the_papers_use_cases():
    """Europol/QSFF 2026, 'Prioritising PQC migration activities in financial
    services', example use cases. Points of Sale: risk factors (3, 3, 1) -> 2 (Medium),
    migration time (3, 3, 3) -> 3 (High). Public websites: risk (3, 2, 2) -> 2 (Medium),
    migration time (1, 1, 1) -> 1 (Low)."""
    from pqcplan.planners import europol_score
    assert europol_score(3, 3, 1) == 2
    assert europol_score(3, 3, 3) == 3
    assert europol_score(3, 2, 2) == 2
    assert europol_score(1, 1, 1) == 1
    assert europol_score(1, 1, 2) == 1 and europol_score(1, 2, 2) == 2
