# Time-indexed planning (bridge to Lee-style models)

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
4. **Choosing actions and start years jointly helps only a little.** The joint
   MILP beats "optimize statically, then schedule" by about 0.003 at 25% budget
   and up to 0.011 at 50% budget with six tranches (about 4%). The static plan
   is already close to the joint optimum under this cost structure.

## Limits

- Cost is booked in the start year; real programmes spread it over the action's
  duration.
- No staffing, window, RTO, precedence or evidence limits, so this is not a
  replacement for Lee's planner. Adding them is the next step.
- Phasing is a single assumed pattern (equal tranches).
