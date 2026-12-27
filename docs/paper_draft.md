# Draft: Methods and Experiments (working text, not final)

> **Numbers in this file come from the model used before Phase 1 (all 30 cohorts counted, whole-asset effectiveness, benchmark v1) and are superseded.** The corrected results are in `docs/paper.md`, `docs/phase1_results.md` to `docs/phase3_results.md` and the regenerated `results/` files. The text is kept for the method description and history; do not cite its numbers.

Status: every number comes from `results/` and is on **synthetic** inventories with **assumed** parameters. Citations marked [verify] must be checked against `docs/literature.md` first. Replace assumptions with sourced values before submission.

## 3. Problem and model

We plan post-quantum mitigation for an inventory of cryptographic assets. Each asset has a role (key exchange or signature), a data lifetime, a harm weight, a migration complexity, a vendor-control flag and a retention floor. Exposure for key-exchange assets follows the harvest-now-decrypt-later argument [verify: Mosca]: traffic captured in year *s* is exposed if the data is still sensitive when a cryptographically relevant quantum computer arrives. An action takes effect after a delay, removes a share of exposure, and may shorten data lifetime (retention reduction) down to a floor. Signature assets are exposed only if unprotected at arrival. Expected exposure is averaged over three arrival scenarios (8, 15, 25 years; probabilities 0.25, 0.5, 0.25); the implied 25% chance within 10 years lies inside the 19% to 34% range of the Global Risk Institute 2024 survey [verify].

Actions: defer, compensate, retain, retain_purge, hybridize, migrate (and signature variants). Costs, effectiveness and delays are assumptions (Table A, `results/parameters.md`). The ML-KEM benchmark in this repository shows compute is tens of microseconds per handshake on a desktop CPU, so action costs represent integration, testing and coordination effort, not CPU time.

Vendor control is modelled two ways: *blocked* (vendor-dependent actions unavailable) and *delayed* (available after an extra delay, default 4 years). All results report both.

## 4. Planners

Ranking baselines migrate assets in order of a score (risk, lifetime, weight, benefit per cost); a Europol-style baseline orders by ordinal risk level then migration time; a cost-of-delay baseline orders by Smith's rule [verify]; `migrate_only_optimal` is the exact optimum when migration is the only action. The action-aware optimizer solves the one-action-per-asset budgeted problem exactly by dynamic programming (a multiple-choice knapsack). We do not reproduce any published tool; the Europol-style and cost-of-delay planners are inspired by the cited ideas only.

## 5. Experiments

Benchmark `pqcplan-bench-v1`: 20 synthetic inventories of 60 assets (generator `pqcplan-inventory-v1.0`), budgets of 10%, 25% and 50% of the cost of migrating everything, both vendor semantics. Metric: residual exposure as a share of doing nothing (lower is better).

**Main comparison (25% budget, 30% of assets vendor-affected).**

| Method | blocked | delayed |
|---|---:|---:|
| rank by risk | 0.589 | 0.586 |
| Europol-style | 0.584 | 0.583 |
| cost of delay | 0.581 | 0.564 |
| exact optimum, migrate only | 0.569 | 0.551 |
| action-aware optimizer | 0.276 | 0.252 |

**Findings (conditional on the assumptions).**
1. Ranking heuristics sit within about 0.02 of the best migrate-only plan. Most of the reduction comes from allowing hybridize and compensate, not from ordering or exact solving.
2. That advantage depends on how effective the non-migrate actions are: at one quarter of assumed effectiveness the optimizer (0.55) is close to migrate-only (0.57).
3. Retention reduction is chosen for under 0.1% of assets and changes results little, even when strengthened (Fig. retention). Combined actions (compensate or hybridize together with retention) lower exposure by about 2% relative (0.270 vs 0.276 blocked).
4. Vendor-blocked share raises residual exposure steadily; the delayed reading is milder than the blocked one (Fig. blocked share, Fig. vendor delay).
5. Funding cadence: with the same total budget, receiving 50% two years later raises residual exposure from 0.276 to 0.285 under the joint optimum but to 0.361 if each tranche is planned without foresight (blocked reading).
6. Arrival-date shifts of -5 to +10 years move results by only a few points, because long-lived records dominate.

Figures: `results/fig_*.png`. Reproduce everything with `python -m pqcplan.reproduce`.

## 6. Survey grounding

The 10-endpoint public TLS survey (9/10 TLS 1.3, 5/10 hybrid PQ key exchange, 2/10 accepting TLS 1.0/1.1) is context only: it covers public web endpoints, not internal hospital systems. Both AIIMS endpoints are reported: `www.aiims.edu` (primary, no TLS 1.3, legacy TLS accepted) and the exam portal `www.aiimsexams.ac.in` (supplementary, TLS 1.2 and 1.3, no legacy TLS). Hybrid detection on `aiims.edu` is moot without TLS 1.3.

## 7. Limitations

Synthetic inventories; assumed costs, effects and delays; independent assets (no dependencies or shared vendors); relative exposure index, not money or breach probability; exactness of the optimizer holds only inside the model. Evidence from Forescout [verify] suggests real medical-device populations lag in PQC support, which the vendor-blocked share represents but does not calibrate.

## 8. Open items for the author

Real or expert-elicited parameter values; dependency modelling [verify: Loebenberger et al.]; a proper literature search; registering the `hcbom:` prefix; validating on at least one real CBOM.
