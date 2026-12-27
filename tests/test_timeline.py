import numpy as np
import pytest

from pqcplan.inventory import generate_inventory
from pqcplan.model import VendorPolicy, full_migration_cost, make_problem
from pqcplan.planners import migrate_only_optimal, optimizer
from pqcplan.timeline import schedule_ranking, schedule_static, static_exposure


def _setup(seed=0, mode="blocked", frac=0.3):
    assets = generate_inventory(40, seed=seed)
    pr = make_problem(assets, vendor=VendorPolicy(mode))
    return pr, int(round(frac * full_migration_cost(assets)))


def test_one_year_schedule_reproduces_static_plan():
    pr, B = _setup()
    stat = optimizer(pr, B, np.random.default_rng(0))
    plan = schedule_static(pr, stat.choices, B, years=1)
    assert plan.exposure == pytest.approx(stat.exposure, abs=1e-6)


def test_phasing_never_improves_and_respects_cumulative_budget():
    pr, B = _setup(seed=1)
    stat = optimizer(pr, B, np.random.default_rng(0))
    prev = stat.exposure
    for years in (3, 6):
        plan = schedule_static(pr, stat.choices, B, years=years)
        assert plan.exposure >= prev - 1e-9
        prev = plan.exposure
        costs = {a.asset_id: 0 for a in pr.assets}
        spend = [0.0] * years
        for aid, (act, s) in plan.choices.items():
            if act != "defer":
                c = next(o.cost for o in pr.options[aid] if o.action == act)
                spend[s] += c
        run = 0.0
        for t in range(years):
            run += spend[t]
            assert run <= B * (t + 1) / years + 1e-9


def test_action_menu_still_beats_migrate_only_when_phased():
    pr, B = _setup(seed=2, frac=0.25)
    rng = np.random.default_rng(0)
    a = schedule_static(pr, optimizer(pr, B, rng).choices, B, years=6)
    b = schedule_ranking(pr, B, years=6)
    assert a.exposure < b.exposure


def test_joint_milp_matches_static_at_one_year_and_never_loses_to_scheduling():
    pytest.importorskip("scipy")
    from pqcplan.timeline import timeline_milp
    pr, B = _setup(seed=3)
    stat = optimizer(pr, B, np.random.default_rng(0))
    assert timeline_milp(pr, B, 1, time_limit=20).exposure == pytest.approx(stat.exposure, rel=1e-4)
    joint = timeline_milp(pr, B, 4, time_limit=20)
    sched = schedule_static(pr, stat.choices, B, years=4)
    assert joint.exposure <= sched.exposure + 1e-6


def test_start_cap_is_respected_and_costs_exposure():
    pr, B = _setup(seed=4)
    stat = optimizer(pr, B, np.random.default_rng(0))
    free = schedule_static(pr, stat.choices, B, years=6)
    capped = schedule_static(pr, stat.choices, B, years=6, max_starts=4)
    per_year = {}
    for act, s in capped.choices.values():
        if act != "defer":
            per_year[s] = per_year.get(s, 0) + 1
    assert max(per_year.values()) <= 4
    assert capped.exposure >= free.exposure - 1e-9
