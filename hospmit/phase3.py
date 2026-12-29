"""Phase 3: fairness and solver checks. Synthetic, conditional on assumed parameters."""
import numpy as np

from .benchmark import SEEDS, run_cell
from .fairness import MODES, RANKING_BASELINES, menu_adapted
from .inventory import generate_inventory
from .model import VendorPolicy, full_migration_cost, make_problem
from .planners import greedy_action, optimizer, migrate_only_optimal
from .registry import PLANNER_REGISTRY


def fairness_experiment(seeds=SEEDS, budget_fraction=0.25, blocked_share=0.30):
    """Each ranking baseline, as published (migrate only) and with our menu
    adaptations, against the exact optimum. Mean relative exposure over seeds."""
    rows = []
    for mode in ("blocked", "delayed"):
        acc = {}
        for seed in seeds:
            plans, budget, pr = run_cell({"budget_fraction": budget_fraction, "blocked_share": blocked_share,
                                          "vendor_mode": mode}, seed,
                                         ["optimizer", "greedy_action", "migrate_only_optimal", *RANKING_BASELINES])
            ref = sum(o[0].exposure for o in pr.options.values())
            for p in plans:
                acc.setdefault(p.method, []).append(p.exposure / ref)
            rng = np.random.default_rng(seed)
            for name in RANKING_BASELINES:
                for m in MODES:
                    p = menu_adapted(name, m)(pr, budget, rng)
                    acc.setdefault(p.method, []).append(p.exposure / ref)
        opt = np.mean(acc["optimizer"])
        mig = np.mean(acc["migrate_only_optimal"])
        for method, v in acc.items():
            mean = float(np.mean(v))
            base_name = method.split("+")[0]
            rows.append({"vendor_mode": mode, "method": method,
                         "kind": ("optimum" if method in ("optimizer",) else
                                  "our heuristic" if method == "greedy_action" else
                                  "as published (migrate only)" if "+" not in method else
                                  "our menu adaptation"),
                         "mean_relative_exposure": round(mean, 4),
                         "gap_to_optimizer": round(mean - opt, 4),
                         "share_of_gap_to_migrate_only_optimum_closed": round((mig - mean) / (mig - opt), 3) if mig > opt else 0.0})
    return rows


def timeline_checks(seeds=range(8), years=6, budget_fraction=0.25, caps=(None, 8, 5, 3), vendor="blocked",
                    time_limit=30.0):
    """Does the capacity result survive better schedulers? Main configuration."""
    from .timeline import schedule_static, timeline_greedy, timeline_milp
    rows = []
    for seed in seeds:
        assets = generate_inventory(60, seed=seed, vendor_blocked_share=0.30)
        pr = make_problem(assets, vendor=VendorPolicy(vendor))
        B = int(round(budget_fraction * full_migration_cost(assets)))
        defer = sum(o[0].exposure for o in pr.options.values())
        rng = np.random.default_rng(seed)
        stat = optimizer(pr, B, rng).choices
        rank = PLANNER_REGISTRY["rank_risk"](pr, B, rng).choices
        for cap in caps:
            plans = {
                "joint MILP (action and start year)": timeline_milp(pr, B, years, time_limit, max_starts=cap),
                "static optimizer plan, optimal scheduler (MILP on start years)":
                    timeline_milp(pr, B, years, time_limit, max_starts=cap, fixed_actions=stat,
                                  method="static_plan_optimal_schedule"),
                "static optimizer plan, greedy scheduler": schedule_static(pr, stat, B, years, max_starts=cap),
                "joint greedy (action and start year)": timeline_greedy(pr, B, years, cap),
                "risk ranking, optimal scheduler (MILP on start years)":
                    timeline_milp(pr, B, years, time_limit, max_starts=cap, fixed_actions=rank,
                                  method="ranking_optimal_schedule"),
                "risk ranking, greedy scheduler": schedule_static(pr, rank, B, years, max_starts=cap,
                                                                    method="ranking_greedy_schedule"),
            }
            for name, p in plans.items():
                rows.append({"seed": seed, "max_starts_per_year": cap or "none", "plan": name,
                             "rel_exposure": round(p.exposure / defer, 4),
                             "solver_status": p.status, "mip_gap": "" if p.mip_gap != p.mip_gap else round(p.mip_gap, 6)})
    return rows
