"""Model v2 extensions (not part of benchmark v1).

1. Combined actions: one asset can get a protective action together with
   retention reduction. They are NOT registered by default, so benchmark v1
   scores stay comparable. Use `extended_actions()` explicitly.
2. Phased budgets: money arrives in tranches (for example now and in two
   years). An action funded in a later tranche starts that many years later.
   `solve_phased` is exact (multi-dimensional multiple-choice knapsack).
"""

from dataclasses import replace

import numpy as np

from .model import (
    Option, SCENARIOS, VendorPolicy, Problem, action_cost, expected_exposure,
    extra_delay, full_migration_cost, is_available,
)
from .planners import Plan
from .registry import default_actions

COMBINED = (
    # name, cost_factor, effectiveness, delay, roles, needs_vendor, lifetime_factor, retroactive
    ("compensate_retain", 0.22, 0.5, 1.0, ("kex",), False, 0.5, False),
    ("hybridize_retain", 0.47, 0.9, 2.0, ("kex",), True, 0.5, False),
)


def extended_actions():
    """Default actions plus the combined actions (all costs assumed: the sum of
    the parts minus a small allowance is NOT applied; they are simply additive)."""
    from .model import Action
    extra = tuple(Action(n, c, e, d, r, v, lf, retro) for n, c, e, d, r, v, lf, retro in COMBINED)
    return tuple(default_actions()) + extra


def make_phased_options(assets, starts, actions=None, scenarios=SCENARIOS,
                        vendor=VendorPolicy(), horizon=30):
    """options[asset_id] = [Option(action='defer'), Option('migrate@3.0', ...), ...]

    `starts` are the years at which each tranche becomes available.
    The Option.cost is in the tranche's own budget; the phase index is encoded
    in the second return value {(asset_id, action_name): phase_index}.
    """
    actions = tuple(actions) if actions is not None else tuple(default_actions())
    options, phase_of = {}, {}
    for asset in assets:
        opts = []
        for action in actions:
            if not is_available(asset, action, vendor):
                continue
            if action.cost_factor == 0:
                opts.append(Option(asset.asset_id, action.name, 0,
                                   expected_exposure(asset, action, scenarios, horizon)))
                phase_of[(asset.asset_id, action.name)] = 0
                continue
            for k, start in enumerate(starts):
                name = f"{action.name}@{start:g}"
                opts.append(Option(
                    asset.asset_id, name, action_cost(asset, action),
                    expected_exposure(asset, action, scenarios, horizon,
                                      extra_delay(asset, action, vendor) + start)))
                phase_of[(asset.asset_id, name)] = k
        options[asset.asset_id] = opts
    return options, phase_of


def solve_phased(options, phase_of, budgets):
    """Exact optimum with one budget per tranche. Returns {asset_id: Option}."""
    budgets = [int(b) for b in budgets]
    K = len(budgets)
    shape = tuple(b + 1 for b in budgets)
    dp = np.zeros(shape)
    ids = list(options)
    back = []
    for a in ids:
        new = np.full(shape, np.inf)
        pick = np.zeros(shape, dtype=np.int16)
        for j, o in enumerate(options[a]):
            k = phase_of[(a, o.action)]
            if o.cost > budgets[k] and o.cost > 0:
                continue
            cand = np.full(shape, np.inf)
            dst = [slice(None)] * K
            src = [slice(None)] * K
            if o.cost:
                dst[k] = slice(o.cost, None)
                src[k] = slice(0, budgets[k] + 1 - o.cost)
            cand[tuple(dst)] = dp[tuple(src)] + o.exposure
            better = cand < new
            new[better] = cand[better]
            pick[better] = j
        dp = new
        back.append(pick)
    picks = {}
    pos = list(budgets)
    for a, pick in zip(reversed(ids), reversed(back)):
        o = options[a][int(pick[tuple(pos)])]
        picks[a] = o
        k = phase_of[(a, o.action)]
        if o.cost:
            pos[k] -= o.cost
    return {a: picks[a] for a in ids}


def phased_plan(assets, starts, budgets, actions=None, scenarios=SCENARIOS,
                vendor=VendorPolicy(), method="phased_optimizer"):
    options, phase_of = make_phased_options(assets, starts, actions, scenarios, vendor)
    picks = solve_phased(options, phase_of, budgets)
    return Plan(method, {a: o.action for a, o in picks.items()},
                sum(o.cost for o in picks.values()),
                sum(o.exposure for o in picks.values())), picks, phase_of


def myopic_phased_plan(assets, starts, budgets, actions=None, scenarios=SCENARIOS,
                       vendor=VendorPolicy()):
    """Greedy-in-time baseline: solve tranche 1 exactly ignoring later money,
    then tranche 2 exactly on what is left. Compare with the joint optimum."""
    options, phase_of = make_phased_options(assets, starts, actions, scenarios, vendor)
    chosen, total = {}, 0.0
    for k in range(len(starts)):
        sub = {}
        for a, opts in options.items():
            if a in chosen:
                continue
            sub[a] = [o for o in opts if o.cost == 0 or phase_of[(a, o.action)] == k]
        picks = solve_phased(sub, {key: 0 for key in phase_of}, [budgets[k]])
        for a, o in picks.items():
            if o.cost:
                chosen[a] = o
    final = {a: chosen.get(a, options[a][0]) for a in options}
    return Plan("myopic_phased", {a: o.action for a, o in final.items()},
                sum(o.cost for o in final.values()),
                sum(o.exposure for o in final.values()))
