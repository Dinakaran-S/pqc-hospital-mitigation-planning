"""Does the action-aware lead survive uncertainty in the action parameters?

Plans are chosen with the assumed (point) action table, then judged in many
worlds where the table is drawn from priors:
  - effectiveness of every non-migration action times U(low, high), capped at 1
    (migration is left at its stated value);
  - every action's delay times a lognormal factor (sigma 0.3).
Costs stay fixed. In each world we also compute the best possible plan for
that world (oracle) and the best possible migrate-only plan, so the question
"does the optimizer's plan still beat what migrate-only could do?" has a direct
answer. Exposure is the model's expected exposure, not the independent
simulator. The priors are our assumption, not elicited values.
"""
import dataclasses
import math

import numpy as np

from .model import (VendorPolicy, expected_exposure, extra_delay, full_migration_cost,
                    make_problem)
from .planners import MIGRATE_ACTIONS, migrate_only_optimal, optimizer, restrict, solve_exact
from .inventory import generate_inventory


def draw_actions(actions, rng, low=0.3, high=1.2, delay_sigma=0.3):
    out = []
    for a in actions:
        if a.cost_factor == 0:
            out.append(a)
            continue
        eff = a.effectiveness
        if a.name not in MIGRATE_ACTIONS:
            eff = min(1.0, eff * rng.uniform(low, high))
        delay = a.delay_years * math.exp(rng.normal(0.0, delay_sigma))
        out.append(dataclasses.replace(a, effectiveness=eff, delay_years=delay))
    return tuple(out)


def _plan_exposure(world_problem, choices):
    total = 0.0
    for asset in world_problem.assets:
        act = choices.get(asset.asset_id, "defer")
        opt = next(o for o in world_problem.options[asset.asset_id] if o.action == act)
        total += opt.exposure
    return total


def prior_experiment(seeds=range(8), worlds=60, budget_fraction=0.25, vendor_modes=("blocked", "delayed"),
                     n_assets=60, blocked_share=0.30, low=0.3, high=1.2, delay_sigma=0.3):
    rows = []
    for mode in vendor_modes:
        for seed in seeds:
            assets = generate_inventory(n_assets, seed=seed, vendor_blocked_share=blocked_share)
            vendor = VendorPolicy(mode)
            base = make_problem(assets, vendor=vendor)
            budget = int(round(budget_fraction * full_migration_cost(assets)))
            rng = np.random.default_rng(1000 + seed)
            plans = {"optimizer": optimizer(base, budget, rng).choices,
                     "migrate_only_optimal": migrate_only_optimal(base, budget, rng).choices}
            for w in range(worlds):
                acts = draw_actions(base.actions, rng, low, high, delay_sigma)
                world = make_problem(assets, actions=acts, vendor=vendor)
                defer = sum(o[0].exposure for o in world.options.values())
                oracle = sum(o.exposure for o in solve_exact(world.options, budget).values())
                oracle_mig = sum(o.exposure for o in solve_exact(
                    restrict(world.options, MIGRATE_ACTIONS), budget).values())
                e_opt = _plan_exposure(world, plans["optimizer"])
                e_mig = _plan_exposure(world, plans["migrate_only_optimal"])
                rows.append(dict(vendor=mode, seed=seed, world=w,
                                 optimizer_plan=e_opt / defer, migrate_only_plan=e_mig / defer,
                                 world_optimum=oracle / defer,
                                 world_best_migrate_only=oracle_mig / defer))
    return rows


def summarise(rows):
    out = []
    for mode in sorted({r["vendor"] for r in rows}):
        sub = [r for r in rows if r["vendor"] == mode]
        n = len(sub)
        out.append(dict(
            vendor=mode, worlds=n,
            optimizer_plan=sum(r["optimizer_plan"] for r in sub) / n,
            migrate_only_plan=sum(r["migrate_only_plan"] for r in sub) / n,
            world_optimum=sum(r["world_optimum"] for r in sub) / n,
            world_best_migrate_only=sum(r["world_best_migrate_only"] for r in sub) / n,
            share_optimizer_plan_beats_best_migrate_only=sum(
                r["optimizer_plan"] < r["world_best_migrate_only"] for r in sub) / n,
            share_optimizer_plan_beats_assumed_migrate_only_plan=sum(
                r["optimizer_plan"] < r["migrate_only_plan"] for r in sub) / n,
        ))
    return out


def robust_plan(assets, vendor, budget, rng, worlds=40, low=0.3, high=1.2, delay_sigma=0.3):
    """Sample-average plan: minimise exposure averaged over drawn action tables.

    Uses the assumed table's option list and costs; exposures are averaged over
    `worlds` independent draws. Returns {asset_id: action name}.
    """
    from .model import Option
    base = make_problem(assets, vendor=vendor)
    sums = {a: np.zeros(len(opts)) for a, opts in base.options.items()}
    for _ in range(worlds):
        acts = draw_actions(base.actions, rng, low, high, delay_sigma)
        world = make_problem(assets, actions=acts, vendor=vendor)
        for a, opts in world.options.items():
            sums[a] += np.array([o.exposure for o in opts])
    options = {a: [Option(o.asset_id, o.action, o.cost, float(sums[a][i] / worlds))
                   for i, o in enumerate(opts)] for a, opts in base.options.items()}
    return {a: o.action for a, o in solve_exact(options, budget).items()}


def robust_experiment(seeds=range(8), worlds=60, budget_fraction=0.25, vendor="blocked",
                      n_assets=60, blocked_share=0.30, plan_prior=(0.3, 1.2),
                      eval_priors=None):
    """Compare plans chosen under the assumed table with a plan chosen under a
    prior, scored on fresh worlds from several priors."""
    eval_priors = eval_priors or {"wide (0.3-1.2x)": (0.3, 1.2), "pessimistic (0.1-0.8x)": (0.1, 0.8),
                                  "optimistic (0.8-1.2x)": (0.8, 1.2)}
    vp = VendorPolicy(vendor)
    rows = []
    for seed in seeds:
        assets = generate_inventory(n_assets, seed=seed, vendor_blocked_share=blocked_share)
        base = make_problem(assets, vendor=vp)
        budget = int(round(budget_fraction * full_migration_cost(assets)))
        rng = np.random.default_rng(5000 + seed)
        plans = {"optimizer_assumed": optimizer(base, budget, rng).choices,
                 "migrate_only": migrate_only_optimal(base, budget, rng).choices,
                 "optimizer_robust": robust_plan(assets, vp, budget, rng, 40, *plan_prior)}
        for pname, (lo, hi) in eval_priors.items():
            erng = np.random.default_rng(9000 + seed)       # fresh worlds, shared by all plans
            for w in range(worlds):
                world = make_problem(assets, actions=draw_actions(base.actions, erng, lo, hi), vendor=vp)
                defer = sum(o[0].exposure for o in world.options.values())
                for m, ch in plans.items():
                    rows.append(dict(eval_prior=pname, seed=seed, world=w, plan=m,
                                     rel_exposure=_plan_exposure(world, ch) / defer))
    return rows
