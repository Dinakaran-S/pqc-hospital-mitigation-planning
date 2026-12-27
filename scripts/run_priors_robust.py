"""Reproduce results/effectiveness_priors_robust.csv. Run from the repo root."""
import collections, csv, os, statistics as st, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pqcplan.priors import robust_experiment

agg = collections.defaultdict(list)
for r in robust_experiment():
    agg[(r["eval_prior"], r["plan"])].append(r["rel_exposure"])
out = [dict(eval_prior=p, plan=m, mean_rel_exposure=round(st.mean(v), 4),
            worst_decile=round(sorted(v)[int(0.9 * len(v))], 4)) for (p, m), v in sorted(agg.items())]
with open("results/effectiveness_priors_robust.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
for r in out:
    print(r)
