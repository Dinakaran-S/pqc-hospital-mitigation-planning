# Action-Aware Post-Quantum Mitigation Planning for Hospital Cryptographic Inventories

> **SUPERSEDED (Phase 4): the current draft is `docs/paper.md`. This file quotes pre-Phase-1 numbers (for example 0.28) that the corrected model no longer supports. Do not cite it.**

> **DRAFT, assembled from `docs/paper_*.md` by `scripts/assemble_manuscript.py`. Not for submission.** All results are on synthetic inventories with assumed parameters. Items marked [verify] are unchecked. Author names, affiliations, venue template and a formatted reference list are still to be added.

## Abstract

Hospitals hold data that stays sensitive for decades and depend on vendor-controlled systems that cannot be migrated to post-quantum cryptography on the hospital's schedule. Existing migration guidance mostly scores and ranks assets, or schedules migration routes, and treats migration as the only action. We formulate post-quantum mitigation as an action-selection problem under a budget: for each cryptographic asset, choose among doing nothing, adding a compensating control, shortening data retention, deploying a hybrid scheme, or migrating, to minimise expected harvest-now-decrypt-later exposure, with vendor-controlled assets either blocked from vendor-dependent actions or delayed. We give an exact multiple-choice knapsack optimizer, a set of ranking baselines including implementations of published scoring schemes, a healthcare property set for CycloneDX CBOM, and an open, seeded benchmark released as a pluggable Python package. On synthetic hospital inventories with assumed parameters, the action-aware plan leaves about 0.28 of the do-nothing exposure at a 25% budget, against 0.57 to 0.69 for ranking and migrate-only plans. The advantage comes mainly from non-migration actions rather than from exact optimisation, and it shrinks if those actions are much less effective than assumed. We state every parameter's provenance and release all code, data generators and results.

## 1. Introduction

### 1.1 Motivation

Public-key cryptography in use today is expected to be breakable by a sufficiently large quantum computer. An attacker does not need that computer today to cause harm: encrypted traffic recorded now can be decrypted later ("harvest now, decrypt later"). The risk is therefore highest for data that must stay confidential for many years. Hospitals hold exactly this kind of data. Clinical records, imaging and genomic data stay sensitive for decades, and are exchanged over links protected by key-exchange algorithms that are quantum-vulnerable. NIST has published a transition timetable that deprecates quantum-vulnerable public-key algorithms after 2030 and disallows them after 2035 (NIST IR 8547). Expert surveys put the chance of a cryptographically relevant quantum computer within ten years at roughly 19% to 34% (Mosca and Piani, Global Risk Institute, 2024). Both facts argue for planning now.

### 1.2 Why hospitals are a distinct planning problem

Three features make a hospital inventory different from the financial and enterprise settings in most migration guidance.

1. **Long retention.** Data lifetimes are set by clinical and legal duty, not by transaction cycles, so exposure from recorded traffic extends far into the future.
2. **Vendor control.** Much of the cryptography sits inside vendor-managed products such as medical devices, imaging systems and electronic health record platforms. The hospital often cannot migrate these on its own schedule. A healthcare network measurement report (Forescout, 2026, vendor report) finds that medical-device and IoT traffic lags IT in PQC adoption **[verify as grey literature]**.
3. **Mitigation is more than migration.** When migration is blocked or unaffordable, a hospital can still reduce harm, for example by adding a compensating control around a link, by shortening how long data is kept, or by deploying a hybrid scheme. These are different actions with different costs, effects and delays.

Our own small survey illustrates the gap between deployment and readiness: of ten public endpoints (two of them hospital sites, the rest comparison sectors), nine support TLS 1.3, two still accept legacy TLS versions, and five negotiate hybrid post-quantum key exchange (see `notes/data_reconciliation.md`; ten endpoints is too few to generalise).

### 1.3 What this work does

We treat post-quantum mitigation as an action-selection problem under a budget: for each asset in a cryptographic inventory, choose one action (do nothing, compensate, reduce retention, hybridize, migrate) to minimise expected residual exposure, with vendor-controlled assets restricted in two alternative ways (blocked, or available after a delay). We provide an exact optimizer, an open set of ranking baselines, a pluggable software package, a healthcare property set for CycloneDX CBOM, and a seeded benchmark with sensitivity analyses.

The contribution is stated narrowly. Existing work ranks assets or plans migration timing and routes; as far as we found, none read combines a menu of non-migration mitigations with vendor-control semantics in a healthcare setting. This is a statement about the works we read, not proof that none exists.

### 1.4 Findings and their limits

On synthetic inventories, most of the reduction in exposure comes from allowing mitigation actions other than migration, not from ordering assets better or from exact optimisation. That conclusion depends on assumed action effectiveness: at one quarter of the assumed effectiveness the advantage shrinks to a few points. All parameters are labelled with their provenance in `results/parameters.md`. We do not claim these numbers describe any real hospital.

## 2. Related work

### 2.1 Frameworks and standards

Process guidance is plentiful. ETSI TR 104 016 describes an iterative eleven-step framework from inventory to plans, prioritising by shelf life, migration time and attack timeline **[verify step details]**. The AIVD, CWI and TNO *PQC Migration Handbook* (2nd edition, 2024) gives a diagnosis step with a 0-4 risk table built from weakness, impact and migration effort, and a planning step that uses the inequality X + Y < Z for when to migrate **[verify: only sections 2.4, 3.1 and 3.3 read]**. Europol's *Prioritising PQC Migration Activities in Financial Services* (2026) scores quantum risk and migration time on 1-3 scales and combines them in a priority matrix. These documents define what to assess; they do not select among actions under a budget. Shaw proposes a single cost-of-delay metric per asset that merges classical and harvest-now-decrypt-later risk and argues its ordering is optimal for sequencing under constant loss rates (arXiv:2610.09029; definitions and ordering rule read, case studies include the OpenMRS medical-records system **[verify full text]**); it is the closest published form of our cost-of-delay baseline. We implement their scoring as baselines (`europol_scored`, `aivd_handbook`), with our own mapping of asset fields to their factors, which is an assumption.

### 2.2 Risk scoring and ranking

Mosca's argument that data lifetime plus migration time must be shorter than the time to a quantum threat underlies most of this work (IACR ePrint 2015/1075 **[verify exact inequality form in the paper body]**). Grigaliūnas and Brūzgienė propose a Quantum-Adjusted Risk Score that extends the argument with sensitivity and exposure indices (Electronics 14(17), 2025); a lifecycle-aware extension adds data destruction as a lever **[verify date and venue]**. A governance case study builds an exposure register that prioritises by criticality, confidentiality longevity and migration feasibility (Zelenovic et al., arXiv:2605.16549). These rank assets; our baselines include ranking by risk, lifetime, weight, benefit per cost, and Mosca margin for the same reason.

### 2.3 Migration modelling and optimisation

Loebenberger et al. formalise migration projects with dependencies and expected complexity (arXiv:2408.05997); Näther et al. review migration of software systems (arXiv:2404.12854). The closest optimisation work we found is an open, unreviewed repository by Lee (`open_pqc_transition_planner`, 2026) that formulates a time-indexed MILP for the timing and route (direct or hybrid-first) of each asset's transition under budget, staffing, downtime, precedence and audit-evidence constraints, on synthetic finance and public-sector inventories **[verify: code not run, reported gains not checked]**. It differs from ours in what is decided: it schedules migration routes over time, while we choose among mitigation actions per asset with vendor-control semantics and healthcare retention. Our model has only two budget tranches and no precedence constraints, so the two are complementary and should be compared on a common benchmark; our `pqcplan.score` interface allows an external planner to be scored.

### 2.4 Healthcare

Healthcare-specific work is thin in what we found. A framework for post-quantum migration in IoT-based healthcare is qualitative, proposing phased hybrid migration with crypto-agility (Alif et al., arXiv:2604.15584 **[verify]**). A vendor report measures PQC readiness across healthcare networks (Forescout, 2026). We are not aware of an open quantitative planning model for hospitals, but our search was limited.

### 2.5 Inventories and CBOM

Discovery tools can produce CycloneDX Cryptographic Bills of Materials (spec 1.6 and later). A CBOM records which algorithms are in use but not how long the protected data stays sensitive, how much harm exposure would cause, or whether a vendor controls the cryptography. We define an `hcbom:` property set (unregistered prefix) and an enrichment command that adds these fields to a scanner's CBOM from a table (`docs/cbom_healthcare_property_set.md`, `docs/resources.md`).

### 2.6 Measurement of deployment

Internet-scale studies measure hybrid PQ key-exchange adoption (for example Dubey and Varshney, arXiv:2606.16473 **[verify]**), but on samples not comparable to a hospital endpoint survey. Our ten-endpoint survey is a motivating observation only.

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

![Figure: Residual exposure against budget.](../results/fig_budget_fraction.png)
*Figure. Residual exposure against budget. Synthetic data.*

![Figure: Residual exposure against the share of vendor-controlled assets.](../results/fig_blocked_share.png)
*Figure. Residual exposure against the share of vendor-controlled assets. Synthetic data.*

![Figure: Sensitivity to the effectiveness of non-migration actions.](../results/fig_effectiveness_scale.png)
*Figure. Sensitivity to the effectiveness of non-migration actions. Synthetic data.*

![Figure: Sensitivity to the quantum arrival date.](../results/fig_arrival_shift.png)
*Figure. Sensitivity to the quantum arrival date. Synthetic data.*

## 6. Survey grounding

The 10-endpoint public TLS survey (9/10 TLS 1.3, 5/10 hybrid PQ key exchange, 2/10 accepting TLS 1.0/1.1) is context only: it covers public web endpoints, not internal hospital systems. Both AIIMS endpoints are reported: `www.aiims.edu` (primary, no TLS 1.3, legacy TLS accepted) and the exam portal `www.aiimsexams.ac.in` (supplementary, TLS 1.2 and 1.3, no legacy TLS). Hybrid detection on `aiims.edu` is moot without TLS 1.3.

## 7. Discussion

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

The package registers actions and planners by name, so another group can add an action (for example segmentation) or a planner and score it on the same seeded benchmark with `python -m pqcplan.score`. A CBOM enrichment command adds the healthcare properties to scanner output. The `hcbom:` prefix is ours and unregistered; registering it with the CycloneDX community is an open item.

## 8. Conclusion

We framed hospital post-quantum mitigation as budgeted action selection with vendor constraints, built an exact optimizer and an open benchmark, and showed on synthetic data that allowing mitigation actions other than migration produces most of the reduction in modelled exposure, subject to assumptions we state and sweep. The next steps that would most strengthen the work are expert-elicited or measured parameter values, validation on a real CBOM from a healthcare setting, dependency constraints, and a head-to-head comparison with timing-based planners on a shared benchmark.

## References (status in `docs/literature.md`)

Formatted entries still to be written. Works read so far:

- Mosca, *Cybersecurity in an era with quantum computers: will we be ready?*, IACR ePrint 2015/1075
- Loebenberger, Gazdag, Herzinger, Hirsch, Näther, Steghöfer, *On the Formalization of Cryptographic Migration*, arXiv:2408.05997 (2024, v4 2025)
- Näther, Herzinger, Gazdag, Steghöfer, Daum, Loebenberger, *Migrating Software Systems towards Post-Quantum-Cryptography: A Systematic Literature Review*, arXiv:2404.12854 (2024)
- Zelenovic, Taghizadeh, Pena-Gonzalez, Gomez Garcia, Preneel, *Post-Quantum Discovery as a Governance Capability*, arXiv:2605.16549 (May 2026)
- Europol, Quantum Safe Financial Forum, *Towards coordinated quantum security in the financial sector* (2026)
- Europol, *Prioritising post-quantum cryptography migration activities in financial services* (Publications Office of the EU, 2026, DOI 10.2813/9782176, CC BY 4.0)
- AIVD, CWI, TNO, *The PQC Migration Handbook*, 2nd ed. (Nov 2024)
- NIST IR 8547, *Transition to Post-Quantum Cryptography Standards* (approved 2026-10-21 per NIST page)
- Mosca and Piani, *Quantum Threat Timeline Report 2024*, Global Risk Institute (executive summary, Dec 2024)
- Forescout Vedere Labs, *PQC in Healthcare: From Data Risk to Migration Readiness* (2026, vendor report)
- Grigaliūnas and Brūzgienė, *Towards a Unified Quantum Risk Assessment*, Electronics 14(17):3338 (2025)
- Panda et al., *A Data Lifecycle-Aware Risk Assessment Framework for Post-Quantum Cryptography* (PDF, undated, likely 2025 or later)
- ETSI TR 104 016 V1.1.1, *A Repeatable Framework for Quantum-Safe Migrations* (Oct 2024)
- Alif, Hasan, Palaniswamy, Islam, *A Framework for Post Quantum Migration in IoT-Based Healthcare Systems*, arXiv:2604.15584 (Apr 2026)
- Dubey and Varshney, *Measurement Study of Post-Quantum Readiness of Internet: 2026* (arXiv 2606.16473)
- Shaw, *Cost of Delay for Post-Quantum Migration: Putting Classical and Harvest-Now-Decrypt-Later Risk on One Ordered List*, arXiv:2610.09029 (submitted 2026-10-06)
- Campbell, *Estimating Migration Timelines for Enterprises Transitioning to Post-Quantum Cryptography* (Preprints.org 202511.1764, Nov 2025; the page says published in *Computers* 15(1), 9, 2025)
- Lee, *open_pqc_transition_planner* (GitHub repository, v0.1.0, 2026-12-26; code MIT, data CC-BY-4.0) and its manuscript draft *Budget-, Downtime-, and Evidence-Constrained Planning of PQC Migration*
- CycloneDX CBOM (spec 1.6+; also standardised as ECMA-424)
- 45 CFR 164.316(b)(2)(i)
