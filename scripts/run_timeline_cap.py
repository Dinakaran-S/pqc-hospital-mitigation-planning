"""Reproduce results/timeline_cap.csv (needs scipy). Run from the repo root."""
import csv, os, sys, statistics as st
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from hospmit.inventory import generate_inventory
from hospmit.model import VendorPolicy, make_problem, full_migration_cost
from hospmit.planners import optimizer
from hospmit.timeline import timeline_milp, schedule_static, schedule_ranking
rows = []
rng = np.random.default_rng(0)
for seed in range(6):
    assets = generate_inventory(60, seed=seed, vendor_blocked_share=0.30)
    pr = make_problem(assets, vendor=VendorPolicy("blocked"))
    B = int(round(0.25 * full_migration_cost(assets)))
    defer = sum(o[0].exposure for o in pr.options.values())
    stat = optimizer(pr, B, rng)
    for cap in (None, 8, 5, 3):
        plans = {"timeline_milp": timeline_milp(pr, B, 6, 30, max_starts=cap),
                 "schedule_optimizer": schedule_static(pr, stat.choices, B, 6, max_starts=cap),
                 "schedule_ranking": schedule_ranking(pr, B, 6, max_starts=cap)}
        for m, p in plans.items():
            rows.append(dict(seed=seed, max_starts_per_year=cap or "none", method=m,
                             rel_exposure=round(p.exposure / defer, 4),
                             actions=sum(1 for a, s in p.choices.values() if a != "defer")))
with open("results/timeline_cap.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
agg = {}
for r in rows:
    agg.setdefault((r["max_starts_per_year"], r["method"]), []).append(r["rel_exposure"])
for k, v in agg.items():
    print(k, round(st.mean(v), 3))
