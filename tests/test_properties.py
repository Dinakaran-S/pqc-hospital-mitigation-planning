"""Property and invariant tests across planners, model, generator and simulator."""

import itertools

import numpy as np
import pytest

from pqcplan import generate_inventory, make_problem
from pqcplan.harm_sim import evaluate_plans
from pqcplan.inventory import inventory_hash
from pqcplan.model import (SCENARIO_SETS, VendorPolicy, full_migration_cost)
from pqcplan.planners import run_planners, solve_exact
from pqcplan.registry import PLANNER_REGISTRY
from pqcplan.shared import (SHARED_PLANNERS, build_shared_problem, make_groups,
                            solve_shared_exact)


def problem_for(seed, mode="blocked", n=24, blocked=0.3, scenarios="central-v1"):
    assets = generate_inventory(n, seed=seed, vendor_blocked_share=blocked)
    return assets, make_problem(assets, vendor=VendorPolicy(mode),
                                scenarios=SCENARIO_SETS[scenarios])


@pytest.mark.parametrize("seed", [0, 1, 2])
@pytest.mark.parametrize("mode", ["blocked", "delayed"])
def test_every_planner_respects_budget_and_bookkeeping(seed, mode):
    assets, problem = problem_for(seed, mode)
    budget = int(0.25 * full_migration_cost(assets))
    plans = run_planners(problem, budget, np.random.default_rng(seed))
    assert {p.method for p in plans} == set(PLANNER_REGISTRY)
    opt = next(p for p in plans if p.method == "optimizer")
    for p in plans:
        assert p.cost <= budget, p.method
        assert set(p.choices) == {a.asset_id for a in assets}
        # recompute exposure from the chosen options
        total = 0.0
        for aid, name in p.choices.items():
            total += next(o.exposure for o in problem.options[aid] if o.action == name)
        assert total == pytest.approx(p.exposure), p.method
        assert p.exposure >= opt.exposure - 1e-9, p.method   # exact optimum is a lower bound


def test_planners_are_repeatable_for_a_seed():
    assets, problem = problem_for(3)
    budget = int(0.25 * full_migration_cost(assets))
    a = run_planners(problem, budget, np.random.default_rng(5))
    b = run_planners(problem, budget, np.random.default_rng(5))
    assert [(p.method, p.choices, p.cost) for p in a] == [(p.method, p.choices, p.cost) for p in b]


@pytest.mark.parametrize("seed", range(4))
def test_exact_optimum_never_worsens_with_budget(seed):
    assets, problem = problem_for(seed)
    last = {"optimizer": np.inf, "migrate_only_optimal": np.inf}
    total = full_migration_cost(assets)
    for frac in (0.05, 0.1, 0.2, 0.4, 0.8, 1.0):
        plans = {p.method: p for p in run_planners(
            problem, int(frac * total), np.random.default_rng(0),
            names=["optimizer", "migrate_only_optimal"])}
        for k in last:
            assert plans[k].exposure <= last[k] + 1e-9
            last[k] = plans[k].exposure
    assert plans["optimizer"].exposure <= plans["migrate_only_optimal"].exposure + 1e-9


@pytest.mark.parametrize("seed", range(5))
def test_exact_solver_matches_brute_force(seed):
    assets, problem = problem_for(seed, n=6)
    ids = [a.asset_id for a in assets]
    budget = 60
    best = np.inf
    for combo in itertools.product(*[problem.options[i] for i in ids]):
        if sum(o.cost for o in combo) <= budget:
            best = min(best, sum(o.exposure for o in combo))
    got = sum(o.exposure for o in solve_exact(problem.options, budget).values())
    assert got == pytest.approx(best)


@pytest.mark.parametrize("name", list(SCENARIO_SETS))
def test_model_invariants_for_every_scenario_set(name):
    assert sum(s.probability for s in SCENARIO_SETS[name]) == pytest.approx(1.0)
    assets, problem = problem_for(1, scenarios=name)
    for aid, opts in problem.options.items():
        assert opts[0].action == "defer" and opts[0].cost == 0
        for o in opts:
            assert o.cost >= 0 and o.exposure >= -1e-12
            assert o.exposure <= opts[0].exposure + 1e-9   # nothing is worse than doing nothing


def test_blocked_assets_lose_vendor_dependent_actions_only_in_blocked_mode():
    assets = generate_inventory(40, seed=2, vendor_blocked_share=0.5)
    blocked = make_problem(assets, vendor=VendorPolicy("blocked"))
    delayed = make_problem(assets, vendor=VendorPolicy("delayed"))
    for a in assets:
        nb = {o.action for o in blocked.options[a.asset_id]}
        nd = {o.action for o in delayed.options[a.asset_id]}
        if a.vendor_blocked:
            assert not ({"migrate", "hybridize", "migrate_sig"} & nb)
            assert nb < nd
        else:
            assert nb == nd


def test_generator_is_deterministic_and_blocked_sets_nest():
    assert inventory_hash(generate_inventory(60, seed=7)) == inventory_hash(generate_inventory(60, seed=7))
    small = {a.asset_id for a in generate_inventory(60, seed=7, vendor_blocked_share=0.2) if a.vendor_blocked}
    large = {a.asset_id for a in generate_inventory(60, seed=7, vendor_blocked_share=0.5) if a.vendor_blocked}
    assert small < large


@pytest.mark.parametrize("seed", range(4))
def test_shared_planners_budget_and_ordering(seed):
    assets = generate_inventory(40, seed=seed)
    problem = make_problem(assets)
    sp = build_shared_problem(problem, make_groups(assets, 8))
    budget = int(0.3 * full_migration_cost(assets))
    plans = {n: f(sp, budget) for n, f in SHARED_PLANNERS.items()}
    for n, p in plans.items():
        assert p.cost <= budget, n
        assert p.exposure >= plans["shared_optimizer"].exposure - 1e-9, n
    # allowing shared actions can only help the exact planner
    base = solve_shared_exact(type(sp)(sp.options, ()), budget)
    assert plans["shared_optimizer"].exposure <= base.exposure + 1e-9


def test_simulator_alone_equals_simulator_in_company():
    assets = generate_inventory(20, seed=1, vendor_blocked_share=0.0)
    mig = {a.asset_id: ("migrate" if a.role == "kex" else "migrate_sig") for a in assets}
    comp = {a.asset_id: ("compensate" if a.role == "kex" else "compensate_sig") for a in assets}
    alone = evaluate_plans(assets, {"m": mig}, runs=200, seed=3)["m"]
    both = evaluate_plans(assets, {"m": mig, "c": comp}, runs=200, seed=3)["m"]
    assert alone["mean"] == pytest.approx(both["mean"])
    assert alone["cvar95"] == pytest.approx(both["cvar95"])


def test_simulator_exposure_falls_as_more_assets_are_protected():
    assets = generate_inventory(30, seed=2, vendor_blocked_share=0.0)
    ids = [a.asset_id for a in assets]
    plans = {}
    for k in (0, 10, 20, 30):
        plans[k] = {i: ("migrate" if a.role == "kex" else "migrate_sig") if n < k else "defer"
                    for n, (i, a) in enumerate(zip(ids, assets))}
    res = evaluate_plans(assets, plans, runs=300, seed=0)
    means = [res[k]["mean"] for k in (0, 10, 20, 30)]
    assert means == sorted(means, reverse=True)
    assert means[0] > means[-1]


def test_ranking_of_methods_survives_a_breach_dominated_world():
    """The shared-aware plan should still beat migrate-only when at-rest breach
    harvesting is three times likelier than assumed."""
    from pqcplan.regime import _build
    assets, problem, sp = _build(0, 10, 0.3)
    budget = int(0.25 * full_migration_cost(assets))
    plans = {n: SHARED_PLANNERS[n](sp, budget).choices
             for n in ("migrate_only", "shared_optimizer")}
    heavy = evaluate_plans(assets, plans, runs=300, seed=0, harvest_prob={"at_rest": 0.30, "backup": 0.15})
    assert heavy["shared_optimizer"]["rel"] < heavy["migrate_only"]["rel"]
