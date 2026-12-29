# Action-Aware Post-Quantum Mitigation Planning for Hospital Cryptographic Inventories

> **Working draft (Phase 4).** Every result is on synthetic inventories with assumed parameters and is conditional on them. No real hospital data, expert elicitation or measured control effectiveness is used. Items marked **[unverified]** were not opened or not fully read. Author, affiliation, venue template and a formatted reference list are still to be added. This file supersedes `docs/manuscript.md`, which still quotes pre-Phase-1 numbers.

## Abstract

Hospital data stays sensitive for decades, and much hospital cryptography sits in vendor-controlled products. We study whether a planner that can choose among several mitigation actions, not only migration, reduces modelled harvest-now-decrypt-later exposure by more than a planner restricted to migration, and where that advantage disappears. In a synthetic benchmark with assumed parameters, an exact planner that may compensate, hybridize or migrate leaves 0.52 of the do-nothing exposure at a 25% budget, against 0.63 for the best migrate-only plan (lead 0.108; bootstrap interval over inventories 0.101 to 0.116). The lead is not robust to the assumptions. Over 2,000 joint random draws of 19 inputs, it is at least 0.02 in 73% of draws, and in 38% when compensating and hybrid measures work at half the assumed level or less; it declines gradually, with no sharp threshold. Giving ranking baselines the same menu closes 20 to 68% of their gap, so most of the headline lead over ranking comes from the menu rather than from ordering or exact solving. Shared network controls such as a gateway add a further modelled gain, but it depends mainly on the unmeasured gateway price and effectiveness, and if a gateway can fail, a naive shared plan can be worse than having none. The contribution is an open, tested model and benchmark for stating these conditions, not evidence that any mitigation works in a hospital.

## 1. Introduction

Public-key cryptography in use today is expected to be breakable by a sufficiently large quantum computer. Encrypted traffic recorded now could be decrypted later ("harvest now, decrypt later", HNDL), so the risk is highest for data that must stay confidential for many years. Hospitals hold such data (clinical records, imaging, genomics). NIST IR 8547 deprecates quantum-vulnerable public-key algorithms after 2030 and disallows them after 2035. Much hospital cryptography is inside medical devices and vendor platforms that the hospital cannot migrate on its own schedule; a vendor report finds device traffic lagging IT in PQC adoption (Forescout, 2026; vendor grey literature **[unverified]** beyond the figures quoted in `docs/literature.md`). When migration is blocked or unaffordable, other actions exist, such as adding a compensating control around a link, shortening retention, or deploying a hybrid key exchange, each with its own cost, effect and delay.

**Question.** Under stated assumptions, do actions beyond migration reduce modelled exposure, and above what effectiveness does that advantage vanish?

**Contributions, stated narrowly.**
1. A budgeted action-selection model for HNDL exposure with two readings of vendor control, an exact solver for it, and an independent Monte Carlo scorer.
2. A test of the question above: base comparison, effectiveness break-even, and shared-control sensitivity (Section 5). We report where the advantage shrinks or reverses.
3. Open code, seeded benchmark, a healthcare property set for CycloneDX CBOM (`hcbom:`, unregistered prefix) and a table of every assumption (`docs/assumptions.md`).

We do not claim novelty over all prior work (Section 2), and we do not claim that any result describes a real hospital.

## 2. Related work

The search was a handful of web queries, not a systematic review. Status tags follow `docs/literature.md`.

**Process guidance.** ETSI TR 104 016 gives an eleven-step migration framework; the priority step uses shelf life, migration time and collapse time, and it notes that several solutions with different degrees of mitigation may exist per vulnerability (steps 8 and the risk-response clause read; other steps **[unverified]**). The AIVD, CWI and TNO *PQC Migration Handbook* (2nd ed., 2024) gives a 0-4 risk table and a migrate-by inequality (sections 2.4, 3.1 and 3.3 read; rest **[unverified]**). Europol's *Prioritising PQC Migration Activities in Financial Services* (2026) combines a Quantum Risk Score and a Migration Time Score in a matrix (read in full; finance only). These define what to assess; none selects among actions under a budget.

**Scoring and ranking.** Mosca's argument that data lifetime plus migration time must be shorter than time to a quantum threat underlies this work (IACR ePrint 2015/1075; the exact inequality form was not confirmed from the page **[unverified]**). Grigaliūnas and Brūzgienė propose a Quantum-Adjusted Risk Score (Electronics 14(17), 2025; last fifth of the page unread **[unverified]**), extended with data-lifecycle stages by Panda et al. (venue and date **[unverified]**). Zelenovic et al. (arXiv:2605.16549) build an exposure register for a service provider. Shaw (arXiv:2610.09029) gives a cost-of-delay metric with a Smith's-rule ordering and includes an OpenMRS case study (definitions and ordering read; the full paper **[unverified]**); it is the closest published form of our `cost_of_delay` baseline. These rank assets.

**Migration modelling and optimisation.** Loebenberger et al. (arXiv:2408.05997) formalise migration with dependencies, and Näther et al. (arXiv:2404.12854) review migration of software systems. The closest optimisation work we found is Lee's open repository (`open_pqc_transition_planner`, 2026), a time-indexed MILP for the timing and route of each asset's transition; it is unreviewed, README and abstract read, code run only through our adapter (Appendix A). It decides when and by which route; we decide which mitigation action per asset. A PQC Planner poster (Gharote et al., COMSNETS 2026) was supplied and checked once (`notes/pqc_planner.md`); we did not reproduce it.

**Healthcare and measurement.** Alif et al. (arXiv:2604.15584) give a qualitative framework for IoT healthcare (abstract level **[unverified]**). Dubey and Varshney (arXiv:2606.16473) measure PQ key-exchange adoption on a different sample (abstract level **[unverified]**). Blanco-Romero et al. (arXiv:2603.01091) treat HNDL as an economic problem and find rekeying and larger key-exchange parameters strong defensive levers (abstract only, read 27 Dec 2026); rekeying is not in our action menu, and their view that storing traffic is cheap supports our assumption that harvest is not the binding constraint. Baradziej (2026) shows that recommendations diverge with how arrival is represented, which is why we report several arrival sets. The 2024 and 2025 Global Risk Institute ranges are second-hand **[unverified]**; only the 2019 report was read.

**Gap.** Within what we read, we did not find work that combines a menu of non-migration actions, vendor-control semantics and healthcare retention in an open, tested model. This is about the works we read.

## 3. Model

An inventory has key-exchange (kex) and signature (sig) assets with a data lifetime, harm weight, migration complexity, vendor flag and retention floor.

**Exposure.** A kex asset has 30 yearly data cohorts. A cohort recorded in year *c* is harvested only if *c* is before the quantum arrival year (main configuration), and it is exposed if *c* plus its effective lifetime is later than arrival. The asset's exposure is split into an in-transit part and an at-rest part by a category-specific share (assumption A3). Each action is credited only for the channel it protects: compensate and hybridize protect transit; migrate protects both; retention shortens at-rest lifetime only (A4; `docs/controls.md`). A sig asset's exposure is its weight times 5 years times one minus the effectiveness of an action that is in effect before arrival. Expected exposure averages over three arrival scenarios (8, 15, 25 years; probabilities 0.25, 0.5, 0.25). Relative exposure divides by doing nothing.

**Actions** are defer, compensate, retain, retain_purge, hybridize, migrate, and two sig actions, with assumed cost, effectiveness and delay (`docs/assumptions.md`, table B). Cost is `max(1, round(10 x complexity x cost factor))`.

**Vendor control.** Two readings, always both reported: *blocked* (vendor-dependent actions unavailable) and *delayed* (available after 4 more years).

**Shared actions.** A group of assets can buy one shared control (gateway: fixed cost 40, effectiveness 0.9; segment: fixed cost 15, effectiveness 0.4).

**Planners.** The action-aware optimizer solves the one-action-per-asset budgeted problem exactly (multiple-choice knapsack); with shared groups it combines per-group cost curves by min-plus convolution. Baselines rank assets by a score and migrate in order. The independent simulator (`harm_sim.py`) imports no planner code but shares action delays, retention factor, effectiveness values and the transit-share assumption, so its independence is limited to channel structure and timing noise.

**Earlier model version.** Before Phase 1 the model credited whole-asset effectiveness and counted cohorts after arrival. Correcting this cut the optimizer's lead over migrate-only from 0.29 to 0.108. Older tables in the repository still quote the earlier numbers (Appendix C).

## 4. Fairness of the comparison

Published ranking baselines use migration only. To avoid crediting the optimizer for a menu that baselines were never given, we also report each ranking baseline with the same menu (`+menu_density`, `+menu_best`). **These are our adaptations, not the original methods.** The baseline's asset order is kept; only the action per asset changes. We report no count of seeds the optimizer wins: it is exact on the model it is scored on and cannot lose there, so such a count is not evidence. Solvers are tested against brute force, MILP status and gap are recorded (all runs optimal, maximum gap 1e-6).

## 5. Results

All results: main configuration, 60 assets, 20 inventories, synthetic. Intervals are bootstrap intervals over inventories and do not include assumption uncertainty.

### 5.1 Base comparison

Mean relative exposure, 25% budget (`results/phase4_main_table.csv`, `results/phase3_fairness.csv`).

| Plan | blocked | delayed |
|---|---:|---:|
| Action-aware optimizer (exact) | 0.518 (0.507 to 0.530) | 0.517 (0.506 to 0.529) |
| Greedy action-aware rule | 0.519 | 0.518 |
| Best migrate-only plan | 0.627 (0.614 to 0.639) | 0.621 (0.611 to 0.634) |
| Cost-of-delay ranking, migrate only | 0.635 | 0.631 |
| Risk ranking, migrate only | 0.645 | 0.655 |
| Risk ranking + menu (our adaptation, density) | 0.574 | 0.582 |
| Best adapted baseline (`rank_density+menu_density`) | 0.553 | 0.554 |

Lead of the optimizer over the best migrate-only plan: 0.097, 0.108, 0.083 at 10%, 25%, 50% budgets (blocked); 0.097, 0.104, 0.069 (delayed). The risk and cost-of-delay rankings (migration only) are 0.009 to 0.034 worse than the best migrate-only plan at 25%; the weakest published-score baselines are worse still (`aivd_handbook` 0.733 blocked). Giving them the menu closes 20 to 68% of their gap to the migrate-only optimum, but the best adapted baseline stays 0.035 behind the optimizer, and `+menu_best` is often worse than migrate only (a negative result about that adaptation). Exact solving adds 0.0007 over the greedy action-aware rule. In a Shapley decomposition (menu, shared actions, exact solving; total gain 0.25 over the weakest configuration) exact solving contributes 0.043, almost all against one weak author-written heuristic; against reasonable heuristics it adds under 0.002.

**Reading.** In this model, most of the lead over ranking baselines comes from the menu. Ordering and exact solving matter much less.

### 5.2 Effectiveness break-even

Lead over the best migrate-only plan as the assumed effectiveness of non-migration actions is scaled (blocked; `results/phase1_breakeven_by_config.csv`):

| Scale | 0.25 | 0.5 | 0.75 | 1.0 |
|---|---:|---:|---:|---:|
| Main configuration | 0.002 | 0.015 | 0.048 | 0.108 |
| Before arrival, whole-asset credit | 0.082 | 0.092 | 0.154 | 0.302 |
| All 30 years, separated | 0.005 | 0.015 | 0.045 | 0.098 |

When 19 inputs are varied jointly (2,000 Latin-hypercube draws, a new inventory each; ranges are our assumptions, deliberately wide), the lead is at least 0.02 in 73% of draws (a second sample: 73%) and at least 0.05 in 43%. With compensate and hybridize both at 0.5 times assumed effectiveness or less it is at least 0.02 in 38% of draws (median 0.014); with both at 0.9 times or more, in 92%. It is 80% under the blocked reading and 67% under the delayed one. The strongest inputs are the in-transit share (Spearman +0.36, an unmeasured assumption), compensate effectiveness (+0.36), retention factor (-0.23) and action costs (about -0.2). Inventory structure and signature weight matter little (under 0.03).

**Reading.** The advantage declines gradually. There is no sharp threshold. It is usually small, sometimes negligible, and depends on two unmeasured things: how well compensating and hybrid controls work, and how much of the exposure is in transit. The 0.02 "material" threshold is a convention we fixed before running.

### 5.3 Shared gateway sensitivity

With shared gateway and segment actions (`results/phase2_shared_*.csv`, 400 draws over gateway price 10 to 400, gateway effectiveness 0.3 to 1.0, zone size 4 to 20, budget, blocked share and compensate effectiveness), the shared optimizer's extra lead over the menu without shared actions has median 0.020; it is at least 0.02 in 50% of draws, at least 0.05 in 36%, and below 0.005 in 43%. It correlates with gateway price at -0.71 and gateway effectiveness at +0.52. In the base setting the shared optimum leaves 0.398, against 0.523 for the menu without shared actions and 0.635 for migrate only.

**Correlated failure.** If each group's gateway can fail with probability *q* (one event per zone, 10 seeds), the naive shared plan at q = 0.25 has mean 0.488 and CVaR95 0.675, so its tail is worse than having no gateway (0.523). At q = 0.5 it is worse than none even on average (0.580). A failure-aware plan reaches 0.483 and 0.634 at q = 0.25 and retreats to the menu plan at q = 0.5. Independent per-asset failures give milder tails (CVaR 0.556 at q = 0.25).

**Reading.** The modelled gain of shared controls is decided by prices and effectiveness we have not measured, and the gain can reverse if the shared control is a single point of failure.

## 6. Discussion

What the evidence supports: under these assumptions, a planner with more actions does at least as well as one without, by an amount that ranges from negligible to large depending on assumed effectiveness and the in-transit share. What it does not support: that compensating or hybrid controls work as assumed in any hospital; that the optimizer beats published tools (baselines are mappings, not reproductions); that exact solving matters; or that shared gateways pay for themselves.

The data that would change the conclusions most are measured or elicited effectiveness of compensating controls, the share of traffic and stored data actually exposed in transit versus at rest, and real gateway prices and failure rates (`docs/parameter_elicitation.md`).

Retention reduction was a design hypothesis; it is chosen rarely and changes results little under our floors, which are assumptions and not legal values.

## 7. Threats to validity

1. **Synthetic inventories.** The generator encodes our beliefs about categories, lifetimes and vendor shares. Phase 2 varies its structure and finds little effect, but this tests our generator, not hospitals.
2. **Assumed parameters.** Costs, effectiveness, delays, in-transit shares, floors and arrival sets are assumptions (`docs/assumptions.md`). The global analysis samples them but its ranges are also ours.
3. **Limited independence of the scorer.** The simulator shares delays, effectiveness values, retention factor and transit shares with the planner. Agreement between them is not external validation.
4. **Model correctness history.** The first model overstated the lead by crediting whole-asset effectiveness and post-arrival traffic. Other credit errors may remain; `tests/test_controls.py` checks the ones we know.
5. **Baseline mappings.** Europol, AIVD, Shaw and QARS-inspired baselines map our fields onto their factors; none is a faithful reproduction. Menu adaptations are ours.
6. **Material threshold.** 0.02 is a convention.
7. **Intervals.** Bootstrap intervals cover inventory sampling only.
8. **Independent assets.** No dependencies, precedence or staffing; the time-indexed extension (Appendix A) adds only yearly budget and start caps.
9. **Exposure is an index.** It is not a breach probability or a cost; an attacker model (cost, who harvests) is absent.
10. **Literature coverage and second-hand figures.** See Section 2 tags.
11. **Survey grounding.** A ten-endpoint public TLS survey (nine support TLS 1.3, five negotiate hybrid PQ key exchange, two accept legacy TLS; only two endpoints are hospital sites) is motivation, not evidence for the model.
12. **Single author, no external review.** An internal fresh-agent review was done; no outside review.

## 8. Conclusion

In a synthetic, assumption-driven model, allowing mitigation actions beyond migration lowers modelled exposure, but the advantage over a migrate-only plan is modest at the assumed effectiveness (0.108), falls to 0.015 at half that effectiveness, is material in about three joint draws in four, and depends on unmeasured effectiveness and in-transit shares. Most of the lead over ranking baselines comes from the menu, not from ordering or exact solving. Shared controls add a conditional gain that can reverse under correlated failure. The next steps that would most strengthen the work need real evidence: elicited or measured control effectiveness, a real CBOM from a healthcare setting, and real prices and failure rates for shared controls.

## Appendix A. Time-indexed planning and the Lee comparison (secondary)

*Timeline.* With yearly budget tranches and a cap on starts per year (`hospmit/timeline.py`, 6 years, 8 seeds, main configuration), mean relative exposure at caps none/8/5/3 is: joint MILP over action and start year 0.571/0.573/0.596/0.661; static optimizer plan with an optimal MILP scheduler 0.576/0.578/0.616/0.687; same plan with a greedy scheduler 0.583/0.589/0.690/0.801; joint greedy 0.590/0.588/0.633/0.739; risk ranking 0.711 throughout. At a cap of 3, the static plan with a greedy scheduler loses to ranking, but with an optimal scheduler it beats ranking; choosing action and year jointly still beats optimize-then-schedule. All 192 MILP runs were optimal (gap at most 1e-6). Earlier statements that optimize-then-schedule loses to ranking were scheduler-dependent. (`docs/phase3_results.md`.)

*Lee.* We ran Lee's planner on his own synthetic CBOMs (80-record archetypes, 6 inventories, 12 scaled instances, 60 s limit; all stopped at the limit with gaps 0-13%) through an adapter whose mapping is our assumption, and scored all plans on our independent simulator. His plans are the only executable ones (ours carry no timing), and the comparison is not like-for-like. The run was made in the pre-Phase-1 configuration. It does not support "better than Lee"; it shows only that extra actions matter under our model (`docs/lee_head_to_head.md`).

## Appendix B. Assumptions

See `docs/assumptions.md` (parameters A, actions B, inventory C, vendor control D, evaluation E, baseline mappings F).

## Appendix C. Reproduction status

Phases 1 to 3 results regenerate with `scripts/run_phase1.py`, `run_phase2.py`, `run_phase3.py` and `run_phase4.py`. The committed benchmark tables, sweeps, figures, README and web pages (`results/benchmark_scores.csv`, `results/sweeps*.csv`, `docs/index.html`, `docs/timeline.md`, `docs/effectiveness_priors.md`) still quote the pre-Phase-1 configuration and are regenerated in Phase 5. Do not cite them until then.

## References (status in `docs/literature.md`)

Formatted entries remain to be written; entries are listed there with "read", "partly read" or "unverified".
