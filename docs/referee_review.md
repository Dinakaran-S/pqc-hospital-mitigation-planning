# Hostile referee review of "Action-Aware Post-Quantum Mitigation Planning for Hospital Cryptographic Inventories"

Written after Phases 1 to 5, against `docs/paper.md` and the repository at commit 07311a4. Everything below is a reason a referee could use to reject. Nothing is softened. Each item says whether code or writing can fix it, or whether it needs real evidence.

## Recommendation a referee would give

**Reject for a security or healthcare-informatics journal as an empirical or decision-support result. Possible acceptance at a workshop as a conditional sensitivity study with an open benchmark, after the writing fixes in section A.** The paper's own numbers say the headline lead is small (0.108 of do-nothing exposure at assumed effectiveness), falls to 0.028 at half the assumed effectiveness, and is material in 73% of draws from ranges we chose ourselves.

## 1. The central claim is close to a tautology

The optimizer's menu contains migration, so its exposure can never exceed the best migrate-only plan's. The "lead" is therefore at least zero by construction. The only content is its size, and that size is set by assumed numbers. A referee will say the paper proves that a maximum over a larger set is at least as large, then reports how large under invented parameters.

- **Fixable by writing:** state this in the abstract and Section 5.2 in one sentence, and present the contribution as a map of where the size collapses, not as a finding that actions help. Partly done in Phase 2; the abstract still reads as a positive result.

## 2. Reasons that need real evidence (code and writing cannot fix them)

| # | Reason | What evidence is needed |
|---|---|---|
| E1 | Effectiveness of compensating controls (0.5) and hybrid schemes (0.9) is invented. The lead depends on it more than on anything else we vary. | Expert elicitation (kit in `elicitation/`), or measured control effectiveness. |
| E2 | The in-transit versus at-rest share per category is invented, and it ties with compensate effectiveness as the strongest driver. | Real traffic and storage measurements from a hospital. |
| E3 | No real hospital inventory or CBOM has been used. The generator encodes our beliefs, so varying it tests our generator and not hospitals. | At least one real or de-identified CBOM, with ethics approval and a data-sharing agreement. |
| E4 | Gateway price, effectiveness and failure probability are invented. The shared-action result is decided by them (price correlation -0.71). | Vendor quotes, deployment records, incident data. |
| E5 | The vendor-blocked share (30%) and the extra delay (4 years) are invented. | Contracts and vendor roadmaps, or a survey of hospital IT. |
| E6 | Data lifetimes, retention floors and harm weights are invented; floors are not legal values. | Jurisdiction-specific retention law and clinical input. |
| E7 | The attacker is not modelled. Harvest is assumed to happen, and the channel probabilities in the simulator are assumed. Our own source (Blanco-Romero et al., abstract only) treats HNDL as an economics question. | Threat intelligence or an attacker-cost model grounded in sources. |
| E8 | Quantum arrival: the 2024 and 2025 survey ranges are second-hand and unverified. Only the 2019 report was read. | Read the primary reports. |
| E9 | No validation of any kind against real outcomes or real planners' choices. Exposure is an index, not a probability of breach or a cost in money. | Expert face-validity study at minimum; real outcomes are probably impossible. |
| E10 | No decision-maker has been asked whether this plan format is useful. | A small structured interview with hospital security staff. |

## 3. Reasons that code or writing can fix

### A. Writing

- **A1. Abstract and conclusion lead with the positive number.** Reorder so the break-even map and the "by construction" caveat come first.
- **A2. "73% of draws" reads as a probability.** It is a share of draws from ranges we picked; a different prior gives a different number. Say "under our ranges" every time, and show the share as a function of the ranges (a table with narrow and wide versions).
- **A3. The 0.02 "material" threshold is a convention.** The paper says so, but the abstract still uses it as if it meant something. Report the full curve and drop the single headline share from the abstract.
- **A4. Researcher degrees of freedom are visible in the history.** The model was corrected after seeing results (the lead went from 0.29 to 0.108), and several choices came after earlier numbers. Disclose the sequence in one dated paragraph and state which analyses were fixed in advance (only the 0.02 threshold and the Phase 2 ranges were).
- **A5. Related work is thin and partly unverified.** Many items are tagged unverified, several only at abstract level (Alif, Dubey, Campbell, Panda, QARS last fifth, Mosca's inequality form). A referee will say there is no systematic search. The review protocol in `docs/review_protocol.md` is a draft only.
- **A6. Novelty.** ETSI TR 104 016 already says several mitigations of different degrees may exist per vulnerability; Shaw's cost-of-delay includes an OpenMRS case study; Lee solves the time-indexed version. The paper claims only a combination, but the combination claim rests on a search we describe as limited.
- **A7. Labels.** Say "synthetic and conditional" in each table caption and figure caption (partly done in figures, not in all tables).
- **A8. The Lee comparison in the appendix is from the pre-Phase-1 model.** It is marked, but a referee will ask why it is in the paper at all. Either re-run it (code fix C6) or move it out.
- **A9. The survey section.** Ten endpoints, two hospitals. It is motivation only, but it is the only real data in the paper, and a referee will say it is too small to motivate anything. Cut it to one sentence or collect more.
- **A10. Contribution claims for the CBOM property set.** The `hcbom:` prefix is unregistered and has not been tried on real scanner output at scale.

### C. Code and experiments (all synthetic, so they strengthen rigour, not validity)

- **C1. The independent simulator is not very independent.** It shares action delays, retention factor, effectiveness values and the transit-share assumption with the planner. Fix: let the simulator draw its own perturbed values from separate ranges and report how often the planner's plan stays best.
- **C2. Baselines are mappings, not reproductions.** `qars` is QARS-inspired and its formulas were not copied; `shaw_cod`, `europol_scored`, `aivd_handbook` use our field mappings. A referee will say the baselines are strawmen. Fix: implement QARS and Shaw faithfully from the full papers (needs the full text of each), and test several alternative field mappings for the Europol and AIVD schemes to show the ranking is not mapping-driven.
- **C3. The residual lead at zero effectiveness (0.015) is unexplained.** My best guess is retention, whose effect is a lifetime factor and is not scaled by the effectiveness scale. Fix: scale retention too, or trace it, and report.
- **C4. The menu-adapted baselines are our own heuristics.** `+menu_density` closes up to 68% of the gap and the rest is attributed to ordering, but a stronger adapted baseline might close more. `greedy_action` already gets within 0.0007 of optimal, so the claim "ordering matters" is only about published rankings, not about all heuristics. Fix: say so, and add one more adaptation (for example a knapsack-style greedy with lookahead).
- **C5. The timeline analysis ignores caps when choosing actions in the static plan** and uses a toy cap structure (starts per year). Fix: add staffing and window constraints (as Lee does) or drop timing claims from the paper body.
- **C6. Lee comparison in the corrected model.** Re-run with the adapter; this also tests whether the corrected lead survives on his inventories.
- **C7. No dependencies between assets.** A shared vendor, a shared certificate authority or a precedence constraint changes the best plan. Fix: add a precedence model, or limit claims to independent assets (done in threats; a referee will still ask).
- **C8. The harm model is one number per cohort.** Binary exposure (lifetime longer than arrival) hides partial decryption and a gradual adversary. Fix: a graded harm function as a sensitivity.
- **C9. Costs are multiples of migration cost, rounded.** The rounding is shown not to matter (Phase 1), but costs are not in money, and the budget fractions (10, 25, 50%) are arbitrary. Fix: report results over a continuous budget curve only.
- **C10. The generator is the benchmark.** Results on `pqcplan-bench-v2` say nothing beyond the generator. The sensitivity generator varies structure and finds little effect, but both are ours. Fix: ship the benchmark as a test of solvers and state it is not a hospital model.
- **C11. CI has not run.** The reproduce job compares PNG output, which may differ across machines, and the Windows jobs are untested. Fix: run it, and exclude PNG from the diff if it flaps.
- **C12. Python 3.14 users cannot reproduce the full pipeline** (scipy has no wheel). Documented, but a referee running the code on a new Python hits it.
- **C13. Test gaps.** The tests check code against its own model. There is no test that the model reproduces a published worked example from a source paper (for example a worked case from Shaw or ETSI).
- **C14. Multiple comparisons.** Many tables, many thresholds. Fix: state the analysis plan and mark which outputs were exploratory.

## 4. Strongest single objections, in the order a referee would raise them

1. The advantage is by construction and its size is assumption-driven (section 1).
2. Every driver of the result is unmeasured (E1, E2, E4), and the paper cannot say which direction the truth lies.
3. The baselines are mappings, not reproductions, and the adapted ones are ours (C2, C4).
4. The "independent" simulator shares the planner's parameters (C1).
5. No real inventory, no real expert input, no validation (E3, E9, E10).
6. The model was corrected once after the first numbers looked good; the history invites a forking-paths objection (A4).
7. Related work is unverified in places and novelty is a narrow combination claim (A5, A6).

## 5. What I would do first, in order

1. Writing fixes A1 to A4 (an afternoon). They turn the paper from overclaiming to honest.
2. Code fixes C1, C2, C3 (a few days; C2 needs the full QARS and Shaw papers).
3. Collect E1 and E2 through elicitation. This is the single most valuable step, because those two inputs decide the central result.
4. Get one real CBOM (E3) and re-run.
5. Only then consider C5 to C8.

## What this review did not do

It did not re-open any source paper beyond those already read, did not run new experiments, and did not check the GitHub Actions run. It judges the paper as written, with the numbers in the repository at commit 07311a4.
