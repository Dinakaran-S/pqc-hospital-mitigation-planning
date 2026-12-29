"""Where does per-asset ranking fail? Shared-action experiments.

* fanout_experiment: ranking vs shared-action-aware planners as the number of
  assets covered by one gateway/segment (fan-out) and the budget vary. Reported
  on the planning model (analytic) AND on the independent harm simulator.
* lattice_experiment: 8-configuration ablation over three model features
  (action menu, shared actions, vendor awareness) with Shapley attribution.
* regime_map: regret of per-asset ranking over fan-out x vendor-blocked share.

All inventories are SYNTHETIC; all parameters are ASSUMPTIONS.
"""

import itertools
from dataclasses import replace

import numpy as np

from .harm_sim import evaluate_plans
from .inventory import generate_inventory
from .model import VendorPolicy, full_migration_cost, make_problem
from .planners import MIGRATE_ACTIONS, restrict
from .shared import (SHARED_PLANNERS, SharedProblem, build_shared_problem,
                     make_groups, solve_shared_exact)

SEEDS = tuple(range(20))
N_ASSETS = 60
FANOUTS = (1, 5, 10, 20)
BUDGETS = (0.10, 0.25, 0.50)


def _build(seed, fanout, blocked_share, vendor_mode="blocked", n=N_ASSETS):
    assets = generate_inventory(n, seed=seed, vendor_blocked_share=blocked_share)
    problem = make_problem(assets, vendor=VendorPolicy(vendor_mode))
    sp = build_shared_problem(problem, make_groups(assets, fanout))
    return assets, problem, sp


def _rel(plan, sp):
    d = sum(o[0].exposure for o in sp.options.values())
    return plan.exposure / d if d else float("nan")


def fanout_experiment(seeds=SEEDS, fanouts=FANOUTS, budgets=BUDGETS, blocked_share=0.30,
                      vendor_mode="blocked", sim_runs=400):
    rows = []
    for fanout, bf, seed in itertools.product(fanouts, budgets, seeds):
        assets, problem, sp = _build(seed, fanout, blocked_share, vendor_mode)
        budget = int(bf * full_migration_cost(assets))
        plans = {n: f(sp, budget) for n, f in SHARED_PLANNERS.items()}
        sim = evaluate_plans(assets, {n: p.choices for n, p in plans.items()},
                             runs=sim_runs, seed=seed,
                             delayed_vendor=(vendor_mode == "delayed"))
        best = min(_rel(p, sp) for p in plans.values())
        for n, p in plans.items():
            rows.append({
                "fanout": fanout, "budget_fraction": bf, "seed": seed, "method": n,
                "groups_bought": len(p.bought), "cost": p.cost,
                "planner_rel_exposure": round(_rel(p, sp), 4),
                "regret_vs_best": round(_rel(p, sp) - best, 4),
                "sim_rel_exposure": round(sim[n]["rel"], 4),
                "sim_cvar95": round(sim[n]["cvar95"], 2),
                "sim_stability": round(sim[n]["stability"], 3),
            })
    return rows


def summarise_fanout(rows):
    out = []
    keys = sorted({(r["fanout"], r["budget_fraction"], r["method"]) for r in rows})
    for f, b, m in keys:
        sel = [r for r in rows if (r["fanout"], r["budget_fraction"], r["method"]) == (f, b, m)]
        out.append({
            "fanout": f, "budget_fraction": b, "method": m,
            "planner_rel_exposure": round(float(np.mean([r["planner_rel_exposure"] for r in sel])), 4),
            "mean_regret": round(float(np.mean([r["regret_vs_best"] for r in sel])), 4),
            "sim_rel_exposure": round(float(np.mean([r["sim_rel_exposure"] for r in sel])), 4),
            "sim_cvar95": round(float(np.mean([r["sim_cvar95"] for r in sel])), 2),
            "sim_stability": round(float(np.mean([r["sim_stability"] for r in sel])), 3),
            "groups_bought": round(float(np.mean([r["groups_bought"] for r in sel])), 2),
        })
    return out


# ---------------------------------------------------------------- lattice

FEATURES = ("menu", "shared", "vendor_aware")


def _realise(plan, true_sp):
    """Exposure of `plan.choices` in the TRUE problem. A chosen action that does
    not exist for the asset there (e.g. migrating a blocked asset) does nothing
    but its cost was still spent."""
    exposure = 0.0
    for aid, opts in true_sp.options.items():
        name = plan.choices.get(aid, "defer")
        opt = next((o for o in opts if o.action == name), None)
        if opt is None and name.startswith("via:"):
            sa = next((s for s in true_sp.shared if f"via:{s.group_id}" == name), None)
            if sa is not None:
                opt = type("O", (), {"exposure": dict(sa.via).get(aid, opts[0].exposure)})
        exposure += (opt or opts[0]).exposure
    return exposure


def lattice_config(seed, config, budget_fraction=0.25, fanout=10, blocked_share=0.30):
    """Relative exposure (true model) of the exact plan made with the features
    in `config` (a set of FEATURES) switched on. Missing features mean:
    menu -> migrate-only; shared -> no gateways/segments; vendor_aware -> the
    planner believes no asset is vendor-blocked."""
    assets, true_problem, true_sp = _build(seed, fanout, blocked_share)
    budget = int(budget_fraction * full_migration_cost(assets))
    if "vendor_aware" in config:
        view_problem = true_problem
    else:
        unblocked = tuple(replace(a, vendor_blocked=False) for a in assets)
        view_problem = make_problem(unblocked)
    options = view_problem.options
    if "menu" not in config:
        options = restrict(options, MIGRATE_ACTIONS)
    if "shared" in config:
        shared_view = build_shared_problem(view_problem, make_groups(assets, fanout))
        view = SharedProblem(options, shared_view.shared)
    else:
        view = SharedProblem(options, ())
    plan = solve_shared_exact(view, budget)
    defer = sum(o[0].exposure for o in true_sp.options.values())
    return _realise(plan, true_sp) / defer


def _shapley(values):
    """values: {frozenset(features): relative exposure}. Value of a set = reduction."""
    gain = {k: 1.0 - v for k, v in values.items()}
    out = {}
    n = len(FEATURES)
    from math import factorial
    for f in FEATURES:
        others = [x for x in FEATURES if x != f]
        total = 0.0
        for r in range(n):
            for subset in itertools.combinations(others, r):
                s = frozenset(subset)
                w = factorial(len(s)) * factorial(n - len(s) - 1) / factorial(n)
                total += w * (gain[s | {f}] - gain[s])
        out[f] = total
    return out


def lattice_experiment(seeds=SEEDS, **kw):
    rows = []
    configs = [frozenset(c) for r in range(len(FEATURES) + 1)
               for c in itertools.combinations(FEATURES, r)]
    per_config = {c: [lattice_config(s, c, **kw) for s in seeds] for c in configs}
    for c, vals in per_config.items():
        rows.append({"row": "config", "menu": int("menu" in c), "shared": int("shared" in c),
                     "vendor_aware": int("vendor_aware" in c), "feature": "",
                     "mean_relative_exposure": round(float(np.mean(vals)), 4),
                     "gain_share_of_defer": ""})
    mean_vals = {c: float(np.mean(v)) for c, v in per_config.items()}
    for f, v in _shapley(mean_vals).items():
        rows.append({"row": "shapley_gain", "menu": "", "shared": "", "vendor_aware": "",
                     "feature": f, "mean_relative_exposure": "",
                     "gain_share_of_defer": round(v, 4)})
    return rows


def regime_map(seeds=SEEDS[:10], fanouts=FANOUTS, blocked=(0.0, 0.1, 0.3, 0.5),
               budget_fraction=0.25):
    """Regret of per-asset risk ranking relative to the exact shared-aware optimum."""
    rows = []
    for fan, bl in itertools.product(fanouts, blocked):
        regs = []
        for seed in seeds:
            assets, problem, sp = _build(seed, fan, bl)
            budget = int(budget_fraction * full_migration_cost(assets))
            opt = solve_shared_exact(sp, budget)
            rank = SHARED_PLANNERS["rank_risk"](sp, budget)
            regs.append(_rel(rank, sp) - _rel(opt, sp))
        rows.append({"fanout": fan, "blocked_share": bl, "budget_fraction": budget_fraction,
                     "mean_regret_of_ranking": round(float(np.mean(regs)), 4)})
    return rows


def gateway_sensitivity(seeds=SEEDS[:10], costs=(20, 40, 80, 160, 320),
                        effectiveness=(0.9, 0.6, 0.3), fanout=10, budget_fraction=0.25,
                        blocked_share=0.30):
    """How much of the shared-action advantage survives pricier / weaker gateways?
    The default gateway (cost 40, effectiveness 0.9) is an assumption, not a quote."""
    from .shared import GATEWAY
    rows = []
    for cost, eff in itertools.product(costs, effectiveness):
        opt, mig, noshare = [], [], []
        for seed in seeds:
            assets = generate_inventory(N_ASSETS, seed=seed, vendor_blocked_share=blocked_share)
            problem = make_problem(assets)
            sp = build_shared_problem(problem, make_groups(assets, fanout),
                                      gateway=replace(GATEWAY, effectiveness=eff),
                                      gateway_cost=cost, kinds=("gateway",))
            budget = int(budget_fraction * full_migration_cost(assets))
            opt.append(_rel(solve_shared_exact(sp, budget), sp))
            mig.append(_rel(SHARED_PLANNERS["migrate_only"](sp, budget), sp))
            noshare.append(_rel(solve_shared_exact(SharedProblem(sp.options, ()), budget), sp))
        rows.append({"gateway_fixed_cost": cost, "gateway_effectiveness": eff,
                     "shared_optimizer": round(float(np.mean(opt)), 4),
                     "action_aware_no_shared": round(float(np.mean(noshare)), 4),
                     "migrate_only": round(float(np.mean(mig)), 4),
                     "gain_from_shared_actions": round(float(np.mean(noshare) - np.mean(opt)), 4),
                     "lead": round(float(np.mean(mig) - np.mean(opt)), 4)})
    return rows


HARVEST_WORLDS = {
    "assumed": None,
    "breach-heavy": {"wan": 0.20, "at_rest": 0.30, "backup": 0.15},
    "wan-only": {"at_rest": 0.0, "backup": 0.0, "lan": 0.0},
}


def harvest_sensitivity(seeds=SEEDS[:10], fanout=10, budget_fraction=0.25, blocked_share=0.30,
                        sim_runs=300):
    """Independent-simulator score of the shared-action planners when the harvest
    channel probabilities change. 'breach-heavy' makes stolen at-rest data (which
    a gateway does not protect) far likelier, as public breach statistics suggest
    (see docs/evidence_check.md). Rows: mean relative exposure over seeds."""
    acc = {}
    for seed in seeds:
        assets, problem, sp = _build(seed, fanout, blocked_share)
        budget = int(budget_fraction * full_migration_cost(assets))
        plans = {n: f(sp, budget).choices for n, f in SHARED_PLANNERS.items()}
        for world, hp in HARVEST_WORLDS.items():
            res = evaluate_plans(assets, plans, runs=sim_runs, seed=seed, harvest_prob=hp)
            for n, r in res.items():
                acc.setdefault((world, n), []).append(r["rel"])
    return [{"harvest_world": w, "method": n, "n_seeds": len(v),
             "sim_rel_exposure": round(float(np.mean(v)), 4)} for (w, n), v in acc.items()]
