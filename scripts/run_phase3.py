"""Reproduce results/phase3_*.csv (needs scipy for the timeline checks)."""
import collections, csv, os, statistics as st, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from hospmit import phase3 as P


def write(name, rows):
    with open(os.path.join("results", name), "w", newline="") as f:
        fields = list(dict.fromkeys(k for r in rows for k in r))
        w = csv.DictWriter(f, fieldnames=fields, restval=""); w.writeheader(); w.writerows(rows)
    print("wrote", name, len(rows))


write("phase3_fairness.csv", P.fairness_experiment())
rows = P.timeline_checks()
write("phase3_timeline_cap_draws.csv", rows)
agg = collections.defaultdict(list)
for r in rows:
    agg[(r["max_starts_per_year"], r["plan"])].append(r)
write("phase3_timeline_cap_summary.csv", [
    {"max_starts_per_year": k[0], "plan": k[1], "mean_rel_exposure": round(st.mean(x["rel_exposure"] for x in v), 4),
     "milp_runs_not_proven_optimal": sum(1 for x in v if x["solver_status"] not in ("", "optimal")),
     "max_mip_gap": max([x["mip_gap"] for x in v if x["mip_gap"] != ""] or [""])}
    for k, v in agg.items()])
