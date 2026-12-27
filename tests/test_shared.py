from types import SimpleNamespace

import numpy as np
import pytest

from pqcplan.inventory import generate_inventory
from pqcplan.model import Option, make_problem
from pqcplan.planners import solve_exact
from pqcplan.registry import PLANNER_REGISTRY
from pqcplan.shared import (SharedAction, SharedProblem, build_shared_problem,
                            make_groups, solve_migrate_only_shared,
                            solve_ranked_gateway, solve_ranking_shared,
                            solve_shared_exact, solve_shared_greedy)


def example1(n):
    """Master record 4.7 example 1: one gateway covers n vendor-blocked assets
    (benefit 1 each, gateway costs n); n migratable assets cost 1, benefit 2/n."""
    options = {}
    for i in range(n):
        options[f"B{i}"] = [Option(f"B{i}", "defer", 0, 1.0)]
        options[f"M{i}"] = [Option(f"M{i}", "defer", 0, 2.0 / n),
                            Option(f"M{i}", "migrate", 1, 0.0)]
    via = tuple((f"B{i}", 0.0) for i in range(n))
    return SharedProblem(options, (SharedAction("G:gateway", "gateway", n, via),))


def benefit(sp, plan):
    return sum(o[0].exposure for o in sp.options.values()) - plan.exposure


@pytest.mark.parametrize("n", [5, 10, 20])
def test_example1_ranking_fails_shared_aware_wins(n):
    sp = example1(n)
    assert benefit(sp, solve_ranking_shared(sp, n)) == pytest.approx(2.0)
    assert benefit(sp, solve_migrate_only_shared(sp, n)) == pytest.approx(2.0)
    assert benefit(sp, solve_shared_exact(sp, n)) == pytest.approx(n)
    assert benefit(sp, solve_shared_greedy(sp, n)) == pytest.approx(n)
    # regret of ranking is n - 2
    assert n - benefit(sp, solve_ranking_shared(sp, n)) == pytest.approx(n - 2)


def test_example2_indivisibility():
    opts = {
        "cheap": [Option("cheap", "defer", 0, 2.0), Option("cheap", "do", 1, 0.0)],
        "big": [Option("big", "defer", 0, 100.0), Option("big", "do", 100, 0.0)],
    }
    greedy = PLANNER_REGISTRY["greedy_action"](SimpleNamespace(options=opts), 100, None)
    assert 102.0 - greedy.exposure == pytest.approx(2.0)      # buys cheap, stuck
    exact = solve_exact(opts, 100)
    assert 102.0 - sum(o.exposure for o in exact.values()) == pytest.approx(100.0)


def test_no_shared_actions_reduces_to_base_optimizer():
    problem = make_problem(generate_inventory(30, seed=1))
    sp = SharedProblem(problem.options, ())
    base = solve_exact(problem.options, 150)
    plan = solve_shared_exact(sp, 150)
    assert plan.exposure == pytest.approx(sum(o.exposure for o in base.values()))


def test_exact_matches_brute_force_on_small_instance():
    rng = np.random.default_rng(0)
    options, groups = {}, {}
    for g in range(2):
        ids = [f"G{g}A{i}" for i in range(3)]
        for a in ids:
            d = float(rng.uniform(1, 5))
            options[a] = [Option(a, "defer", 0, d),
                          Option(a, "mig", int(rng.integers(2, 6)), 0.0)]
        groups[g] = ids
    shared = tuple(SharedAction(f"Z{g}:gateway", "gateway", 5,
                                tuple((a, options[a][0].exposure * 0.1) for a in ids))
                   for g, ids in groups.items())
    sp = SharedProblem(options, shared)
    budget = 12
    best = np.inf
    import itertools
    for buy in itertools.product([0, 1], repeat=2):
        fixed = sum(5 for b in buy if b)
        if fixed > budget:
            continue
        opts = {a: list(o) for a, o in options.items()}
        for b, (g, ids) in zip(buy, groups.items()):
            if b:
                for a in ids:
                    opts[a].append(Option(a, "via", 0, options[a][0].exposure * 0.1))
        picks = solve_exact(opts, budget - fixed)
        best = min(best, sum(o.exposure for o in picks.values()))
    assert solve_shared_exact(sp, budget).exposure == pytest.approx(best)


def test_more_budget_never_hurts_and_plan_cost_within_budget():
    problem = make_problem(generate_inventory(40, seed=2))
    sp = build_shared_problem(problem, make_groups(problem.assets, 8))
    last = np.inf
    for b in (50, 100, 200, 400):
        plan = solve_shared_exact(sp, b)
        assert plan.cost <= b
        assert plan.exposure <= last + 1e-9
        last = plan.exposure
        assert solve_shared_greedy(sp, b).cost <= b
        assert solve_ranked_gateway(sp, b).cost <= b
        assert plan.exposure <= solve_shared_greedy(sp, b).exposure + 1e-9


def test_overlapping_groups_rejected_by_exact_but_not_greedy():
    sp = example1(4)
    extra = SharedAction("H:gateway", "gateway", 4, (("B0", 0.0), ("B1", 0.0)))
    sp2 = SharedProblem(sp.options, sp.shared + (extra,))
    with pytest.raises(ValueError):
        solve_shared_exact(sp2, 4)
    assert solve_shared_greedy(sp2, 4).cost <= 4
