import numpy as np

from hospmit.inventory import generate_inventory
from hospmit.model import VendorPolicy, default_actions, full_migration_cost, make_problem
from hospmit.priors import draw_actions, prior_experiment, robust_plan, summarise


def test_draw_keeps_migration_effectiveness_and_caps_others():
    rng = np.random.default_rng(0)
    base = {a.name: a for a in default_actions()}
    for _ in range(20):
        for a in draw_actions(default_actions(), rng):
            assert a.effectiveness <= 1.0
            if a.name in ("migrate", "migrate_sig", "defer"):
                assert a.effectiveness == base[a.name].effectiveness


def test_optimistic_prior_keeps_lead_and_pessimistic_prior_loses_it():
    opt = summarise(prior_experiment(seeds=range(3), worlds=15, vendor_modes=("blocked",), low=0.9, high=1.2))[0]
    pes = summarise(prior_experiment(seeds=range(3), worlds=15, vendor_modes=("blocked",), low=0.1, high=0.5))[0]
    assert opt["optimizer_plan"] < opt["migrate_only_plan"]
    assert pes["optimizer_plan"] > pes["migrate_only_plan"]


def test_robust_plan_respects_budget():
    assets = generate_inventory(30, seed=0)
    vp = VendorPolicy("blocked")
    B = int(0.25 * full_migration_cost(assets))
    ch = robust_plan(assets, vp, B, np.random.default_rng(0), worlds=5)
    pr = make_problem(assets, vendor=vp)
    spent = sum(next(o.cost for o in pr.options[a] if o.action == act) for a, act in ch.items())
    assert spent <= B
