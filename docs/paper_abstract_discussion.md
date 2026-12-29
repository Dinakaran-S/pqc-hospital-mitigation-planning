# Draft: Abstract, Discussion and Conclusion (working text, not final)

> **Numbers in this file come from the model used before Phase 1 (all 30 cohorts counted, whole-asset effectiveness, benchmark v1) and are superseded.** The corrected results are in `docs/paper.md`, `docs/phase1_results.md` to `docs/phase3_results.md` and the regenerated `results/` files. The text is kept for the method description and history; do not cite its numbers.

Status: first draft. Numbers come from `results/` (synthetic inventories, assumed parameters, 20 seeds of 60 assets, benchmark `hospmit-bench-v1`). Items marked **[verify]** need checking against `docs/literature.md`. No novelty claim is made.

## Abstract (about 200 words)

Hospitals hold data that stays sensitive for decades and depend on vendor-controlled systems that cannot be migrated to post-quantum cryptography on the hospital's schedule. Existing migration guidance mostly scores and ranks assets, or schedules migration routes, and treats migration as the only action. We formulate post-quantum mitigation as an action-selection problem under a budget: for each cryptographic asset, choose among doing nothing, adding a compensating control, shortening data retention, deploying a hybrid scheme, or migrating, to minimise expected harvest-now-decrypt-later exposure, with vendor-controlled assets either blocked from vendor-dependent actions or delayed. We give an exact multiple-choice knapsack optimizer, a set of ranking baselines including implementations of published scoring schemes, a healthcare property set for CycloneDX CBOM, and an open, seeded benchmark released as a pluggable Python package. On synthetic hospital inventories with assumed parameters, the action-aware plan leaves about 0.28 of the do-nothing exposure at a 25% budget, against 0.57 to 0.69 for ranking and migrate-only plans. The advantage comes mainly from non-migration actions rather than from exact optimisation, and it shrinks if those actions are much less effective than assumed. We state every parameter's provenance and release all code, data generators and results.

## Discussion

### What the results do and do not show

On the benchmark, ranking assets by any of the scores we implemented (risk, lifetime, weight, benefit per cost, Mosca margin, and the Europol and AIVD scoring schemes under our field mappings) sits within a narrow band of each other, and close to the best possible migrate-only plan. The large step comes from adding actions other than migration. That is the main finding, and it is conditional: at one quarter of the assumed effectiveness of compensating controls and hybrid schemes, the optimizer's lead over the migrate-only optimum nearly disappears. The result therefore says "if such controls work roughly as assumed, a plan that can use them is much better", and not "such controls work".

Removing one action at a time shows which ones carry the result: dropping hybridization raises residual exposure from 0.276 to 0.392 and dropping compensating controls to 0.358 (blocked vendors, 25% budget), while dropping retention changes nothing. The lead is also fragile in a specific way. Measured against the best possible migrate-only plan, the optimizer's advantage is 0.29 at the assumed effectiveness, 0.14 at 75% of it, 0.05 at 50% and under 0.03 at 35% or less. A reviewer should read the headline result as "if compensating and hybrid measures work close to as assumed", and the most valuable data to collect is how well they work. The optimizer is exact on the model it is scored on, so it cannot lose to a baseline there; the paired intervals report the size of the gap, not evidence for the method. (Wins and losses against baselines are not reported as evidence.)

Exact optimisation adds almost nothing over a greedy action-aware rule on this benchmark (0.322 against 0.323 mean relative exposure). We report it because it provides a certificate of optimality inside the model and a reference for other planners, not because the margin is large.

Quantum arrival uncertainty matters less than one might expect. Shifting all arrival years by -5 to +10 moves results by a few points, and a short-horizon stress set (arrival in 5, 7 or 9 years) moves the optimizer from 0.276 to 0.284 (blocked vendors). Long-lived records dominate exposure whatever the date within the plausible range. Planners that rank by cost of delay degrade the most under the short set.

### Vendor control

We model vendor-controlled assets in two readings, because the right one depends on contracts and vendor roadmaps that we do not have. Under "blocked", vendor-dependent actions are unavailable, and the optimizer leans on compensating controls and retention. Under "delayed", they become available after extra years, and results are somewhat better (0.252 against 0.276 at a 25% budget). Reporting both avoids committing to one reading, and the share of vendor-controlled assets is the parameter an operator can most easily estimate from an inventory.

### Retention

Reducing retention was a design hypothesis from the data-lifecycle literature **[verify: Panda et al.]**. In our experiments it is chosen for under 0.1% of assets and changes results little, even when strengthened. A likely reason is that hospital retention floors (clinical and legal minimum periods) leave little room; our floors are assumptions, not legal values. We report the negative result rather than tune it away.

### Phasing the budget

When the same total budget arrives in two tranches, a plan that anticipates the second tranche loses little (0.285 against 0.276), while a plan that spends each tranche without foresight loses a lot (0.361). The practical reading is that a hospital should plan the whole programme even when funding is released in stages.

### Threats to validity

1. **Synthetic inventories.** The generator encodes our beliefs about hospital categories, lifetimes and vendor shares. Results can change on real inventories.
2. **Assumed parameters.** Action costs, effectiveness and delays are labour assumptions. The ML-KEM benchmark shows compute is not the cost driver, so there is no measured value to replace them with. Provenance is listed in `results/parameters.md`.
3. **Independent assets.** We ignore dependencies, shared vendors and precedence **[verify: Loebenberger et al.; Lee's repository models precedence]**.
4. **Exposure index.** Relative exposure is a model quantity, not a breach probability or a monetary loss.
5. **Baseline mappings.** The Europol and AIVD baselines map our fields onto their scales; other mappings could rank differently.
6. **Single author's reading of related work.** Literature coverage came from a limited search (`docs/literature.md`).

### Reuse

The package registers actions and planners by name, so another group can add an action (for example segmentation) or a planner and score it on the same seeded benchmark with `python -m hospmit.score`. A CBOM enrichment command adds the healthcare properties to scanner output. The `hcbom:` prefix is ours and unregistered; registering it with the CycloneDX community is an open item.

## Conclusion

We framed hospital post-quantum mitigation as budgeted action selection with vendor constraints, built an exact optimizer and an open benchmark, and showed on synthetic data that allowing mitigation actions other than migration produces most of the reduction in modelled exposure, subject to assumptions we state and sweep. The next steps that would most strengthen the work are expert-elicited or measured parameter values, validation on a real CBOM from a healthcare setting, dependency constraints, and a head-to-head comparison with timing-based planners on a shared benchmark.
