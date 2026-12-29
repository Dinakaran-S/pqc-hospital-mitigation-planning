# Table of assumptions

Every number below is an assumption of this project unless the "Source" column says otherwise. None has been measured at a hospital or elicited from an expert. "Swept" says where the paper varies it. Code constants are in `hospmit/model.py`, `hospmit/shared.py`, `hospmit/inventory.py`, `hospmit/harm_sim.py`.

## A. Threat and exposure model

| # | Assumption | Value | Source | Swept where |
|---|---|---|---|---|
| A1 | Key-exchange data arrives as 30 yearly cohorts | 30 | assumption | Phase 1 horizon sweep (no effect at 30 or more in the main window) |
| A2 | Only traffic recorded before quantum arrival can be harvested ("before_arrival") | main | modelling choice | Phase 1: "all 30 years" shown as a sensitivity |
| A3 | Exposure splits into an in-transit part and an at-rest part by category | table C | assumption | Phase 2 `transit_scale` |
| A4 | Each action protects only the channel it acts on (compensate, hybridize: in transit; migrate: both; retention: at rest only) | see `docs/controls.md` | modelling choice | Phase 1 "whole-asset" comparison |
| A5 | Arrival years and probabilities, `central-v1` | 8/15/25 years, 0.25/0.5/0.25 | assumption; consistent with the 2019 survey range (12-27% within 10 years, read) | `gri2025-v1`, `short-v1`, shift -5 to +10 |
| A6 | `gri2025-v1` | 8/15/25 years, 0.38/0.27/0.35 | calibrated to a 28-49% 10-year range reported second-hand (2025 report not read) | scenario sets |
| A7 | Signature exposure = weight x 5 years x (1 - effectiveness) if the action is in effect before arrival | 5 | assumption | Phase 1, Phase 2 `sig_weight` |
| A8 | Exposure is an index, not a probability of breach or a cost in money | n/a | modelling choice | none |
| A9 | Assets are independent (no dependencies, no precedence) | n/a | modelling choice | none |
| A10 | The quantum-arrival date is the same for every asset and attacker | n/a | modelling choice | none |

## B. Actions (cost factor x 10 x complexity, minimum 1)

| Action | Cost factor | Effectiveness | Delay (years) | Needs vendor | Other | Swept |
|---|---|---|---|---|---|---|
| defer | 0 | 0 | none | no | | |
| compensate | 0.15 | 0.5 (in transit) | 1 | no | | Phase 1 and 2 |
| retain | 0.10 | 0 | 1 | no | lifetime x 0.5 at rest, down to the retention floor | retention factor in Phase 2 |
| retain_purge | 0.25 | 0 | 2 | no | retroactive purge | |
| hybridize | 0.40 | 0.9 (in transit) | 2 | yes | | Phase 1 and 2 |
| migrate | 1.00 | 1.0 (both channels) | 4 | yes | | |
| compensate_sig | 0.20 | 0.3 | 1 | no | signature assets | |
| migrate_sig | 1.00 | 1.0 | 5 | yes | signature assets | |
| gateway (shared) | fixed 40 | 0.9 | 1 | no | one per group | Phase 2 shared draws |
| segment (shared) | fixed 15 | 0.4 (both channels) | 1 | no | one per group | Phase 2 shared draws |

Source for all rows: assumption. The ML-KEM benchmark in this repository shows that compute cost per handshake is tens to hundreds of microseconds on a desktop CPU, so these costs stand for labour, testing and coordination and are not derived from it.

## C. Synthetic hospital inventory (generator `hospmit-inventory-v1.0`)

| Category | Role | Share | Data life (y) | Weight | Complexity | Vendor propensity | Retention floor (y) | In-transit share |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| ehr_core | kex | 0.08 | 30 | 10.0 | 6 | 0.8 | 10 | 0.40 |
| patient_portal | kex | 0.08 | 10 | 4.0 | 3 | 0.4 | 6 | 0.70 |
| pacs_archive | kex | 0.08 | 25 | 6.0 | 5 | 1.5 | 10 | 0.25 |
| imaging_modality | kex | 0.12 | 25 | 3.0 | 4 | 2.5 | 10 | 0.85 |
| bedside_device | kex | 0.12 | 8 | 1.5 | 4 | 3.0 | 2 | 0.90 |
| lab_interface | kex | 0.10 | 20 | 3.0 | 3 | 1.2 | 7 | 0.75 |
| health_exchange | kex | 0.06 | 30 | 6.0 | 4 | 1.0 | 10 | 0.80 |
| remote_access_vpn | kex | 0.06 | 15 | 5.0 | 3 | 0.8 | 1 | 0.90 |
| backup_replica | kex | 0.08 | 30 | 6.0 | 3 | 0.6 | 10 | 0.10 |
| billing_payments | kex | 0.06 | 7 | 3.0 | 3 | 0.8 | 7 | 0.65 |
| firmware_signing | sig | 0.06 | 15 | 4.0 | 5 | 2.0 | 0 | n/a |
| internal_pki | sig | 0.06 | 10 | 6.0 | 4 | 0.3 | 0 | n/a |
| identity_provider | sig | 0.04 | 10 | 5.0 | 3 | 0.5 | 0 | n/a |

Per-asset noise: lifetime x U(0.7, 1.3), weight x lognormal(0, 0.4), complexity +/-1. Vendor propensity ranks assets; the benchmark fixes the vendor-affected share (default 30%). Source: assumption. Retention floors are not legal values.

## D. Vendor control

| Assumption | Value | Swept |
|---|---|---|
| Two readings reported with equal weight: blocked, delayed | n/a | both always reported |
| Extra delay under "delayed" | 4 years | 0 to 8 |
| Vendor-affected share of assets | 30% | 0 to higher in sweeps |

## E. Benchmark and evaluation

| Assumption | Value |
|---|---|
| Inventory size, seeds | 60 assets, 20 seeds |
| Budgets | 10%, 25%, 50% of the cost of migrating everything |
| Shared groups | zones of about 10 assets in the Phase 2 failure experiment; swept in the fan-out analysis |
| "Material" lead threshold | 0.02 (a convention fixed before Phase 2; 0 and 0.05 also reported) |
| Independent harm simulator | shares action delays, retention factor, effectiveness values and the transit-share assumption with the planner; it differs in channel structure and timing noise only |
| Confidence intervals | bootstrap over inventories (seeds) only; they do not include uncertainty about any assumption above |

## F. Baseline mappings (our adaptations)

| Baseline | What is ours |
|---|---|
| `europol_scored`, `aivd_handbook` | mapping of asset fields to the source's factors |
| `shaw_cod` / `cost_of_delay` | inputs for the formula; formulas partly read, not reproduced in full |
| `qars` | QARS-inspired ranking, not a reproduction (formulas not copied) |
| `+menu_density`, `+menu_best` | our menu adaptations of each ranking baseline (Phase 3) |
