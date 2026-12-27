import numpy as np
import pytest

from pqcplan.inventory import generate_inventory
from pqcplan.model import make_problem
from pqcplan.planners import run_planners, solve_exact


def test_empty_inventory_runs_every_planner():
    pr = make_problem([])
    plans = run_planners(pr, 10, np.random.default_rng(0))
    assert plans and all(p.cost == 0 and p.exposure == 0 for p in plans)


def test_negative_budget_is_rejected():
    pr = make_problem(generate_inventory(5, seed=0))
    with pytest.raises(ValueError):
        solve_exact(pr.options, -1)


def test_zero_budget_buys_nothing():
    pr = make_problem(generate_inventory(10, seed=0))
    for p in run_planners(pr, 0, np.random.default_rng(0)):
        assert p.cost == 0
