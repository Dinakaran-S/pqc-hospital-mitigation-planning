"""Phase 4: base comparison in the main configuration, with bootstrap intervals over seeds.
Writes results/phase4_main_table.csv. Synthetic inventories, assumed parameters."""
import csv
import pathlib

import numpy as np

from pqcplan.analysis import VENDOR_MODES
from pqcplan.benchmark import SEEDS, run_cell

PLANNERS = ["optimizer", "greedy_action", "migrate_only_optimal", "cost_of_delay", "rank_risk"]
BUDGETS = (0.10, 0.25, 0.50)


def ci(x, rng, n=2000):
    b = [rng.choice(x, len(x)).mean() for _ in range(n)]
    lo, hi = np.percentile(b, [2.5, 97.5])
    return float(lo), float(hi)


def main():
    rng = np.random.default_rng(2024)
    rows = []
    for mode in VENDOR_MODES:
        for bf in BUDGETS:
            vals = {p: [] for p in PLANNERS}
            for seed in SEEDS:
                plans, _, pr = run_cell({"vendor_mode": mode, "budget_fraction": bf}, seed, ["defer_all", *PLANNERS])
                ref = sum(o[0].exposure for o in pr.options.values())
                by = {p.method: p.exposure / ref for p in plans}
                for p in PLANNERS:
                    vals[p].append(by[p])
            mo = np.array(vals["migrate_only_optimal"])
            for p in PLANNERS:
                v = np.array(vals[p]); lo, hi = ci(v, rng)
                d = mo - v; dlo, dhi = ci(d, rng)
                rows.append({"vendor_mode": mode, "budget_fraction": bf, "planner": p, "seeds": len(v),
                             "mean_relative_exposure": round(float(v.mean()), 4),
                             "ci95_low": round(lo, 4), "ci95_high": round(hi, 4),
                             "lead_over_migrate_only": round(float(d.mean()), 4),
                             "lead_ci95_low": round(dlo, 4), "lead_ci95_high": round(dhi, 4)})
    out = pathlib.Path("results/phase4_main_table.csv")
    with out.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print("wrote", out, len(rows))


if __name__ == "__main__":
    main()
