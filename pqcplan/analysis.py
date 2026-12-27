"""Tests of how robust the headline result is: ablation, break-even, intervals.

All on the synthetic benchmark with assumed parameters.
 - ablation_experiment: exact optimum with one action removed at a time.
 - breakeven_experiment: effectiveness scale at which the action-aware optimum
   stops beating the best possible migrate-only plan.
 - paired_stats: paired differences with bootstrap 95% intervals over seeds.
"""
import numpy as np

from .benchmark import N_ASSETS, SEEDS, VENDOR_MODES, run_cell
from .planners import MIGRATE_ACTIONS, make_plan, restrict, solve_exact

ACTION_GROUPS = {
    "all_actions": None,
    "no_compensate": {"compensate", "compensate_sig"},
    "no_hybridize": {"hybridize"},
    "no_retention": {"retain", "retain_purge"},
    "no_signature_actions": {"compensate_sig", "migrate_sig"},
    "migrate_only": "migrate",
}


def _best(problem, budget, removed):
    if removed is None:
        opts = problem.options
    elif removed == "migrate":
        opts = restrict(problem.options, MIGRATE_ACTIONS)
    else:
        allowed = {o.action for os_ in problem.options.values() for o in os_} - removed
        opts = restrict(problem.options, allowed)
    return make_plan("x", solve_exact(opts, budget)).exposure


def ablation_experiment(seeds=SEEDS, budget_fraction=0.25):
    rows = []
    for mode in VENDOR_MODES:
        vals = {k: [] for k in ACTION_GROUPS}
        for seed in seeds:
            _, budget, problem = run_cell({"vendor_mode": mode, "budget_fraction": budget_fraction},
                                          seed, planner_names=["defer_all"])
            ref = sum(o[0].exposure for o in problem.options.values())
            for k, removed in ACTION_GROUPS.items():
                vals[k].append(_best(problem, budget, removed) / ref)
        for k, v in vals.items():
            rows.append({"vendor_mode": mode, "action_set": k, "n": len(v),
                         "mean_relative_exposure": round(float(np.mean(v)), 4)})
    return rows


def breakeven_experiment(seeds=SEEDS, budget_fraction=0.25,
                         scales=(0.0, 0.05, 0.10, 0.15, 0.20, 0.25, 0.35, 0.50, 0.75, 1.0)):
    """Gap = migrate-only optimum minus action-aware optimum (relative exposure).
    A gap near 0 means the extra actions no longer help."""
    rows = []
    for mode in VENDOR_MODES:
        for sc in scales:
            gaps, opt = [], []
            for seed in seeds:
                _, budget, problem = run_cell(
                    {"vendor_mode": mode, "budget_fraction": budget_fraction, "effectiveness_scale": sc},
                    seed, planner_names=["defer_all"])
                ref = sum(o[0].exposure for o in problem.options.values())
                a, m = _best(problem, budget, None) / ref, _best(problem, budget, "migrate") / ref
                opt.append(a)
                gaps.append(m - a)
            rows.append({"vendor_mode": mode, "effectiveness_scale": sc,
                         "optimizer": round(float(np.mean(opt)), 4),
                         "mean_gap_vs_migrate_only": round(float(np.mean(gaps)), 4)})
    return rows


def paired_stats(planners=("migrate_only_optimal", "cost_of_delay", "shaw_cod", "rank_risk",
                           "europol_scored", "aivd_handbook", "greedy_action"),
                 seeds=SEEDS, budget_fraction=0.25, n_boot=2000):
    """Per vendor mode: mean of (planner - optimizer) relative exposure over seeds,
    bootstrap 95% interval over seeds.

    This reports the SIZE of the gap. It is not evidence that the method is good:
    the optimizer is exact on the model it is scored on, so it cannot lose, and a
    count of "wins" would only restate that. (An earlier version reported the
    share of seeds won; it was removed.)"""
    rng = np.random.default_rng(12345)
    rows = []
    for mode in VENDOR_MODES:
        diffs = {p: [] for p in planners}
        for seed in seeds:
            plans, _, problem = run_cell({"vendor_mode": mode, "budget_fraction": budget_fraction},
                                         seed, ["defer_all", "optimizer", *planners])
            ref = sum(o[0].exposure for o in problem.options.values())
            by = {p.method: p.exposure / ref for p in plans}
            for p in planners:
                diffs[p].append(by[p] - by["optimizer"])
        for p, d in diffs.items():
            d = np.array(d)
            boots = [rng.choice(d, len(d)).mean() for _ in range(n_boot)]
            lo, hi = np.percentile(boots, [2.5, 97.5])
            rows.append({"vendor_mode": mode, "planner": p, "mean_diff_vs_optimizer": round(float(d.mean()), 4),
                         "ci95_low": round(float(lo), 4), "ci95_high": round(float(hi), 4)})
    return rows
