# Time-indexed planning (bridge to Lee-style models)

> **Numbers in this file come from the model used before Phase 1 (all 30 cohorts counted, whole-asset effectiveness, benchmark v1) and are superseded.** The corrected results are in `docs/paper.md`, `docs/phase1_results.md` to `docs/phase3_results.md` and the regenerated `results/` files. The text is kept for the method description and history; do not cite its numbers.

`pqcplan/timeline.py` adds the missing time dimension to the action-aware model.
The budget arrives in yearly tranches (unspent money rolls forward), and an
action started in year s takes effect s years later than its stated delay.
Reproduce with `python scripts/run_timeline.py` (needs scipy for the joint
solver; the scheduling planners are pure python). Results: `results/timeline.csv`.

Setup: 60 assets, 8 seeds, 30% vendor-blocked (both vendor readings), budgets of
25% and 50% of full migration cost, 1/3/6/10 yearly tranches. Exposure is the
model's expected exposure relative to doing nothing, not the independent
simulator, which has no start-year input.

## Results (mean over 8 seeds; blocked reading, 25% budget)

| Tranches | Static (ignores timing) | Joint MILP | Optimizer plan, scheduled | Ranking, scheduled |
|---|---|---|---|---|
| 1 | 0.279 | 0.279 | 0.279 | 0.576 |
| 3 | 0.279 | 0.289 | 0.290 | 0.588 |
| 6 | 0.279 | 0.308 | 0.311 | 0.606 |
| 10 | 0.279 | 0.337 | 0.340 | 0.633 |

The delayed reading and the 50% budget give the same shape.

## What it shows

1. **One tranche reproduces the static optimum exactly** (a test checks this),
   so the time-indexed model extends the static one rather than replacing it.
2. **Slow money costs exposure** for every planner: 0.28 to 0.34 for the
   optimizer as the budget stretches from one to ten tranches.
3. **The action menu keeps its lead under phasing.** At six tranches the
   scheduled optimizer plan sits near 0.31 against 0.61 for ranked
   migrate-only plans, so the earlier headline does not depend on ignoring time.
4. **Choosing actions and start years jointly helps only a little while capacity is loose** (see the last section for when it binds). The joint
   MILP beats "optimize statically, then schedule" by about 0.003 at 25% budget
   and up to 0.011 at 50% budget with six tranches (about 4%). The static plan
   is already close to the joint optimum under this cost structure.

## Limits

- Cost is booked in the start year; real programmes spread it over the action's
  duration.
- No staffing, window, RTO, precedence or evidence limits, so this is not a
  replacement for Lee's planner. Adding them is the next step.
- Phasing is a single assumed pattern (equal tranches).

## When change capacity binds (`results/timeline_cap.csv`)

A cap on how many assets can start a change each year is a simple stand-in for
Lee's staffing and change-window limits. Six tranches, 25% budget, blocked
reading, 6 seeds, expected exposure relative to doing nothing:

| Starts allowed per year | Joint MILP | Optimizer plan, scheduled | Ranking, scheduled |
|---|---|---|---|
| no cap | 0.304 | 0.307 | 0.603 |
| 8 | 0.306 | 0.317 | 0.603 |
| 5 | 0.401 | 0.449 | 0.603 |
| 3 | 0.543 | 0.631 | 0.608 |

With a tight cap, the plan chosen without regard to capacity (many cheap
actions) loses to simple ranking, because its cheap actions use up the allowed
starts. Choosing actions and start years jointly stays best. So the earlier
finding that joint choice adds little holds only while capacity is loose.
This is a count cap, not Lee's staffing model: effort per action is not
distinguished. Reproduce with `python scripts/run_timeline_cap.py`.

## Uncertainty and caveats (added after independent review)

Paired difference, scheduled optimizer plan minus joint MILP, over seeds and both vendor readings (16 pairs), with bootstrap 95% intervals: 0.0016 (0.0013 to 0.0018) at three tranches, 0.003 (0.0025 to 0.0035) at six tranches with a 25% budget, and 0.0105 (0.0097 to 0.0112) at six tranches with a 50% budget. In relative terms the joint gain is under 1% at a 25% budget and about 4% at a 50% budget. The intervals reflect inventory draws only, not uncertainty in the assumed parameters.

The capacity result compares against a simple greedy scheduler that drops actions it cannot fit, so part of the gap may come from the scheduler rather than from the plan. The joint MILP ran with a time limit and its solver status was not recorded.
