"""Reproduce results/timeline.csv. Needs scipy (pip install scipy). Run from the repo root: python scripts/run_timeline.py"""
import csv, os, sys, statistics as st
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from hospmit.inventory import generate_inventory
from hospmit.model import VendorPolicy, make_problem, full_migration_cost
from hospmit.planners import optimizer, migrate_only_optimal
from hospmit.timeline import timeline_milp, schedule_static, schedule_ranking, static_exposure
rows=[]
rng=np.random.default_rng(0)
for mode in ("blocked","delayed"):
  for seed in range(8):
    assets=generate_inventory(60,seed=seed,vendor_blocked_share=0.30)
    pr=make_problem(assets,vendor=VendorPolicy(mode))
    full=full_migration_cost(assets)
    defer=sum(o[0].exposure for o in pr.options.values())
    for frac in (0.25,0.5):
      B=int(round(frac*full))
      stat=optimizer(pr,B,rng); mo=migrate_only_optimal(pr,B,rng)
      for Y in (1,3,6,10):
        res={"timeline_milp":timeline_milp(pr,B,Y,time_limit=30),
             "schedule_optimizer":schedule_static(pr,stat.choices,B,Y,method="schedule_optimizer"),
             "schedule_migrate_only":schedule_static(pr,mo.choices,B,Y,method="schedule_migrate_only"),
             "schedule_ranking":schedule_ranking(pr,B,Y)}
        for m,p in res.items():
          rows.append(dict(vendor=mode,seed=seed,budget_frac=frac,years=Y,method=m,rel_exposure=round(p.exposure/defer,4),
                           mean_start=round(np.mean([s for a,s in p.choices.values() if a!="defer"] or [0]),2),
                           n_actions=sum(1 for a,s in p.choices.values() if a!="defer")))
        rows.append(dict(vendor=mode,seed=seed,budget_frac=frac,years=Y,method="static_ignores_timing",rel_exposure=round(stat.exposure/defer,4),mean_start=0,n_actions=0))
w=csv.DictWriter(open('results/timeline.csv','w',newline=''),fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
import collections
agg=collections.defaultdict(list)
for r in rows: agg[(r['vendor'],r['budget_frac'],r['years'],r['method'])].append(r['rel_exposure'])
for k in sorted(agg): print(k, round(st.mean(agg[k]),3))
