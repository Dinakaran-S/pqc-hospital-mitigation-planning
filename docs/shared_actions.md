# Shared actions, the independent simulator and where ranking fails

> **Numbers in this file come from the model used before Phase 1 (all 30 cohorts counted, whole-asset effectiveness, benchmark v1) and are superseded.** The corrected results are in `docs/paper.md`, `docs/phase1_results.md` to `docs/phase3_results.md` and the regenerated `results/` files. The text is kept for the method description and history; do not cite its numbers.

This page covers the part of the master record's design that the first build lacked: gateways and segments that one purchase makes available to a whole group of assets, an evaluator that does not share code with the optimizer, and the experiments that ask when per-asset ranking stops being good enough. **Everything runs on synthetic inventories with assumed parameters.**

## Shared actions (`pqcplan/shared.py`)

A gateway or segment has a fixed cost paid once per group; every covered asset then gets a zero-marginal-cost option `via:<group>`. Defaults (assumptions, not quotes): gateway cost 40 units, effectiveness 0.9, delay 1 year; segment cost 15 units, effectiveness 0.4. A group buys at most one of them. Neither depends on the vendor, which is the point: a gateway can protect an asset that cannot migrate.

| Planner | What it does |
|---|---|
| `rank_risk` | ranks assets one at a time by risk, migrates while budget lasts |
| `migrate_only` | exact optimum with migration as the only action |
| `rank_risk_gateway` | stand-in for "ranking plus a gateway rule": walk assets by risk; if an asset cannot migrate, buy the gateway covering it. Never compares a gateway with other uses of the budget |
| `group_greedy` | repeatedly takes the best exposure removed per cost among single-asset upgrades and whole-group purchases, scoring a group by the benefit summed over all assets it covers |
| `shared_optimizer` | exact: per-group budget curves combined by min-plus convolution (groups must be disjoint) |

Tests reproduce the master record's two constructed examples: with one gateway of cost n covering n blocked assets (benefit 1 each) and n migratable assets (cost 1, benefit 2/n), a budget of n gives ranking a benefit of 2 and the shared-aware plan a benefit of n, so ranking regret is n - 2. Indivisibility (a cheap item with ratio 2 against a large item with ratio 1) makes ratio-greedy lose the large item. The exact solver is checked against brute force on a small instance.

## Independent harm simulator (`pqcplan/harm_sim.py`)

A Monte Carlo evaluator that imports nothing from the planning code (a test checks the imports). It differs from the planning model on purpose: continuous quantum-arrival draw (lognormal, median 15 years); four harvest channels (WAN, at-rest breach, LAN, backup) with per-category channel shares and random harvest events; channel-specific action effects (a gateway does nothing for stolen at-rest data); per-run perturbation of every action's effectiveness; random vendor patch dates. Plans are evaluated on common random draws and reported as relative exposure, CVaR at the 95th percentile and stability (share of runs within 5% of the best plan). All values are assumptions chosen to differ from the planner's, not measurements.

## Results (20 seeds, 60 assets, 30% vendor-blocked, "blocked" reading, 25% budget)

| Planner | Planner view: exposure vs do-nothing | Simulator view | Simulator CVaR95 |
|---|---:|---:|---:|
| rank_risk | 0.59 | 0.70 | 1602 |
| migrate_only | 0.57 | 0.67 | 1552 |
| rank_risk_gateway (fan-out 10) | 0.50 | 0.64 | 1488 |
| group_greedy (fan-out 10) | 0.26 | 0.41 | 1109 |
| shared_optimizer (fan-out 10) | 0.12 | 0.27 | 951 |

What the numbers do and do not say:

* Shared-aware planning beats ranking by a wide margin once a group has more than one asset (fan-out 5 or more). At fan-out 1 a shared action is just a per-asset action and the exact optimizer and greedy agree.
* The simulator reports less benefit than the planner (0.27 against 0.12) because it knows a gateway does not protect at-rest data. **The planner's number is optimistic. The ordering of methods is the same in the assumed world but not in every one:** in the breach-heavy world (`results/harvest_sensitivity.csv`) rank_risk_gateway (0.677) is slightly worse than migrate_only (0.674). This is the evidence for channel-aware exposure (hypothesis H4 in the record), on assumed channel tables.
* Group-aware greedy closes about 70% of the gap between ranking and the optimum at fan-out 5 to 20 (regret 0.10 to 0.15 against the optimum). It is not "almost optimal" here, unlike plain action-aware greedy on the base problem. Why was not investigated.
* **The gain depends on the assumed gateway.** `results/gateway_sensitivity.csv` varies fixed cost and effectiveness at fan-out 10: at the default (cost 40, effectiveness 0.9) shared actions add 0.16 of do-nothing exposure on top of the action-aware plan without them; at cost 160 they add 0.05; at cost 320 or effectiveness 0.3 they add nothing. A real gateway quote and a real effectiveness estimate are the missing inputs.
* **The result is weaker in a breach-heavy world.** Public breach statistics (`docs/evidence_check.md`) say stolen server data dominates healthcare incidents, and a gateway does not protect that channel. Re-scoring the plans with at-rest harvest probability 0.30 instead of 0.10 shrinks the lead of the shared-aware plan over migrate-only from 0.39 to 0.16 (`results/harvest_sensitivity.csv`). It still wins, but the assumed-world gap is an upper estimate.
* The regime map (`results/regime_map.csv`) shows ranking regret of 0.32 to 0.49 across every fan-out and blocked share tried. **We did not find the corner of the map where ranking is good enough**, because the base menu already has non-migrate actions that ranking cannot use. A cleaner "ranking is fine" corner needs a migrate-only menu with no shared actions; the record's expectation (regret near zero there) is untested.

## Regret decomposition (`results/lattice.csv`)

Eight configurations of three features: action menu (migrate-only versus full), shared actions (off or on), vendor awareness (the planner knows which assets are blocked, or assumes none are). Exact optimum for each, scored in the true model. Mean relative exposure: all features off 0.64, all on 0.12. Shapley attribution of the 0.51 gain: shared actions 0.34, richer menu 0.13, vendor awareness 0.05. Shared actions dominate here because the assumed gateway is cheap and effective (see above).

## Not built yet

* A time-indexed model with a bridge (gateway now, migrate when the vendor patch arrives, retire the gateway), hypothesis H5. `extended.py` has only a two-tranche budget split.
* A faithful PQC Planner reimplementation (Eq. 1 to 7) and a faithful QARS baseline; both need the papers. See `notes/pqc_planner.md` and `notes/qars.md`.
* Real CBOM inventories of open-source healthcare software (work package WP1), and expert-elicited parameters (WP7; kit in `elicitation/`).
* A proof that ratio-greedy is near-optimal in the no-shared, no-vendor corner (marked [PROPOSED] in the record).

**What "independent" means here.** The simulator imports no planner code and draws continuous arrival times, random vendor patch dates, perturbed effects and a channel mix. It does *not* draw its own action parameters: delays, the retention factor and the 0.5/0.9/1.0 effectiveness values are copied from the planner's tables, and the 30 cohorts and weights are shared. So it checks the channel structure and the timing noise, not the action assumptions. A run with effectiveness and delays drawn from wide priors is still missing.

**The rank_risk_gateway baseline** is a rule we wrote (it never compares a gateway with other uses of budget). It shows what ignoring groups costs; it is not a published method.
