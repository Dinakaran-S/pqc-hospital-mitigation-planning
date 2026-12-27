"""Reproduce results/phase2_*.csv. Run from the repo root: python scripts/run_phase2.py"""
import collections, csv, os, statistics as st, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from pqcplan import phase2 as P


def write(name, rows):
    with open(os.path.join("results", name), "w", newline="") as f:
        fields = list(dict.fromkeys(k for r in rows for k in r))
        w = csv.DictWriter(f, fieldnames=fields, restval=""); w.writeheader(); w.writerows(rows)
    print("wrote", name, len(rows))


# 1. global sensitivity of the central claim
rows = P.global_sensitivity(n=2000, seed=0)
write("phase2_global_draws.csv", rows)
summ = []
for label, sel in (("all draws", lambda r: True),
                   ("vendor blocked", lambda r: r["vendor_mode"] == "blocked"),
                   ("vendor delayed", lambda r: r["vendor_mode"] == "delayed"),
                   ("main window (before arrival)", lambda r: r["window"] == "before_arrival"),
                   ("all-years window", lambda r: r["window"] == "all"),
                   ("effectiveness of compensate and hybridize both <= 0.5x", lambda r: r["eff_compensate_x"] <= 0.5 and r["eff_hybridize_x"] <= 0.5),
                   ("effectiveness of compensate and hybridize both >= 0.9x", lambda r: r["eff_compensate_x"] >= 0.9 and r["eff_hybridize_x"] >= 0.9)):
    sub = [r for r in rows if sel(r)]
    summ.append({"subset": label, **{k: round(v, 4) for k, v in P.claim_rates(sub).items()}})
rep = P.global_sensitivity(n=2000, seed=1)       # replication with a different Latin hypercube
summ.append({"subset": "replication (different sample)", **{k: round(v, 4) for k, v in P.claim_rates(rep).items()}})
write("phase2_global_summary.csv", summ)
write("phase2_global_importance.csv", P.importance(rows))

# 2. shared gateways
sh = P.shared_sensitivity(n=400, seed=0)
write("phase2_shared_draws.csv", sh)
lead = np.array([r["shared_lead"] for r in sh])
write("phase2_shared_summary.csv", [{"draws": len(sh), "lead_median": round(float(np.median(lead)), 4),
      "share_lead_over_0.02": round(float(np.mean(lead >= 0.02)), 4), "share_lead_over_0.05": round(float(np.mean(lead >= 0.05)), 4),
      "share_lead_below_0.005": round(float(np.mean(lead < 0.005)), 4)}])
write("phase2_shared_importance.csv", P.shared_importance(sh))

# 3. correlated failure
fr = P.failure_experiment()
write("phase2_failure_draws.csv", fr)
agg = collections.defaultdict(list)
for r in fr:
    agg[(r["failure_prob"], r["failure_model"], r["plan"])].append((r["mean_rel_exposure"], r["cvar95_rel_exposure"]))
write("phase2_failure_summary.csv", [{"failure_prob": k[0], "failure_model": k[1], "plan": k[2],
      "mean_rel_exposure": round(st.mean(x[0] for x in v), 4), "cvar95_rel_exposure": round(st.mean(x[1] for x in v), 4)}
      for k, v in sorted(agg.items())])

# 4. where the gain comes from
write("phase2_decomposition.csv", P.decomposition())
