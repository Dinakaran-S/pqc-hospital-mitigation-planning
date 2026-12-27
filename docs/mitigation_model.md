# Exposure and Mitigation-Action Model (pqcplan v0.2)

All inventories are **synthetic** and all parameters are **assumptions** unless `results/parameters.md` (generated from `pqcplan/provenance.py`) says a source was checked. No claim here is a finding about real hospitals.

## Assets and exposure

Each asset has a role (`kex` or `sig`), a data lifetime `L`, a harm weight `w`, a complexity `c`, a `vendor_blocked` flag and a retention floor.

For a quantum-arrival year `Y` and a `kex` asset, traffic harvested in year `s` (s = 0..29) is exposed if `s + L_eff > Y`. An action in effect from year `d` multiplies exposure of cohorts `s >= d` by `1 - e` and can shorten the lifetime to `max(floor, L * lifetime_factor)` (for future cohorts, or all cohorts when `retroactive`). A `sig` asset has exposure `w * 5 * (1 if d > Y else 1 - e)`. Expected exposure is the probability-weighted sum over scenarios.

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

Run `python -m pqcplan.reproduce` and see `results/`. At the default setting (budget 25% of full-migration cost, 30% of assets vendor-affected, 20 synthetic inventories of 60 assets), residual exposure as a share of doing nothing:

| Method | blocked | delayed |
|---|---:|---:|
| rank by risk (migrate only) | 0.589 | 0.586 |
| Europol-style | 0.584 | 0.583 |
| cost of delay (Smith) | 0.581 | 0.564 |
| exact optimum, migrate only | 0.569 | 0.551 |
| action-aware greedy | 0.276 | 0.253 |
| action-aware optimizer (exact) | 0.276 | 0.252 |

What this does and does not show:

- The ranking heuristics are within about 0.02 of the best possible migrate-only plan. Almost all of the gain comes from allowing other actions (hybridize, compensate), not from better ordering or exact solving.
- That gain depends on the assumed effectiveness of those actions. When their effectiveness is scaled to 0.25, the optimizer (0.55) is barely better than the migrate-only optimum (0.57).
- Retention reduction is chosen for under 0.1% of assets by default and adds almost nothing even when made much stronger. Under these assumptions long-lived data stays exposed in most scenarios after halving, and compensating controls are cheaper per unit of exposure removed. This could change with different floors, lifetimes or a combined action; it is reported as is.
- Shifting arrival dates by -5 to +10 years changes relative exposure only a few points, because long-lived records dominate.
- The optimizer is exact for this model, so it cannot lose to a baseline here. The size of each gap is the result.

## Model v2 extensions (`pqcplan/extended.py`, outside benchmark v1)

- **Combined actions** (`compensate_retain`, `hybridize_retain`, costs additive, assumed) are available through `extended_actions()` and are not registered by default, so v1 scores stay comparable. Effect: about 2% relative reduction in exposure at the default setting.
- **Phased budgets**: money arrives in tranches (default: part now, rest in 2 years); an action funded later starts later. `solve_phased` is exact; `myopic_phased_plan` plans each tranche without foresight as a comparison. Run by `python -m pqcplan.reproduce` into `results/funding_split.csv`.

## Limits

Actions are independent per asset; no dependencies or shared vendors; phased budgets cover two tranches in the experiments. Exposure is a relative index, not money or probability of breach.

## Short-horizon arrival sensitivity (`scenario_sets.csv`)

`gri2025-v1` (arrival 8/15/25 years, probabilities 0.38/0.27/0.35) is calibrated to the 28% to 49% ten-year range reported for the 2025 expert survey; the optimizer's 25%-budget, 30%-blocked exposure is 0.2761 against 0.2759 for `central-v1`, so the choice of central set does not drive the result. `short-v1` sets quantum arrival at 5, 7 and 9 years (probabilities .25/.5/.25). It is an assumed stress case, not a forecast; the central set stays `central-v1`. At 25% budget and 30% vendor-affected assets the optimizer's residual exposure moves from 0.276 to 0.284 (blocked) and from 0.252 to 0.266 (delayed). Baseline ranking is unchanged, and `cost_of_delay` loses most (0.581 to 0.644 blocked). Synthetic data, assumed parameters. Full table: `results/scenario_sets.csv`.

## How robust is the headline result? (`ablation.csv`, `breakeven.csv`, `paired_stats.csv`)

Synthetic data, assumed parameters, 25% budget, 20 seeds.

- **Which actions matter (exact optimum with one action removed).** Blocked / delayed: all actions 0.276 / 0.252; without compensate 0.358 / 0.264; without hybridize 0.392 / 0.390; without retention 0.276 / 0.252; migrate only 0.569 / 0.551. Hybridize and compensate carry the result; retention adds nothing at full assumed effectiveness.
- **How good must those actions be?** The optimizer's advantage over the best migrate-only plan is 0.29 (blocked) at the assumed effectiveness, but only 0.14 at 75% of it, 0.05 at 50%, and under 0.03 at 35% or less. The lead is large only if compensating and hybrid measures work close to as assumed. That is the single most important thing to measure with real or elicited data.
- **Paired intervals.** The intervals report the size of the gap to the optimizer (for example 0.29, 95% bootstrap 0.29 to 0.30, for migrate-only in the earlier legacy configuration; Phase 1 reduces this to about 0.11). They are not evidence for the method: the optimizer is exact on the model it is scored on, so it cannot lose, and a win count would only restate that. Against the greedy action-aware rule the difference is 0.0003 to 0.0007: exact solving is a certificate, not a gain.

## How to read the headline (added after independent review)

- The ranking baselines can only migrate, and on vendor-blocked assets they can do nothing. The comparison therefore measures mostly the **menu**. The closest like-for-like baseline is `greedy_action` (rank by gain per cost over the full menu), which lands within 0.001 of the exact optimizer, so exact solving adds almost nothing beyond the menu.
- The optimizer is exact on the model it is scored on, so wins against heuristics in `paired_stats.csv` (20 of 20) are expected and are not independent evidence. Treat them as a check that the code works.
- The lead depends on assumed effectiveness: `breakeven.csv` shows it falls from 0.29 to 0.05 at half the assumed effectiveness. Compensating controls (assumed to remove 50% of exposure at 15% of the cost) carry most of it (`ablation.csv`: 0.276 rises to 0.358 without them).
- "Retention rarely helps" is a property of the generator: retention floors in `inventory.py` leave little room to shorten lifetimes. It is not an empirical finding.
- Action costs are `round(10 * complexity * cost_factor)`, so low-complexity assets see distorted ratios (compensate costs 2, 3, 4, 6 for complexity 1 to 4, against 1.5, 3, 4.5, 6). Changing the scale would shift all results slightly; it has not been changed so that published numbers stay reproducible.
