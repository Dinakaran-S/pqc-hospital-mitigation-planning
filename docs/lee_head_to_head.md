# Head-to-head with Lee's open_pqc_transition_planner

> **Numbers in this file come from the model used before Phase 1 (all 30 cohorts counted, whole-asset effectiveness, benchmark v1) and are superseded.** The corrected results are in `docs/paper.md`, `docs/phase1_results.md` to `docs/phase3_results.md` and the regenerated `results/` files. The text is kept for the method description and history; do not cite its numbers.

Run on 2026-12-27 with the user's permission. Lee's repository (MIT) is not a
dependency; `pqcplan/lee_adapter.py` needs a local checkout plus numpy, scipy,
pandas and jsonschema. Results: `results/lee_head_to_head.csv`.

## What was run

- Common inventory: Lee's own synthetic CBOM (`generate_cbom`), archetypes
  `public_agency` and `fintech`, 80 records each (68-74 transition-required),
  seeds 0-2, so 6 inventories. Each transition-required record became one
  pqcplan asset (mapping in `lee_to_assets`; all of it is an assumption).
- Lee's budget, staffing and change-window caps were scaled by 80/800 or
  80/2000 and by a factor of 1.0 or 2.0 (12 instances). HiGHS time limit 60 s.
  **All 12 stopped at the time limit**, with MIP gaps of 0-13%, so his plans are
  near-optimal for his model, not proven optimal.
- Our planners got the same budget share (his budget over the cost of
  migrating everything) and, as a second row, the share his plan actually
  spent. His staffing and window limits bind before his budget does.
- Every plan was scored on the independent simulator (`harm_sim`), which
  neither tool uses internally. Plans were also scored in Lee's own metrics
  (RHEY, constraint violations, deadline compliance).

## Results (mean over 6 inventories; exposure relative to doing nothing)

Scale 1.0 (Lee spends 22-43% of full cost):

| Plan | Simulator exposure | Lee RHEY (norm.) | Lee constraint violations | Deadline compliance |
|---|---|---|---|---|
| optimizer (same budget) | 0.19 | 0.42 | 58 | 0.72 |
| migrate_only_optimal (same budget) | 0.25 | 0.45 | 52 | 0.57 |
| optimizer (Lee's actual spend) | 0.31 | 0.44 | 43 | 0.58 |
| migrate_only_optimal (Lee's actual spend) | 0.45 | 0.55 | 36 | 0.35 |
| **Lee MILP** | **0.51** | **0.45** | **0** | 0.51 |

Scale 2.0: optimizer 0.15, migrate-only 0.16, Lee MILP 0.36 (Lee's RHEY 0.24).

## How to read it

1. **Lee's plans are the only executable ones.** Our plans carry no timing, so
   they were translated with naive timing (migrate ends in quarter 16,
   hybridize in quarter 8). That ignores staffing, window, RTO and precedence
   limits, and the translated plans break 36-67 of them on average. Lee's plans
   break none. A pqcplan plan is therefore not a deployable schedule under his
   model, and the gap measures his constraints, not his optimiser.
2. **On our simulator his plan looks weak (0.51 against 0.45 for migrate-only
   at equal spend).** Our simulator applies each action with a fixed delay
   (migrate 4 years). His plan finishes some assets early and many late, and
   the simulator does not reward early or penalise late completion beyond that
   fixed delay. One explanation is a mismatch of time models, but **this is
   untested**: his real finish dates were not fed into the simulator. At equal
   spend his plan scores worse than migrate-only in 5 of 6 inventories at scale
   1.0 (mean difference 0.056, bootstrap 95% interval 0.014 to 0.101), so the
   data does not support calling his plan good or bad on our simulator.
3. **On his own metric the two are close at scale 1.0** (0.45 for his plan,
   0.42-0.45 for ours), even though ours ignore his constraints. His plan is
   clearly better at scale 2.0 (0.24 against 0.41), where ours leave the time
   dimension unused.
4. **What this does and does not show.** It supports the claim that pqcplan's
   extra actions matter on the same inventory under our model. It does not show
   that pqcplan beats Lee's planner: his model answers a different question
   (when, with which people, with which evidence), ours answers which
   mitigation per asset. The natural next step is the time-indexed model with
   our action menu (master record H5).

## Differences that matter

| | Lee | pqcplan |
|---|---|---|
| Actions | direct, hybrid-first | eight (defer, compensate, retain, retain+purge, hybridize, migrate, sig variants) |
| Time | 36 quarters, milestones | yearly cohorts, fixed action delays |
| Limits | quarterly budget, staff, window, RTO, deadlines, precedence, evidence | one total budget, vendor blocked or delayed |
| Vendor | readiness lag for signature trust on hybrid route | blocked, or +4 years |
| Exposure | RHEY with logistic arrival curve | expected cohort exposure; independent Monte Carlo for scoring |
| Solver | time-indexed MILP (HiGHS) | multiple-choice knapsack DP |

Assumptions in the mapping: role from `w_sig > w_conf`; weight `10 * (w_conf + w_sig)`;
complexity from the quintile of `cost_direct_ncu`; vendor-blocked when
`vendor_readiness_lag_q >= 4`; all assets use the default channel shares. A
different mapping could move the numbers.

## Review corrections (2026-12-27)

An independent review of this comparison found three weaknesses.

- **Budgets are not matched in the "same budget" rows.** Lee's plan spent 22-43%
  of full migration cost at scale 1.0, while our planners got his nominal budget
  share (42-89%). At scale 2.0 that share exceeds 100% of the cost of migrating
  everything. Only the rows at "Lee's actual spend" are a fair spend match, and
  the headline should be read from those.
- **Our plans scored on his metrics use invented timing** (migrate ends in
  quarter 16). Their RHEY, violation and deadline figures describe how far a
  static plan is from an executable schedule, not how good it would be if
  scheduled well.
- **Small sample.** Six inventories, no held-out generator. Paired bootstrap
  intervals at Lee's spend, simulator exposure, his plan minus ours: against
  migrate-only 0.056 (0.014 to 0.101) at scale 1.0 and 0.100 (0.064 to 0.132) at
  scale 2.0; against the optimizer 0.195 (0.147 to 0.240) and 0.173 (0.127 to
  0.215). These show our plans score lower exposure than his on our simulator;
  they do not show they are better schedules.
