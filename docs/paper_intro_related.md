# Draft: Introduction and Related Work (working text, not final)

> **Numbers in this file come from the model used before Phase 1 (all 30 cohorts counted, whole-asset effectiveness, benchmark v1) and are superseded.** The corrected results are in `docs/paper.md`, `docs/phase1_results.md` to `docs/phase3_results.md` and the regenerated `results/` files. The text is kept for the method description and history; do not cite its numbers.

Status: first draft. Every cited work is listed in `docs/literature.md` with its verification status. Items marked **[verify]** were not fully read or have an uncertain date, venue or detail and must be checked before submission. No novelty claim is made beyond the narrow statement in Section 1.3, which the author must test with a fuller literature search. All results referred to are on synthetic inventories with assumed parameters.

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

## 2. Related Work

### 2.1 Frameworks and standards

Process guidance is plentiful. ETSI TR 104 016 describes an iterative eleven-step framework from inventory to plans, prioritising by shelf life, migration time and attack timeline **[verify step details]**. The AIVD, CWI and TNO *PQC Migration Handbook* (2nd edition, 2024) gives a diagnosis step with a 0-4 risk table built from weakness, impact and migration effort, and a planning step that uses the inequality X + Y < Z for when to migrate **[verify: only sections 2.4, 3.1 and 3.3 read]**. Europol's *Prioritising PQC Migration Activities in Financial Services* (2026) scores quantum risk and migration time on 1-3 scales and combines them in a priority matrix. These documents define what to assess; they do not select among actions under a budget. Shaw proposes a single cost-of-delay metric per asset that merges classical and harvest-now-decrypt-later risk and argues its ordering is optimal for sequencing under constant loss rates (arXiv:2610.09029; definitions and ordering rule read, case studies include the OpenMRS medical-records system **[verify full text]**); it is the closest published form of our cost-of-delay baseline. We implement their scoring as baselines (`europol_scored`, `aivd_handbook`), with our own mapping of asset fields to their factors, which is an assumption.

### 2.2 Risk scoring and ranking

Mosca's argument that data lifetime plus migration time must be shorter than the time to a quantum threat underlies most of this work (IACR ePrint 2015/1075 **[verify exact inequality form in the paper body]**). Grigaliūnas and Brūzgienė propose a Quantum-Adjusted Risk Score that extends the argument with sensitivity and exposure indices (Electronics 14(17), 2025); a lifecycle-aware extension adds data destruction as a lever **[verify date and venue]**. A governance case study builds an exposure register that prioritises by criticality, confidentiality longevity and migration feasibility (Zelenovic et al., arXiv:2605.16549). These rank assets; our baselines include ranking by risk, lifetime, weight, benefit per cost, and Mosca margin for the same reason.

### 2.3 Migration modelling and optimisation

Loebenberger et al. formalise migration projects with dependencies and expected complexity (arXiv:2408.05997); Näther et al. review migration of software systems (arXiv:2404.12854). The closest optimisation work we found is an open, unreviewed repository by Lee (`open_pqc_transition_planner`, 2026) that formulates a time-indexed MILP for the timing and route (direct or hybrid-first) of each asset's transition under budget, staffing, downtime, precedence and audit-evidence constraints, on synthetic finance and public-sector inventories **[verify: code not run, reported gains not checked]**. It differs from ours in what is decided: it schedules migration routes over time, while we choose among mitigation actions per asset with vendor-control semantics and healthcare retention. Our model has only two budget tranches and no precedence constraints, so the two are complementary and should be compared on a common benchmark; our `hospmit.score` interface allows an external planner to be scored.

### 2.4 Healthcare

Healthcare-specific work is thin in what we found. A framework for post-quantum migration in IoT-based healthcare is qualitative, proposing phased hybrid migration with crypto-agility (Alif et al., arXiv:2604.15584 **[verify]**). A vendor report measures PQC readiness across healthcare networks (Forescout, 2026). We are not aware of an open quantitative planning model for hospitals, but our search was limited.

### 2.5 Inventories and CBOM

Discovery tools can produce CycloneDX Cryptographic Bills of Materials (spec 1.6 and later). A CBOM records which algorithms are in use but not how long the protected data stays sensitive, how much harm exposure would cause, or whether a vendor controls the cryptography. We define an `hcbom:` property set (unregistered prefix) and an enrichment command that adds these fields to a scanner's CBOM from a table (`docs/cbom_healthcare_property_set.md`, `docs/resources.md`).

### 2.6 Measurement of deployment

Internet-scale studies measure hybrid PQ key-exchange adoption (for example Dubey and Varshney, arXiv:2606.16473 **[verify]**), but on samples not comparable to a hospital endpoint survey. Our ten-endpoint survey is a motivating observation only.

## 3. Reference list status

Read in full or in part: Mosca 2015 (abstract), Loebenberger et al., Näther et al., Zelenovic et al., Europol 2026 (both), AIVD handbook (part), NIST IR 8547, Mosca and Piani 2024 (summary), Grigaliūnas and Brūzgienė, Lee repository, Forescout 2026, ETSI TR 104 016 (part), Alif et al. (abstract), Dubey and Varshney (abstract). Listed only (do not cite until verified): Joseph et al. (Nature 2022), the TU Dresden medical-device item, FIPS 203, Smith (1956), the IETF hybrid draft, three 2026 arXiv measurement studies. See `docs/literature.md`.
