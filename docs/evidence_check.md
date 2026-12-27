# Evidence check against the supplied papers and data (27 Dec 2026)

> **Numbers in this file come from the model used before Phase 1 (all 30 cohorts counted, whole-asset effectiveness, benchmark v1) and are superseded.** The corrected results are in `docs/paper.md`, `docs/phase1_results.md` to `docs/phase3_results.md` and the regenerated `results/` files. The text is kept for the method description and history; do not cite its numbers.

The project author supplied six files. This page records what each gave, what it changed, and what it did not support. Nothing here is peer-reviewed validation of the model; the planner still runs on synthetic inventories with assumed parameters.

| File | What it is | Used for |
|---|---|---|
| `quantum-threat-timeline.pdf` | Mosca and Piani, Quantum Threat Timeline Report, **2019 edition**, 22 experts | arrival-probability check (below) |
| `breach_report.pdf` | HHS OCR breach-portal listing, 690 breaches of 500+ individuals, submissions 02/2024 to 11/2026 | breach-type and location shares (below) |
| `fs-riskiestdevices-report-ver2-2026.pdf` | Forescout, The Riskiest Connected Devices in 2026 | qualitative device context (below) |
| `frqst-5-1918786.pdf` | Baradziej, "The cost of waiting", Frontiers in Quantum Science and Technology 2026 | arrival ranges for 2024 and 2025; model-family comparison |
| `tr_104016v010101p.pdf` | ETSI TR 104 016 V1.1.1 (2024-10), repeatable framework for quantum-safe migrations | priority step, risk responses |
| `formative-2024-1-e54433.pdf` | JMIR Formative Research paper on the "gateway hypothesis" of substance use on social media | **not relevant** (the title only shares the word "gateway"); not used |

## 1. Quantum arrival probabilities: a correction

The repository had claimed that the central scenario set (25% within 10 years) was "source-checked" against a Global Risk Institute 2024 range of 19% to 34% from a 32-expert executive summary. That report was not available to this project. What the files show:

* **2019 report (read in full, Table 1 and appendix).** Using the report's own pessimistic and optimistic assignments, P(CRQC within 10 years) is **12% to 27%**; within 15 years 26.5% to 51.5%; within 20 years 52% to 79%. The central set (25%) is inside the 10-year range.
* **2024 and 2025 reports (not read).** Baradziej (2026) states the surveyed 10-year probability moved from a 19% to 34% range in 2024 to **28% to 49% in 2025**, "the highest in the survey's 7-year history". Shaw (arXiv:2610.09029) quotes 28% to 49% within 10 years and 51% to 70% within 15 years for 2025. These are secondary reports.
* **Consequence.** `central-v1` (25%) sits inside the 2019 and 2024 ranges but **below the 2025 range**. A new set, `gri2025-v1` (arrival 8/15/25 years with probabilities 0.38/0.27/0.35, giving 38% within 10 years and 65% within 15), is calibrated to the 2025 figures. Result: the optimizer's 25%-budget, 30%-blocked exposure is 0.2761 against 0.2759 for `central-v1`, and baselines move by under 0.001, so the headline result does not depend on this choice (`results/scenario_sets.csv`).
* `pqcplan/provenance.py` and `tests/test_benchmark.py` now state these ranges and their status (2019 source-checked; 2024 and 2025 unverified secondary).

## 2. Breach statistics (HHS portal listing)

Parsed from the PDF tables with a script (690 rows). Summary in `data/processed/hhs_breach_summary.csv`.

| Group | Share of breaches | Share of individuals affected |
|---|---:|---:|
| Hacking / IT incident | 92.0% | 98.5% |
| Unauthorized access or disclosure | 7.0% | 1.5% |
| Theft, improper disposal | 1.0% | under 0.1% |
| Location includes network server | 77.0% | 99.2% |
| Location includes email | 19.7% | 0.9% |
| Entity type: business associate | 19.0% | **59.2%** |
| Entity type: healthcare provider | 75.8% | 26.5% |

What this says: stolen data from servers (the at-rest and exfiltration channel) dominates real healthcare breaches, and business associates account for most affected individuals. What it does not say: how often stolen data is *kept for decades and decrypted* (a harvest probability), because the listing has no denominator of organisations at risk.

**Consequence for the model.** A gateway protects data in transit, not stolen at-rest data. The simulator's default harvest probabilities favour the WAN channel. Re-scoring the same plans in a "breach-heavy" world (at-rest 0.30, backup 0.15, WAN 0.20) shrinks the shared-action advantage over migrate-only from 0.39 to 0.16 of do-nothing exposure (planner-chosen plans scored on the independent simulator; `results/harvest_sensitivity.csv`). Shared actions still win, but much less. Treat the shared-action headline as an upper estimate until real channel shares exist.

## 3. Forescout riskiest devices 2026

The report contains **no post-quantum content** and **no PQC-capable percentages**. The migratable-share calibration (IoMT 6%, OT 16%, IT 50%) mentioned in the master record is therefore *not* supported by this file; it must come from another Forescout publication or be dropped. What the report does support, qualitatively: the riskiest IoMT types in 2026 are medication dispensing systems, medical image printers, DICOM gateways, MRI scanners and healthcare workstations; healthcare runs legacy Windows on 35% of its OS-identified devices and special-purpose operating systems on 56%; medical image printers, DICOM gateways and medication dispensing systems are among the types most often on outdated firmware. This fits the idea that many clinical devices cannot be upgraded quickly, but it is not a measurement of vendor control.

## 4. Baradziej, "The cost of waiting" (2026)

A conceptual synthesis of four model families (Mosca inequality, expected-value and net-present-value, real options, risk prioritisation). Its main point: divergent recommendations trace to how CRQC arrival is represented, the discount rate, and whether interception ("harvest now, decrypt later") harm is treated as present-tense. It proposes no per-asset model. It supports our decision to report results under several arrival sets rather than one, and our choice not to discount.

## 5. ETSI TR 104 016

* Step 8 derives a migration priority from Mosca's X (shelf life), Y (migration time) and Z (collapse time); the priority is "a real number" whose calculation the enterprise chooses. It suggests one Z for all assets and points to the Global Risk Institute survey, noting a 10-year Z "can be reasonable". Our `rank_mosca` baseline follows this idea in its simplest form.
* It says several solutions with *different degrees of mitigation* may exist per vulnerability, that an acceptable level of risk should be chosen per asset, and that where no quantum-safe solution exists, alternatives such as insurance or accepting the risk may be needed. That is the action-selection problem this project formalises, stated qualitatively. It also lists the four standard risk responses (mitigate, accept, transfer, avoid).
* It treats end-of-life and refresh dates as inputs to X. A "replace at refresh" action is therefore consistent with the framework.
* It does not optimise under a budget and does not model shared controls.
