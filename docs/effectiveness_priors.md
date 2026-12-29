# Does the lead survive uncertain action parameters?

> **Numbers in this file come from the model used before Phase 1 (all 30 cohorts counted, whole-asset effectiveness, benchmark v1) and are superseded.** The corrected results are in `docs/paper.md`, `docs/phase1_results.md` to `docs/phase3_results.md` and the regenerated `results/` files. The text is kept for the method description and history; do not cite its numbers.

`hospmit/priors.py`, reproduced by `scripts/run_priors.py` and
`scripts/run_priors_robust.py`. Results: `results/effectiveness_priors_summary.csv`
and `results/effectiveness_priors_robust.csv`.

Plans are chosen with the assumed action table, then judged in worlds where the
effectiveness of every non-migration action is multiplied by a draw from a
prior (capped at 1; migration is left alone) and every delay by a lognormal
factor (sigma 0.3). 8 inventories x 60 worlds per vendor reading, 25% budget,
30% vendor-blocked. Exposure is the model's expected exposure relative to doing
nothing, not the independent simulator. **The priors are our assumption, not
elicited values.**

## Plans chosen under the assumed table

| Prior on effectiveness | Optimizer plan | Migrate-only plan | Best possible plan in each world | Optimizer plan beats migrate-only in |
|---|---|---|---|---|
| optimistic, 0.8-1.2x | 0.29 | 0.59 | 0.29 | 100% of worlds |
| wide, 0.3-1.2x | 0.46 | 0.59 | 0.40 | 74% of worlds |
| pessimistic, 0.1-0.8x | 0.67 | 0.59 | 0.52 | 28% of worlds |

(Blocked reading shown; the delayed reading is in the CSV and has the same shape.)

## A plan chosen under the prior (sample average over 40 worlds)

| Evaluated under | Assumed-table plan | Robust plan | Migrate-only |
|---|---|---|---|
| optimistic | 0.297 | 0.320 | 0.586 |
| wide | 0.471 | 0.451 | 0.586 |
| pessimistic | 0.680 | 0.608 | 0.586 |

## Reading it

1. **The headline is conditional on effectiveness, and now with a number.** If
   the non-migration actions work as assumed or somewhat worse, the optimizer's
   plan keeps a large lead. If they work at roughly half the assumed level or
   less (the pessimistic prior averages 0.45x), the plan chosen under the
   assumed table does worse than migrate-only.
2. **The assumed-table plan is fragile; the menu is not.** Even in the
   pessimistic worlds the best plan for each world (0.52) beats migrate-only
   (0.59). The loss comes from choosing with the wrong numbers.
3. **Planning under the prior helps where it matters and costs a little
   where it does not.** It cuts exposure from 0.68 to 0.61 under the
   pessimistic prior and from 0.47 to 0.45 under the wide one, and gives up
   0.02 under the optimistic one. It does not rescue the pessimistic case:
   0.61 is still above migrate-only at 0.59.
4. **What this means for the paper.** Report the lead as a function of
   effectiveness (with this table), and treat measured or elicited
   effectiveness of compensating controls as the main missing input.
