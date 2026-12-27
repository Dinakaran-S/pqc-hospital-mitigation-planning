"""Reproduce results/effectiveness_priors_summary.csv. Run from the repo root."""
import csv, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pqcplan.priors import prior_experiment, summarise

PRIORS = {"wide (0.3-1.2x)": (0.3, 1.2), "pessimistic (0.1-0.8x)": (0.1, 0.8),
          "optimistic (0.8-1.2x)": (0.8, 1.2)}
out = []
for name, (lo, hi) in PRIORS.items():
    for s in summarise(prior_experiment(low=lo, high=hi)):
        out.append(dict(prior=name, **s))
with open("results/effectiveness_priors_summary.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
for s in out:
    print(s["prior"], s["vendor"], round(s["optimizer_plan"], 3), round(s["migrate_only_plan"], 3))
