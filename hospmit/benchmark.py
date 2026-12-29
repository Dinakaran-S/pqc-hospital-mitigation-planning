"""Open benchmark "hospmit-bench-v2" and the sensitivity experiments.

Benchmark v2 is fully fixed: inventory generator version, 20 seeds, 60
assets (key-exchange and signature categories; complexity 2 to 7), scenario
set "central-v1", the action set registered at import, the model options
(harvest window "before_arrival", in-transit and at-rest separated), and the
config grid below: 6 cells = 3 budgets (10%, 25%, 50% of the cost of migrating
everything) x 2 vendor readings (blocked, delayed), 30% vendor-affected, each
run on all 20 seeds, so 120 (cell, seed) runs per planner. v1 used the earlier
model (all 30 cohorts counted, whole-asset effectiveness); its scores are not
comparable. A planner's score is its mean relative exposure
(exposure / exposure if nothing is done), averaged over the grid; lower is
better. Regret is the gap to the exact action-aware optimizer.

Score a new planner with one command (module:function must register itself
or be passed as a planner callable):

    python -m hospmit.score --planner mypkg.mymodule:my_planner
"""

from dataclasses import replace

import numpy as np

from .inventory import generate_inventory, inventory_hash
from .model import (
    SCENARIO_SETS, ModelOptions, VendorPolicy, full_migration_cost, make_problem,
    scale_effectiveness, shift_scenarios,
)
from .registry import default_actions
from .planners import run_planners

BENCH_ID = "hospmit-bench-v2"
N_ASSETS = 60
SEEDS = tuple(range(20))
SCENARIO_SET = "central-v1"
GRID = [
    {"budget_fraction": b, "vendor_mode": m, "blocked_share": 0.30}
    for m in ("blocked", "delayed") for b in (0.10, 0.25, 0.50)
]

DEFAULT = {
    "budget_fraction": 0.25,
    "blocked_share": 0.30,
    "arrival_shift": 0.0,
    "effectiveness_scale": 1.0,
    "vendor_mode": "blocked",
    "vendor_delay": 4.0,
    "retention_factor": 0.5,   # lifetime multiplier of retain / retain_purge
    "harvest_window": "before_arrival",   # or "all" (sensitivity)
    "channel_aware": True,                # False = one effectiveness per asset (sensitivity)
    "horizon": 30,
}
SWEEPS = {
    "budget_fraction": [0.05, 0.10, 0.15, 0.25, 0.40, 0.60, 0.80, 1.00],
    "blocked_share": [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6],
    "arrival_shift": [-5.0, -3.0, 0.0, 3.0, 6.0, 10.0],
    "effectiveness_scale": [0.25, 0.5, 0.75, 1.0],
    "vendor_delay": [0.0, 2.0, 4.0, 6.0, 8.0],   # only meaningful in "delayed" mode
    "retention_factor": [0.9, 0.5, 0.25, 0.1, 0.05],
}
VENDOR_MODES = ("blocked", "delayed")


def run_cell(params, seed, planner_names=None, extra_planners=None):
    """Run planners on one (params, seed) cell. Returns (plans, budget).

    extra_planners: {name: callable(problem, budget, rng) -> Plan}
    """
    p = dict(DEFAULT)
    p.update(params)
    assets = generate_inventory(N_ASSETS, seed, p["blocked_share"])
    base = tuple(
        replace(a, lifetime_factor=p["retention_factor"]) if a.name.startswith("retain") else a
        for a in default_actions()
    )
    actions = scale_effectiveness(base, p["effectiveness_scale"])
    scenarios = shift_scenarios(SCENARIO_SETS[p.get("scenario_set", SCENARIO_SET)], p["arrival_shift"])
    vendor = VendorPolicy(p["vendor_mode"], p["vendor_delay"])
    problem = make_problem(assets, actions, scenarios, vendor, horizon=p["horizon"],
                           model_options=ModelOptions(p["harvest_window"], p["channel_aware"]))
    budget = int(p["budget_fraction"] * full_migration_cost(assets))
    rng = np.random.default_rng(1000 + seed)
    plans = run_planners(problem, budget, rng, planner_names)
    for name, planner in (extra_planners or {}).items():
        plans.append(planner(problem, budget, np.random.default_rng(1000 + seed)))
        plans[-1].method = name
    return plans, budget, problem


def benchmark_inventory_hashes():
    return {s: inventory_hash(generate_inventory(N_ASSETS, s, 0.30)) for s in SEEDS}


def score_planners(planner_names=None, extra_planners=None):
    """Return rows: one per (grid cell, seed, method)."""
    rows = []
    for ci, cell in enumerate(GRID):
        for seed in SEEDS:
            plans, budget, problem = run_cell(cell, seed, planner_names, extra_planners)
            ref = sum(opts[0].exposure for opts in problem.options.values())
            for p in plans:
                rows.append({
                    "cell": ci, "budget_fraction": cell["budget_fraction"],
                    "vendor_mode": cell["vendor_mode"], "seed": seed,
                    "method": p.method, "budget": budget, "cost": p.cost,
                    "exposure": round(p.exposure, 4),
                    "relative_exposure": round(p.exposure / ref, 5),
                })
    return rows


def summarise_scores(rows):
    """Aggregate: mean relative exposure over all cells and seeds, and regret
    versus the best method that ran in the same (cell, seed)."""
    by_key = {}
    for r in rows:
        by_key.setdefault((r["cell"], r["seed"]), []).append(r)
    agg = {}
    for group in by_key.values():
        best = min(r["relative_exposure"] for r in group)
        for r in group:
            a = agg.setdefault(r["method"], {"rel": [], "regret": []})
            a["rel"].append(r["relative_exposure"])
            a["regret"].append(r["relative_exposure"] - best)
    out = [{
        "method": m, "n": len(a["rel"]),
        "mean_relative_exposure": round(float(np.mean(a["rel"])), 4),
        "mean_regret_vs_best": round(float(np.mean(a["regret"])), 4),
    } for m, a in agg.items()]
    return sorted(out, key=lambda r: r["mean_relative_exposure"])


def run_sweeps(seeds=SEEDS):
    rows = []
    for experiment, values in SWEEPS.items():
        for mode in VENDOR_MODES:
            if experiment == "vendor_delay" and mode == "blocked":
                continue
            for value in values:
                for seed in seeds:
                    plans, budget, problem = run_cell(
                        {experiment: value, "vendor_mode": mode}, seed)
                    ref = plans[0].exposure
                    for p in plans:
                        rows.append({
                            "experiment": experiment, "vendor_mode": mode,
                            "value": value, "seed": seed, "method": p.method,
                            "budget": budget, "cost": p.cost,
                            "exposure": round(p.exposure, 4),
                            "relative_exposure": round(p.exposure / ref, 5),
                        })
    return rows


def summarise_sweeps(rows):
    groups = {}
    for r in rows:
        groups.setdefault((r["experiment"], r["vendor_mode"], r["value"], r["method"]),
                          []).append(r["relative_exposure"])
    return [{
        "experiment": e, "vendor_mode": m, "value": v, "method": meth,
        "n_seeds": len(vals),
        "mean_relative_exposure": round(float(np.mean(vals)), 5),
        "sd_relative_exposure": round(float(np.std(vals, ddof=1)), 5),
    } for (e, m, v, meth), vals in groups.items()]


def action_usage(seeds=SEEDS, fractions=(0.05, 0.10, 0.25, 0.50, 1.00), mode="blocked"):
    """Share of assets given each action by the exact optimizer, per budget."""
    rows = []
    for frac in fractions:
        counts, total = {}, 0
        for seed in seeds:
            plans, _, _ = run_cell({"budget_fraction": frac, "vendor_mode": mode}, seed,
                                   planner_names=["optimizer"])
            for action in plans[0].choices.values():
                counts[action] = counts.get(action, 0) + 1
                total += 1
        for action, n in sorted(counts.items()):
            rows.append({"vendor_mode": mode, "budget_fraction": frac,
                         "action": action, "share_of_assets": round(n / total, 4)})
    return rows


def funding_split_experiment(seeds=SEEDS, budget_fraction=0.25, second_start=2.0,
                             splits=(1.0, 0.7, 0.5, 0.3), modes=VENDOR_MODES):
    """Total budget fixed; share `split` is available now, the rest at
    `second_start` years. Compares joint-optimal and myopic phased plans."""
    from .extended import myopic_phased_plan, phased_plan
    rows = []
    for mode in modes:
        for split in splits:
            for seed in seeds:
                assets = generate_inventory(N_ASSETS, seed, DEFAULT["blocked_share"])
                vendor = VendorPolicy(mode, DEFAULT["vendor_delay"])
                total = int(budget_fraction * full_migration_cost(assets))
                b0 = int(total * split)
                b1 = total - b0
                ref = sum(o[0].exposure for o in make_problem(assets, vendor=vendor).options.values())
                if b1 == 0:
                    plan, _, _ = phased_plan(assets, (0.0,), (b0,), vendor=vendor)
                    myo = plan
                else:
                    starts = (0.0, second_start)
                    plan, _, _ = phased_plan(assets, starts, (b0, b1), vendor=vendor)
                    myo = myopic_phased_plan(assets, starts, (b0, b1), vendor=vendor)
                for p in (plan, myo):
                    rows.append({"vendor_mode": mode, "share_now": split, "seed": seed,
                                 "method": p.method,
                                 "relative_exposure": round(p.exposure / ref, 5)})
    return rows


def action_set_experiment(seeds=SEEDS, budget_fraction=0.25, modes=VENDOR_MODES):
    """Exact optimum with the v1 action set versus the extended (combined) set."""
    from .extended import extended_actions
    from .planners import optimizer
    rows = []
    for mode in modes:
        for seed in seeds:
            assets = generate_inventory(N_ASSETS, seed, DEFAULT["blocked_share"])
            vendor = VendorPolicy(mode, DEFAULT["vendor_delay"])
            budget = int(budget_fraction * full_migration_cost(assets))
            for name, actions in (("v1_actions", default_actions()),
                                  ("extended_actions", extended_actions())):
                problem = make_problem(assets, actions, vendor=vendor)
                ref = sum(o[0].exposure for o in problem.options.values())
                rows.append({"vendor_mode": mode, "seed": seed, "action_set": name,
                             "relative_exposure": round(optimizer(problem, budget, None).exposure / ref, 5)})
    return rows


def scenario_set_experiment(seeds=SEEDS, budget_fractions=(0.10, 0.25, 0.50),
                            modes=VENDOR_MODES, sets=("central-v1", "gri2025-v1", "short-v1")):
    """Every planner under the central and the short-horizon arrival sets.

    Rows: mean relative exposure over seeds, per (scenario set, vendor mode,
    budget, method). Lower is better."""
    acc = {}
    for sset in sets:
        for mode in modes:
            for bf in budget_fractions:
                for seed in seeds:
                    plans, _, problem = run_cell(
                        {"scenario_set": sset, "vendor_mode": mode, "budget_fraction": bf}, seed)
                    ref = sum(o[0].exposure for o in problem.options.values())
                    for p in plans:
                        acc.setdefault((sset, mode, bf, p.method), []).append(p.exposure / ref)
    return [{"scenario_set": k[0], "vendor_mode": k[1], "budget_fraction": k[2],
             "method": k[3], "n": len(v), "mean_relative_exposure": round(float(np.mean(v)), 4)}
            for k, v in acc.items()]
