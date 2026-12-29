"""Solvers against brute force on tiny random instances, and fairness adaptations."""
import itertools

import numpy as np
import pytest

from hospmit.benchmark import run_cell
from hospmit.fairness import RANKING_BASELINES, menu_adapted
from hospmit.inventory import generate_inventory
from hospmit.model import Option, VendorPolicy, full_migration_cost, make_problem
from hospmit.planners import optimizer, solve_exact


def _brute(options, budget):
    ids = list(options)
    best = float("inf")
    for combo in itertools.product(*[options[a] for a in ids]):
        if sum(o.cost for o in combo) <= budget:
            best = min(best, sum(o.exposure for o in combo))
    return best


@pytest.mark.parametrize("seed", range(12))
def test_solve_exact_matches_brute_force_on_random_instances(seed):
    rng = np.random.default_rng(seed)
    options = {}
    for a in range(int(rng.integers(2, 6))):
        k = int(rng.integers(2, 5))
        base = float(rng.uniform(5, 20))
        opts = [Option(f"a{a}", "defer", 0, base)]
        for j in range(k):
            cost = int(rng.integers(0, 6))                      # zero-cost options and ties allowed
            opts.append(Option(f"a{a}", f"x{j}", cost, float(rng.uniform(0, base))))
        options[f"a{a}"] = opts
    budget = int(rng.integers(0, 14))
    got = sum(o.exposure for o in solve_exact(options, budget).values())
    assert got == pytest.approx(_brute(options, budget), abs=1e-9)


def test_menu_adapted_baselines_respect_budget_and_cannot_beat_the_optimum():
    plans, budget, pr = run_cell({"budget_fraction": 0.25, "vendor_mode": "blocked"}, 1, ["optimizer"])
    opt = plans[0].exposure
    rng = np.random.default_rng(0)
    for name in RANKING_BASELINES:
        for mode in ("density", "best"):
            p = menu_adapted(name, mode)(pr, budget, rng)
            assert p.cost <= budget
            assert p.exposure >= opt - 1e-9
            assert p.method == f"{name}+menu_{mode}"


def test_menu_adaptation_leaves_the_planner_registry_untouched():
    import hospmit.planners as pl
    original = pl.fill_in_order
    pr = make_problem(generate_inventory(20, seed=0))
    menu_adapted("rank_risk", "density")(pr, 10, np.random.default_rng(0))
    assert pl.fill_in_order is original


def _tiny_problem(seed=0, n=4):
    assets = generate_inventory(n, seed=seed, vendor_blocked_share=0.25)
    return make_problem(assets, vendor=VendorPolicy("blocked")), int(0.5 * full_migration_cost(assets))


def test_timeline_milp_matches_brute_force_and_records_status():
    pytest.importorskip("scipy")
    from hospmit.timeline import _caps, _options, timeline_milp
    pr, B = _tiny_problem(seed=2, n=4)
    years, cap = 2, 2
    plan = timeline_milp(pr, B, years, time_limit=20, max_starts=cap)
    assert plan.status == "optimal" and plan.mip_gap <= 1e-6
    opts = _options(pr, years)
    caps, ids, best = _caps(B, years), list(opts), float("inf")
    for combo in itertools.product(*[opts[a] for a in ids]):
        spend, starts = [0.0] * years, [0] * years
        for o in combo:
            if o[2]:
                spend[o[1]] += o[2]
                starts[o[1]] += 1
        run, ok = 0.0, True
        for t in range(years):
            run += spend[t]
            ok = ok and run <= caps[t] + 1e-9 and starts[t] <= cap
        if ok:
            best = min(best, sum(o[3] for o in combo))
    assert plan.exposure == pytest.approx(best, abs=1e-6)


def test_better_schedulers_are_ordered_and_feasible():
    pytest.importorskip("scipy")
    from hospmit.timeline import schedule_static, timeline_greedy, timeline_milp
    pr, B = _tiny_problem(seed=3, n=8)
    stat = optimizer(pr, B, np.random.default_rng(0)).choices
    years, cap = 4, 3
    joint = timeline_milp(pr, B, years, 20, max_starts=cap)
    fixed = timeline_milp(pr, B, years, 20, max_starts=cap, fixed_actions=stat)
    greedy_sched = schedule_static(pr, stat, B, years, max_starts=cap)
    greedy_joint = timeline_greedy(pr, B, years, cap)
    assert joint.exposure <= fixed.exposure + 1e-6 <= greedy_sched.exposure + 2e-6
    assert joint.exposure <= greedy_joint.exposure + 1e-6
    for plan in (greedy_joint, greedy_sched):
        per_year = {}
        for act, s in plan.choices.values():
            if act != "defer":
                per_year[s] = per_year.get(s, 0) + 1
        assert max(per_year.values(), default=0) <= cap
