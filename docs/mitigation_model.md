# Exposure and Mitigation-Action Model (pqcplan v0.4)

All inventories are **synthetic** and all parameters are **assumptions** unless `results/parameters.md` (generated from `pqcplan/provenance.py`) says a source was checked. No claim here is a finding about real hospitals.

## Assets and exposure

Each asset has a role (`kex` or `sig`), a data lifetime `L`, a harm weight `w`, a complexity `c` (the benchmark generator produces 2 to 7), a `vendor_blocked` flag and a retention floor.

**Main configuration (default since v0.4; `ModelOptions` in `model.py`).** A `kex` asset has 30 yearly data cohorts. For a quantum-arrival year `Y`, cohort `s` is harvested only if `s < Y` (traffic recorded before arrival) and is exposed if `s + L_eff > Y`. The asset's exposure is split by a category-specific in-transit share (assumption, `TRANSIT_SHARE`): compensate and hybridize protect the in-transit part, migrate protects both parts, retention shortens only the at-rest lifetime. An action in effect from year `d` acts only on cohorts `s >= d`. A `sig` asset has exposure `w * 5 * (1 if d > Y else 1 - e)`. Expected exposure is the probability-weighted sum over arrival scenarios.

Sensitivity options: `harvest_window="all"` (all 30 cohorts count) and `channel_aware=False` (one effectiveness per asset). `LEGACY_OPTIONS` (both) reproduces the pre-v0.4 numbers (optimizer 0.2759); those numbers overstated the lead over migrate-only (0.29 against 0.108 now) and are not used any more. See `docs/phase1_results.md` and `docs/controls.md`.

## Actions (all assumed)

| Action | Roles | Cost (share of full migration) | Effect | Delay (yr) | Vendor-dependent |
|---|---|---:|---|---:|---|
| defer | all | 0 | none | never | no |
| compensate | kex | 0.15 | removes 50% | 1 | no |
| retain | kex | 0.10 | lifetime x0.5 for future data, floor respected | 1 | no |
| retain_purge | kex | 0.25 | lifetime x0.5 including existing data | 2 | no |
| hybridize | kex | 0.40 | removes 90% | 2 | yes |
| migrate | kex | 1.00 | removes 100% | 4 | yes |
| compensate_sig | sig | 0.20 | removes 30% | 1 | no |
| migrate_sig | sig | 1.00 | removes 100% | 5 | yes |

Add an action in one line with `pqcplan.register_action(Action(...))`.

## Vendor-blocked semantics (a parameter, both variants are run)

`VendorPolicy("blocked")`: vendor-dependent actions are unavailable on blocked assets. `VendorPolicy("delayed", delay_years=4)`: they are available but take effect `delay_years` later. With delay 0 the two coincide with "not blocked". Which one is right for a given hospital is the author's call.

## Reading the results

Run `python -m pqcplan.reproduce` and see `results/`. Main configuration, budget 25% of full-migration cost, 30% of assets vendor-affected, 20 synthetic inventories of 60 assets, residual exposure as a share of doing nothing (synthetic data, assumed parameters; `results/phase4_main_table.csv` has bootstrap intervals over inventories):

| Method | blocked | delayed |
|---|---:|---:|
| rank by risk (migrate only) | 0.645 | 0.655 |
| Europol-style | 0.638 | 0.649 |
| cost of delay (Smith) | 0.635 | 0.631 |
| exact optimum, migrate only | 0.627 | 0.621 |
| action-aware greedy | 0.519 | 0.518 |
| action-aware optimizer (exact) | 0.518 | 0.517 |

What this does and does not show:

- The optimizer's lead over the best migrate-only plan is 0.108 (blocked) and 0.104 (delayed). Over the whole benchmark grid (3 budgets, both vendor readings) the mean is optimizer 0.528, migrate-only 0.621, ranking baselines 0.62 to 0.72.
- Most of the lead over ranking baselines is the action menu. Giving baselines the same menu (our adaptation, `docs/phase3_results.md`) closes 20 to 68% of their gap; the best adapted baseline stays 0.035 behind the optimizer.
- The lead depends on assumed effectiveness: it is 0.028 at half the assumed effectiveness and 0.016 at a quarter (`results/breakeven.csv`). Over 2,000 joint random draws of the inputs it is at least 0.02 in 73% of draws (`docs/phase2_results.md`).
- Retention reduction is chosen for very few assets and adds little (0.518 with it, 0.527 without). Our retention floors leave little room; this is a property of the generator, not an empirical finding.
- Exact solving adds about 0.0007 over the greedy action-aware rule: it is a certificate, not a gain.

## Model v2 extensions (`pqcplan/extended.py`, outside benchmark v2)

- **Combined actions** (`compensate_retain`, `hybridize_retain`, costs additive, assumed) are available through `extended_actions()` and are not registered by default, so benchmark scores stay comparable. Effect: 0.504 against 0.518 (blocked) at the default setting (`results/action_sets.csv`).
- **Phased budgets**: money arrives in tranches (default: part now, rest in 2 years); an action funded later starts later. `solve_phased` is exact; `myopic_phased_plan` plans each tranche without foresight as a comparison. Run by `python -m pqcplan.reproduce` into `results/funding_split.csv`.

## Limits

Actions are independent per asset; no dependencies or shared vendors; phased budgets cover two tranches in the experiments. Exposure is a relative index, not money or probability of breach.

## Arrival-set sensitivity (`scenario_sets.csv`)

`gri2025-v1` (arrival 8/15/25 years, probabilities 0.38/0.27/0.35) is calibrated to a 28% to 49% ten-year range reported second-hand for the 2025 expert survey (**unverified**, the report was not read). Optimizer at 25% budget, 30% blocked: 0.514 against 0.518 for `central-v1`. `short-v1` puts arrival at 5, 7 and 9 years: optimizer 0.634, migrate-only 0.763, cost of delay 0.765, risk ranking 0.796 (blocked). It is an assumed stress case, not a forecast.

## How robust is the headline result?

Synthetic data, assumed parameters, 25% budget, 20 seeds, main configuration.

- **Which actions matter (exact optimum with one action removed).** Blocked / delayed: all actions 0.518 / 0.517; without compensate 0.557 / 0.540; without hybridize 0.540 / 0.538; without retention 0.527 / 0.526; migrate only 0.627 / 0.621.
- **How good must those actions be?** `results/breakeven.csv`, blocked: lead over migrate-only 0.108 at the assumed effectiveness, 0.056 at 75%, 0.028 at 50%, 0.016 at 25%, and still 0.015 at zero scale. We have not traced the source of that residual lead; a likely cause is retention, whose effect is a lifetime factor and is not reduced by the effectiveness scale, so the lead at low scales is partly not about compensate or hybridize. The decline is gradual, with no sharp threshold (`docs/phase2_results.md`).
- **Phased budgets** (`funding_split.csv`, blocked): with 50% available now, the planned two-tranche optimum is 0.538 and the plan without foresight is 0.580.
- **Paired intervals** (`paired_stats.csv`) report the size of each gap, for example 0.108 (95% bootstrap 0.101 to 0.116) against migrate-only. They are not evidence of "wins": the optimizer is exact on the model it is scored on and cannot lose there. The bootstrap covers inventory sampling only.

## How to read the headline

- The ranking baselines can only migrate, and on vendor-blocked assets they can do nothing, so the comparison measures mostly the **menu**. `greedy_action` is the like-for-like heuristic and lands within 0.001 of the exact optimizer.
- Menu-adapted baselines (`+menu_density`, `+menu_best`) are our adaptations, not the published methods.
- The independent simulator shares action delays, retention factor, effectiveness values and the transit-share assumption with the planner.
- Action costs are `max(1, round(10 * complexity * cost_factor))`, so low-complexity assets see distorted ratios; changing the scale is not material (`results/phase1_cost_rounding.csv`).
- Every parameter is an assumption: `docs/assumptions.md`.
