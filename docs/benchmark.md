# Benchmark `hospmit-bench-v2`

Score any planner with `python -m hospmit.score`. Everything is seeded and synthetic; all parameters are assumptions (`docs/assumptions.md`).

| Item | Value |
|---|---|
| Inventory generator | `hospmit-inventory-v1.0` (unchanged since v1; golden-hash tested) |
| Inventory | 60 assets per seed, 20 seeds (0 to 19), key-exchange and signature categories, 30% vendor-affected |
| Asset complexity | integers 2 to 7 (category base 3 to 6, plus noise -1 to +1, minimum 1 enforced; the observed range over the 20 seeds is 2 to 7). The CBOM schema allows 1 to 10 for real inventories. |
| Grid | **6 cells**: 3 budgets (10%, 25%, 50% of the cost of migrating everything) x 2 vendor readings (blocked, delayed) |
| Runs | each cell on all 20 seeds, so **120 (cell, seed) runs** per planner (`n = 120` in `results/benchmark_scores.csv`) |
| Arrival set | `central-v1` (8, 15, 25 years; 0.25, 0.5, 0.25) |
| Model | main configuration: harvest window "before_arrival", in-transit and at-rest separated (`ModelOptions` defaults) |
| Metric | mean relative exposure (exposure over the exposure of doing nothing; lower is better); regret is the gap to the exact optimizer in the same (cell, seed) |
| Planners | 17 registered (below) |

**What changed from v1.** v1 counted all 30 cohorts and credited actions with whole-asset effectiveness. v2 uses the corrected model (Phase 1 in `docs/phase1_results.md`), so v1 and v2 scores are not comparable.

## The 17 registered planners

| Group | Planners |
|---|---|
| Action-aware (full menu) | `optimizer` (exact), `greedy_action`, `opt_no_retention` |
| Migrate-only optimum | `migrate_only_optimal` |
| Migrate-only rankings (11) | `rank_risk`, `rank_lifetime`, `rank_weight`, `rank_density`, `rank_mosca`, `qars`, `europol_style`, `europol_scored`, `aivd_handbook`, `shaw_cod`, `cost_of_delay` |
| References | `defer_all`, `random_migrate` |

The published-method baselines (`qars`, `europol_scored`, `aivd_handbook`, `shaw_cod`) are our mappings of those methods onto our asset fields, not reproductions. Menu-equipped versions of the rankings (`+menu_density`, `+menu_best`) are our adaptations and live in `hospmit/fairness.py`, outside the benchmark.

## Reproduce

`python -m hospmit.reproduce` regenerates every CSV, figure and page (about 12 minutes; `--core-only` skips the phase and timeline analyses). The Lee head-to-head needs an external checkout and is not regenerated.
