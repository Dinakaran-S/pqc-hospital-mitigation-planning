# Baselines

All baselines use the same exposure model and budget. The "migrate only" ones can only choose `migrate`/`migrate_sig`.

| Planner | Idea | Status |
|---|---|---|
| `rank_risk`, `rank_lifetime`, `rank_weight`, `rank_density` | rank assets by one score, migrate in order while budget remains | our simple baselines |
| `europol_scored` | Europol (2026) scales: Quantum Risk = round(mean(shelf life, exposure, severity)), Migration Time = round(mean(availability, execution cost, external dependencies)), each 1-3; order by risk then migration time | scales read from the paper (CC BY 4.0). The paper's priority matrix is a picture we could not extract, so the ordering rule is ours, and the mapping from our asset fields to the factors is an assumption |
| `aivd_handbook` | handbook risk table (weakness x impact x migration effort -> risk 0-4), then lower effort first | table from the AIVD/CWI/TNO PQC Migration Handbook, 2nd ed., Fig. 2.7; the mapping from our assets to its three scores is an assumption |
| `shaw_cod` | order by cost of delay per unit of work (Smith's rule) with Shaw's cost-of-delay formula: classical term plus a quantum term integrating the arrival density against the data lifetime | formulas read from arXiv:2610.09029 v1; **our adaptation, not a reproduction**: value = harm weight, turnover = 1/lifetime, hazard 0.02 and discount 0.05 (assumed), arrival law fitted to our scenario set, work = complexity |
| `qars` | QARS 2025 score = mean of timeline T = min(1, (X+Y)/Z), sensitivity S and exposure E = v q; rank by score, migrate in order | formulas and Table 2 example read from the paper and unit-tested; **our mapping** of asset fields to S, q and Z is assumed (see `notes/qars.md`) |
| `rank_mosca` | order by Mosca-style margin X + Y - Z (data lifetime + migration time - expected arrival) | simple form of the inequality used by QARS and ETSI TR 104 016; the exact formulas in those documents are not reproduced |
| `europol_style` | ordinal quantum-risk level (1-5, from exposure-if-deferred) first, shortest migration time (complexity) second | inspired by the two-criteria idea (quantum risk x migration time) in Europol's Quantum Safe Financial Forum material; **not a reproduction**. The 5-level scale and the use of complexity as migration time are our assumptions |
| `cost_of_delay` | Smith's rule: order by cost-of-delay rate / effort, where cost-of-delay is the extra expected exposure from finishing migration one year later | scheduling rule from the literature on single-machine weighted completion time (citation to verify before use); applied here as a heuristic ordering under a budget |
| `migrate_only_optimal` | exact optimum when migration is the only action | upper bound for any migrate-only plan in this model |
| `greedy_action` | action-aware greedy by exposure removed per cost | ablation: heuristic with all actions |
| `opt_no_retention` | exact optimum without retention actions | ablation of the retention action |
| `optimizer` | exact optimum with all registered actions | the proposed method |
| `random_migrate`, `defer_all` | sanity references | |

**PQC Planner.** The project master record identifies it as Gharote et al., COMSNETS 2026 (poster track), an integer program that assigns each application to one migration phase under per-phase budget and resource limits; the record's author read it in full. An earlier web search in this project did not find it, the paper itself (DOI 10.1109/COMSNETS67989.2026.11418114) was supplied and checked on 27 Dec 2026 (see `notes/pqc_planner.md`). It is not reimplemented. `migrate_only_optimal` is the single-budget stand-in (exact optimum with migration as the only action); a phased, time-indexed reimplementation is not built.

**Shared-action baselines** (`rank_risk_gateway`, `group_greedy`, `migrate_only`, `shared_optimizer`) live in `pqcplan/shared.py` and are described in [`shared_actions.md`](shared_actions.md). `rank_mosca` is a plain Mosca-margin ordering; the QARS score itself is the `qars` planner (see `notes/qars.md`).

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
