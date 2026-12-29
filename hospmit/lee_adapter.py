"""Head-to-head adapter for Lee's open_pqc_transition_planner (optional).

Lee's repository (MIT) is NOT a dependency of hospmit. This module needs a
local checkout plus numpy, scipy, pandas and jsonschema; nothing runs on
import. Usage:  python -m hospmit.lee_adapter --lee PATH_TO_CHECKOUT/src

Direction of the mapping: Lee's synthetic CBOM is the common inventory. Each
transition-required record becomes one hospmit Asset, so both planners plan
for the same assets. Both plans are then scored on hospmit's independent
harm simulator (hospmit.harm_sim), which neither planner uses internally.

Not comparable (see docs/lee_head_to_head.md): Lee's model has two routes
(direct, hybrid-first) and quarterly staffing, change-window, RTO, evidence
and precedence constraints. hospmit has eight actions, one total budget and no
precedence. The mapping below is an assumption, not a validated equivalence.
"""
import argparse
import csv
import sys

import numpy as np

from .harm_sim import evaluate_plans
from .model import Asset, VendorPolicy, full_migration_cost, make_problem
from .planners import run_planners

KEEP = ("optimizer", "greedy_action", "migrate_only_optimal", "rank_risk", "rank_density", "qars")


def lee_to_assets(cbom, vendor_lag_q=4):
    """Map Lee's transition-required records to hospmit Assets.

    role: 'sig' when w_sig > w_conf, else 'kex'.
    weight: w_conf + w_sig.  lifetime: confidentiality_shelf_life_years.
    complexity: 1-5 from the quintile of cost_direct_ncu.
    vendor_blocked: vendor_readiness_lag_q >= vendor_lag_q (assumption).
    """
    rec = [a for a in cbom if a["transition_required"]]
    costs = np.array([a["cost_direct_ncu"] for a in rec])
    cuts = np.quantile(costs, [0.2, 0.4, 0.6, 0.8])
    out = []
    for a, c in zip(rec, costs):
        out.append(Asset(
            asset_id=a["asset_id"], category="default",
            role="sig" if a["w_sig"] > a["w_conf"] else "kex",
            data_lifetime_years=float(a["confidentiality_shelf_life_years"]),
            weight=float(a["w_conf"] + a["w_sig"]) * 10.0,
            complexity=int(1 + np.searchsorted(cuts, c, side="right")),
            vendor_blocked=int(a["vendor_readiness_lag_q"]) >= vendor_lag_q,
        ))
    return rec, out


def lee_plan_to_choices(schedule):
    """Direct route -> migrate; hybrid-first route -> hybridize."""
    return {aid: ("migrate" if s["route"] == "D" else "hybridize") for aid, s in schedule.items()}


def choices_to_naive_schedule(choices, by_id):
    """Translate hospmit choices into Lee's schedule format with NAIVE timing.

    migrate -> direct route finishing after hospmit's 4-year delay (quarter 16);
    hybridize -> hybrid-first route at its 2-year delay (quarter 8). Every other
    action has no counterpart in Lee's model and is left unscheduled. Timing
    ignores Lee's staffing, window, RTO and precedence limits on purpose: the
    resulting violation counts show how far a hospmit plan is from executable
    under his model.
    """
    sched = {}
    for aid, act in choices.items():
        a = by_id[aid]
        if act == "migrate":
            m, route, L = 16, "D", int(a["duration_direct_q"])
            cost = float(a["cost_direct_ncu"])
        elif act == "hybridize":
            m, route, L = 8, "H", int(a["duration_hybrid_q"])
            cost = float(a["cost_hybrid_ncu"])
        else:
            continue
        final = m if route == "D" else m + int(a["vendor_readiness_lag_q"])
        sched[aid] = {"route": route, "start": m - L + 1, "milestone": m, "final": final,
                      "cost_total": cost, "evidence_work_pw": float(a["evidence_work_pw"]),
                      "evidence_complete": True}
    return sched


def run_one(lee_mods, archetype, seed, n_assets, budget_scale, time_limit, vendor_lag_q, sim_runs):
    gen, arch, milp, metrics = lee_mods
    cbom = gen.generate_cbom(archetype, seed, n_assets=n_assets)
    cfg0 = arch.ARCHETYPES[archetype]
    k = (n_assets / cfg0["n_assets"]) * budget_scale
    cfg = {"budget_total_ncu": cfg0["budget_total_ncu"] * k,
           "workforce_fte_quarters": cfg0["workforce_fte_quarters"] * k,
           "change_window_minutes": cfg0["change_window_minutes"] * k}
    rec, assets = lee_to_assets(cbom, vendor_lag_q)
    res = milp.solve_milp(cbom, cfg, time_limit=time_limit, lp_relaxation=False)
    lee_choices = lee_plan_to_choices(res["schedule"])
    lee_spend = sum(float(next(a for a in rec if a["asset_id"] == i)["cost_direct_ncu"] if s["route"] == "D"
                          else next(a for a in rec if a["asset_id"] == i)["cost_hybrid_ncu"])
                    for i, s in res["schedule"].items())
    full = sum(a["cost_direct_ncu"] for a in rec)
    frac_budget = cfg["budget_total_ncu"] / full
    frac_spent = lee_spend / full
    problem = make_problem(assets, vendor=VendorPolicy("delayed"))
    budget = int(round(frac_budget * full_migration_cost(assets)))
    plans = {p.method: p.choices for p in run_planners(problem, budget, np.random.default_rng(seed), KEEP)}
    # same planners at the share Lee's plan actually spent (his staffing/window limits bind before his budget)
    spent_budget = int(round(frac_spent * full_migration_cost(assets)))
    for p in run_planners(problem, spent_budget, np.random.default_rng(seed), KEEP):
        plans[p.method + "@lee_spend"] = p.choices
    plans["lee_milp"] = lee_choices
    plans["defer"] = {}
    sim = evaluate_plans(assets, plans, runs=sim_runs, seed=seed, delayed_vendor=True)
    by_id = {a["asset_id"]: a for a in rec}
    lee_m = {}
    for name, ch in plans.items():
        sched = res["schedule"] if name == "lee_milp" else choices_to_naive_schedule(ch, by_id)
        ev = metrics.evaluate_plan(cbom, sched, cfg)
        lee_m[name] = (ev["rhey_normalized"], ev["budget_violations"] + ev["workforce_violations"]
                       + ev["change_window_violations"] + ev["rto_violations"] + ev["precedence_violations"],
                       ev["deadline_compliance_rate"])
    return [{
        "archetype": archetype, "seed": seed, "n_transition_assets": len(assets),
        "budget_scale": budget_scale, "vendor_lag_q": vendor_lag_q,
        "budget_share_of_full_cost": round(frac_budget, 4),
        "lee_spend_share": round(frac_spent, 4),
        "lee_status": res.get("status"), "lee_mip_gap": res.get("mip_gap"),
        "lee_scheduled": len(lee_choices), "method": name,
        "sim_relative_exposure": round(sim[name]["rel"], 4),
        "sim_cvar95": round(sim[name]["cvar95"], 4),
        "lee_rhey_normalized": lee_m[name][0],
        "lee_constraint_violations": lee_m[name][1],
        "lee_deadline_compliance": lee_m[name][2],
    } for name in plans]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--lee", required=True, help="path to Lee's checkout src/ directory")
    ap.add_argument("--out", default="results/lee_head_to_head.csv")
    ap.add_argument("--archetypes", nargs="+", default=["public_agency", "fintech"])
    ap.add_argument("--seeds", nargs="+", type=int, default=[0, 1, 2, 3, 4])
    ap.add_argument("--n", type=int, default=80)
    ap.add_argument("--scales", nargs="+", type=float, default=[0.5, 1.0, 2.0])
    ap.add_argument("--lags", nargs="+", type=int, default=[4])
    ap.add_argument("--time-limit", type=float, default=20.0)
    ap.add_argument("--runs", type=int, default=500)
    a = ap.parse_args(argv)
    sys.path.insert(0, a.lee)
    from pqc_planner import archetypes, generator, metrics, model_milp
    mods = (generator, archetypes, model_milp, metrics)
    rows = []
    for arch in a.archetypes:
        for seed in a.seeds:
            for sc in a.scales:
                for lag in a.lags:
                    rows += run_one(mods, arch, seed, a.n, sc, a.time_limit, lag, a.runs)
    with open(a.out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    return rows


if __name__ == "__main__":
    main()
