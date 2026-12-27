import numpy as np

from pqcplan import generate_inventory, make_problem
from pqcplan.extended import (
    extended_actions, make_phased_options, myopic_phased_plan, phased_plan,
    solve_phased,
)
from pqcplan.model import full_migration_cost
from pqcplan.planners import optimizer
import pqcplan


def test_combined_actions_not_registered_by_default():
    assert "hybridize_retain" not in pqcplan.ACTION_REGISTRY
    assert "hybridize_retain" in {a.name for a in extended_actions()}


def test_extended_actions_never_worse():
    assets = generate_inventory(40, seed=1)
    budget = int(0.2 * full_migration_cost(assets))
    base = optimizer(make_problem(assets), budget, None).exposure
    ext = optimizer(make_problem(assets, extended_actions()), budget, None).exposure
    assert ext <= base + 1e-9


def test_single_phase_matches_main_optimizer():
    assets = generate_inventory(30, seed=2)
    budget = int(0.3 * full_migration_cost(assets))
    plan, _, _ = phased_plan(assets, (0,), (budget,))
    ref = optimizer(make_problem(assets), budget, None).exposure
    assert abs(plan.exposure - ref) < 1e-6


def test_later_money_is_never_better_than_money_now():
    assets = generate_inventory(30, seed=3)
    budget = int(0.3 * full_migration_cost(assets))
    now, _, _ = phased_plan(assets, (0,), (budget,))
    split, _, _ = phased_plan(assets, (0, 2), (budget // 2, budget - budget // 2))
    assert split.exposure >= now.exposure - 1e-9


def test_joint_phased_beats_myopic_and_respects_tranches():
    assets = generate_inventory(30, seed=4)
    b = int(0.15 * full_migration_cost(assets))
    joint, picks, phase_of = phased_plan(assets, (0, 2), (b, b))
    myopic = myopic_phased_plan(assets, (0, 2), (b, b))
    assert joint.exposure <= myopic.exposure + 1e-9
    for k in (0, 1):
        spent = sum(o.cost for a, o in picks.items() if o.cost and phase_of[(a, o.action)] == k)
        assert spent <= b
