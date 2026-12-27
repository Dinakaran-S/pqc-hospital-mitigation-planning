# Baselines

All baselines use the same exposure model and budget. The "migrate only" ones can only choose `migrate`/`migrate_sig`.

| Planner | Idea | Status |
|---|---|---|
| `rank_risk`, `rank_lifetime`, `rank_weight`, `rank_density` | rank assets by one score, migrate in order while budget remains | our simple baselines |
| `europol_style` | ordinal quantum-risk level (1-5, from exposure-if-deferred) first, shortest migration time (complexity) second | inspired by the two-criteria idea (quantum risk x migration time) in Europol's Quantum Safe Financial Forum material; **not a reproduction**. The 5-level scale and the use of complexity as migration time are our assumptions |
| `cost_of_delay` | Smith's rule: order by cost-of-delay rate / effort, where cost-of-delay is the extra expected exposure from finishing migration one year later | scheduling rule from the literature on single-machine weighted completion time (citation to verify before use); applied here as a heuristic ordering under a budget |
| `migrate_only_optimal` | exact optimum when migration is the only action | upper bound for any migrate-only plan in this model |
| `greedy_action` | action-aware greedy by exposure removed per cost | ablation: heuristic with all actions |
| `opt_no_retention` | exact optimum without retention actions | ablation of the retention action |
| `optimizer` | exact optimum with all registered actions | the proposed method |
| `random_migrate`, `defer_all` | sanity references | |

**PQC Planner.** The coordinator named a tool called "PQC Planner". A web search found no paper or tool by that name, and a method cannot be reproduced from an abstract alone, so it is not implemented. If the author has a citation, add it to `provenance.py` and implement it through `register_planner` only if the method is fully specified.

Add a planner:

```python
from pqcplan import register_planner
from pqcplan.planners import make_plan, defer_choices

@register_planner("my_planner")
def my_planner(problem, budget, rng):
    picks = defer_choices(problem.options)   # {asset_id: Option}
    return make_plan("my_planner", picks)
```

Score it without registering: `python -m pqcplan.score --planner mypkg.mymod:my_planner`.
