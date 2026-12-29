import numpy as np

from hospmit import generate_inventory, make_problem
from hospmit.extended import (
    extended_actions, make_phased_options, myopic_phased_plan, phased_plan,
    solve_phased,
)
from hospmit.model import full_migration_cost
from hospmit.planners import optimizer
import hospmit


def test_combined_actions_not_registered_by_default():
    assert "hybridize_retain" not in hospmit.ACTION_REGISTRY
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


def test_param_overrides_apply_and_validate():
    import pytest
    from hospmit.params import ParamError, apply_overrides
    actions, scen, vendor = apply_overrides({
        "actions": {"hybridize": {"cost_factor": 0.2, "provenance": "test"}},
        "vendor": {"mode": "delayed", "delay_years": 2}})
    h = next(a for a in actions if a.name == "hybridize")
    assert (h.cost_factor, h.provenance, vendor.mode) == (0.2, "test", "delayed")
    assert hospmit.ACTION_REGISTRY["hybridize"].cost_factor == 0.4   # registry untouched
    for bad in ({"actions": {"nope": {}}},
                {"actions": {"hybridize": {"effectiveness": 1.5}}},
                {"actions": {"hybridize": {"color": 1}}},
                {"scenarios": [{"name": "a", "arrival_year": 5, "probability": 0.5}]}):
        with pytest.raises(ParamError):
            apply_overrides(bad)


def test_params_cli_runs(capsys):
    from pathlib import Path
    from hospmit.params import main
    path = Path(__file__).resolve().parent.parent / "examples" / "parameter_overrides.json"
    assert main([str(path)]) == 0
    assert "CUSTOM PARAMETERS" in capsys.readouterr().out
