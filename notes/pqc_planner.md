# PQC Planner (Gharote et al., COMSNETS 2026, poster track): notes

Source: M. Gharote, P. Sahu, S. Roy, K. Vidhani, S. Mondal, Rajan M A, S. Lodha (TCS Research), "PQC Planner: Post-Quantum Cryptographic Migration Planner", 2026 18th COMSNETS, poster track, DOI 10.1109/COMSNETS67989.2026.11418114.

**Checked against the paper PDF on 27 Dec 2026** (all ten answers below confirmed; the paper is about 3 pages). Extra points from the paper: it notes that remediation can be code refactoring or proxy-based, but models only one migration option per application; its experiment generates 100 synthetic applications (risk sampled in [0, 11], KLOC in (0, 2], risk growth 0.5, 2% dependency density) and reports only descriptive counts per quarter; solver is SCIP via OR-Tools; the first-quarter results are 52 applications with a budget limit and 19 when 50 skilled resources are also required.

| # | Question | Answer |
|---|---|---|
| 1 | Decision variables | Binary x_ij: application i is migrated in phase j |
| 2 | One action or several per application | One (migrate). Remediation strategies appear only as future work |
| 3 | Shared or group actions | None. Dependencies are precedence constraints only (Eq. 4) |
| 4 | How exposure is defined | Initial risk score times exp(lambda (j - 1)); lambda assumed 0.5 |
| 5 | Vendor-blocked or non-migratable assets | Not handled. Eq. 3 forces every application to migrate within the horizon |
| 6 | How the budget is modelled | Per-phase budget u * E_ij (Eq. 5) plus a skilled-resource limit (Eq. 6) |
| 7 | Data: real or synthetic, which domain | Synthetic, 100 applications, enterprise-generic |
| 8 | Baselines compared | None |
| 9 | Stated limitations and future work | Dependencies, budget and resource uncertainty, effort by remediation strategy, AI assistance, large-scale heuristics |
| 10 | Code or data released | Not stated in the paper (none found in the text) |

Other details recorded: Eq. 7 asks for at least one application per category in phase 1 (learning effect); effort follows COCOMO II with learning decay; solved with SCIP through OR-Tools.

**Verdict.** The gap stands, with a narrower claim: PQC Planner is migrate-only, single-action, has no vendor constraint, no shared actions and no baseline comparison. It solves a different decision (when to migrate), not which protection step to take.

## How this repository relates to it

* `migrate_only_optimal` is our **single-budget stand-in**: exact optimum when migration is the only action. It is not a reimplementation of Eq. 1 to 7.
* A phased, time-indexed migrate-only reimplementation (per-phase budgets, risk growth, dependencies) is **not built**. `hospmit/extended.py` has a two-tranche budget split, which is a much smaller step. If a reviewer asks for a head-to-head with PQC Planner, build it from the paper itself, state which equations were reproduced, and allow unscheduled assets with a penalty so vendor-blocked assets do not make the model infeasible.
* Do not call it wrong in the paper. Cite it as the closest scheduling prior art.
