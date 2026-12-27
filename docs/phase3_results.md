# Phase 3: fairness and solver checks

All numbers are synthetic and conditional on assumed parameters (main configuration: pre-arrival window, in-transit/at-rest separation; 25% budget; 20 seeds for fairness, 8 seeds for the timeline check).

## 1. Baselines with the same action menu

The published ranking baselines use migrate only. Where a method allows it we give it the full menu. **Each `+menu_*` row is OUR adaptation, not the original method.** The baseline's asset ranking is kept; only the choice of action per asset changes.

- `+menu_density`: walk assets in the baseline's order, repeatedly upgrading to the option with the best exposure reduction per extra cost.
- `+menu_best`: upgrade to the option with the largest absolute reduction that fits.

Mean relative exposure, blocked reading (delayed reading is similar):

| Planner | As published (migrate only) | +menu_density | +menu_best |
|---|---|---|---|
| Exact optimizer | 0.518 | | |
| greedy_action (ours) | 0.519 | | |
| migrate-only optimum | 0.627 | | |
| rank_risk | 0.645 | 0.574 | 0.621 |
| rank_density | 0.628 | 0.553 | 0.618 |
| qars | 0.648 | 0.578 | 0.639 |
| europol_style | 0.638 | 0.571 | 0.613 |
| shaw_cod | 0.639 | 0.555 | 0.611 |
| cost_of_delay | 0.635 | 0.556 | 0.627 |
| rank_lifetime / rank_mosca | 0.696 | 0.593 | 0.675 / 0.688 |
| europol_scored | 0.716 | 0.594 | 0.698 |
| aivd_handbook | 0.733 | 0.604 | 0.713 |

Reading: the menu closes roughly 20-68% of the gap between a baseline and the migrate-only optimum (best: rank_density 68%, shaw_cod 66%), but no adapted baseline reaches the optimizer; the best remaining gap is 0.035 (rank_density+menu_density). So most of the earlier "lead" over ranking baselines was the menu, and a smaller part is ordering. `+menu_best` is often worse than migrate only: greedily grabbing the largest reduction wastes budget. That is a negative result about that adaptation, not about the baselines. Full table: `results/phase3_fairness.csv`.

## 2. "Optimizer wins N of N" removed as evidence

The optimizer is exact on the model it is scored on, so it cannot lose. `optimizer_wins_share` is gone from `paired_stats`, and the sentences in `manuscript.md`, `paper_abstract_discussion.md` and `mitigation_model.md` now say the intervals report gap size only.

## 3. Property tests (`tests/test_solvers.py`)

- `solve_exact` equals brute force on 12 random instances (ties and zero-cost options included).
- `timeline_milp` equals brute-force enumeration on a tiny time-indexed instance and reports status `optimal`, gap <= 1e-6.
- Joint MILP <= fixed-action MILP <= greedy scheduler, and joint greedy start caps are respected.
- Every menu-adapted baseline stays within budget and never beats the optimum; the planner registry is not left patched.

## 4. MILP status and gap

`TimelinePlan` now carries `status` and `mip_gap`. Over the 192 timeline runs every MILP finished optimal, with maximum gap 1e-6 (`results/phase3_timeline_cap_summary.csv`).

## 5. Does the capacity result survive a better scheduler?

Mean relative exposure by yearly start cap (6 years, 8 seeds):

| Cap | Joint MILP | Static plan + optimal scheduler | Static plan + greedy scheduler | Joint greedy | Risk ranking (best scheduler) |
|---|---|---|---|---|---|
| none | 0.571 | 0.576 | 0.583 | 0.590 | 0.711 |
| 8 | 0.573 | 0.578 | 0.589 | 0.588 | 0.711 |
| 5 | 0.596 | 0.616 | 0.690 | 0.633 | 0.711 |
| 3 | 0.661 | 0.687 | 0.801 | 0.739 | 0.711 |

The earlier claim "optimize-then-schedule loses to ranking at a tight cap" **partly dissolves**: it was true with the greedy scheduler (0.801 vs 0.711 at cap 3) but with an optimal scheduler the static plan (0.687) beats ranking (0.711). What survives: joint choice of action and year still beats optimize-then-schedule (0.661 vs 0.687, gap grows as the cap tightens), and a cheap joint greedy is much better than a greedy scheduler. The ranking row is flat across caps because the ranking plan migrates few assets. Caveat: the static plan still ignores the cap when choosing actions, so the ordering conclusion is about this model only.

## What changed relative to before
- Lead of the optimizer over "ranking baselines" shrinks from ~0.13-0.21 to ~0.035-0.09 once baselines get the menu.
- Capacity claim narrowed as above.
- New: status/gap recording, brute-force tests, no win counts.
