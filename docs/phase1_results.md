# Phase 1: model correctness (synthetic, conditional on assumed parameters)

Reproduce with `python scripts/run_phase1.py` (about 20 seconds). Files:
`results/phase1_*.csv`. Nothing was tuned: each change was made because the
earlier model credited something wrongly, and every result is reported.

## What changed in the model

1. **Harvest window.** Main: only traffic recorded before the quantum computer
   arrives can be harvested (cohort c counts only if c < arrival). Sensitivity:
   all 30 yearly cohorts count, as before. Switch `ModelOptions.harvest_window`
   in `model.py`, `window` in `harm_sim.py`, and a selector in the explorer.
2. **In transit and at rest are separated.** An asset's exposure is split by its
   category's in-transit share. Each action is credited only for the part it can
   protect; retention shortens only stored data. Switch
   `ModelOptions.channel_aware`.
3. **Controls defined** in `docs/controls.md`, including what each cannot protect.
4. **Horizon** is now a parameter in the model and the simulator.

The old behaviour is `LEGACY_OPTIONS` (all years, whole-asset effectiveness). A
test checks it reproduces the earlier published headline (optimizer 0.2759).

## Result 1: the lead is much smaller once actions are only credited for what they protect

Mean exposure relative to doing nothing; 25% budget, 30% vendor-blocked, 20
seeds, vendor "blocked" reading (the "delayed" reading is in the CSV and is
similar).

| Configuration | Optimizer | Migrate-only | Rank by risk | Lead over migrate-only |
|---|---|---|---|---|
| Main: before arrival, separated | 0.518 | 0.627 | 0.645 | **0.108** |
| Before arrival, whole-asset effectiveness | 0.325 | 0.627 | 0.645 | 0.302 |
| All 30 years, separated | 0.471 | 0.569 | 0.589 | 0.098 |
| Legacy: all 30 years, whole-asset | 0.276 | 0.569 | 0.589 | 0.293 |

**Negative result for the earlier headline.** The earlier "0.28 against 0.57 to
0.69" was produced mostly by crediting compensating controls and hybrid key
exchange with protecting stored data they cannot protect. With separation the
lead over the best migrate-only plan falls from about 0.29 to about 0.11. The
harvest window itself matters little (0.108 against 0.098 with separation on).
Any README or document that quotes 0.28 refers to the legacy configuration.

## Result 2: break-even with separation (the central claim)

Lead over the best migrate-only plan as non-migration actions are scaled
(blocked reading, same cell).

| Effectiveness of non-migration actions | Main | Legacy |
|---|---|---|
| 0.25 times | 0.002 | 0.019 |
| 0.50 times | 0.015 | 0.046 |
| 0.75 times | 0.048 | 0.137 |
| 1.00 times | 0.108 | 0.293 |

In the main configuration the lead stays positive but is small below the
assumed effectiveness and is 0.002 at a quarter of it. No confidence interval
has been computed, so "approaches zero" is the most this table supports.
Intervals and a global sensitivity analysis are Phase 2.

## Result 3: horizon

`results/phase1_horizon.csv`. In the main window the planner's numbers are
identical for horizons of 30, 40 and 60 years (0.518 and 0.627), as they must
be, because the latest arrival scenario is 25 years: later cohorts are never
harvested. Horizons of 10 and 20 years shift the lead to 0.131 and 0.112. In the
all-years sensitivity the horizon matters more (lead 0.127 at 10, 0.098 at 30,
0.096 at 60). The independent simulator's lead is stable at 0.18 to 0.19.

## Result 4: cost rounding and signature weight

Cost units ten times finer (rounding error ten times smaller): optimizer 0.519
against 0.518, lead 0.108 against 0.108. **Cost rounding is not a material
sensitivity here.** Varying how much signature assets count (SIG_EQUIVALENT_YEARS
0, 1, 5, 20): optimizer 0.480, 0.490, 0.518, 0.508 and lead 0.116, 0.114, 0.108,
0.094. Signature scoring moves the optimizer by under 0.04 and the lead by under
0.025.

## Result 5: credit audit

`results/phase1_credit_audit.csv`. With a perfect, instant action: compensate
and hybridize remove at most 56% of key-exchange exposure with separation (the
average in-transit share), against 100% before; migrate removes 100%.

## Cautions

- The main window excludes exposure of traffic recorded after arrival, such as
  live decryption of unprotected traffic. That is a different threat from
  harvest-now-decrypt-later; the all-years rows include it.
- The planner and the simulator share the in-transit shares and several action
  parameters, so agreement between them is weak evidence.
- Regenerated results are **not** yet committed for the older tables
  (`benchmark_scores.csv`, sweeps, README numbers): they still show the legacy
  configuration. `python -m hospmit.reproduce` now regenerates them with the new
  defaults. Phase 4 and 5 will bring every document in line.
- Segment effectiveness differs between model (0.4 for both parts) and
  simulator (0.7 LAN, 0.3 stored); not changed, to be examined in Phase 2.
