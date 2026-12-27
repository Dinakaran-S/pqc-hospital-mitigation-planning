# Action-Aware Post-Quantum Mitigation Planning for Hospital Cryptographic Inventories

**The primary purpose of this project is the action-aware planning system.** Most post-quantum prioritization methods rank assets and migrate them in order. A hospital cannot always do that: some assets are controlled by vendors and cannot migrate in time, and some of the cheapest protection comes from steps that are not migration at all (a gateway in front of a whole network zone, a compensating control, shorter data retention). This project treats mitigation as **choosing an action for every asset under a budget and vendor constraints**, solves that choice exactly, and evaluates it against ranking-based plans on a reproducible, open benchmark.

**Live pages:** [results](https://dinakaran-s.github.io/pqc-hospital-mitigation-planning/) · [interactive explorer](https://dinakaran-s.github.io/pqc-hospital-mitigation-planning/explorer.html) · [paper draft](docs/paper.md)

> **Read this first.** The planner and benchmark run on **synthetic** hospital inventories with **assumed** parameters. Every result is conditional on those assumptions and says nothing about any real hospital. The TLS survey further down is real but small (10 public endpoints, two of them hospitals). The paper is a working draft; no claim of novelty is made. See [`docs/literature.md`](docs/literature.md) for related work and verification status.

## The action-aware system in one picture

For each asset the planner picks one action: do nothing, compensate, reduce retention, hybridize, migrate, or put the asset behind a shared gateway or segment. It minimizes expected exposure to harvest-now-decrypt-later attacks within the budget. Vendor control is modelled two ways, "blocked" (the vendor-dependent actions are unavailable) and "delayed" (available after extra years); both are reported.

| Question | Answer in this repository |
|---|---|
| What can be chosen? | Eight per-asset actions plus gateway and segment shared actions (`pqcplan/model.py`, `pqcplan/shared.py`) |
| How is exposure measured? | Expected exposure over quantum-arrival scenarios (planner), and independently by a Monte Carlo harm simulator with harvest channels and CVaR95 (`pqcplan/harm_sim.py`) |
| How is the best plan found? | Exact multiple-choice knapsack, extended to fixed-charge shared actions for disjoint groups (`pqcplan/planners.py`, `pqcplan/shared.py`) |
| What is it compared with? | 17 registered planners: 3 action-aware (exact optimizer, greedy rule, optimizer without retention), the migrate-only optimum, 11 migrate-only rankings (including our mappings of QARS, Europol 2026, AIVD handbook and Shaw cost-of-delay), a do-nothing and a random reference; plus group-aware greedy and a "ranking plus gateway" rule for shared actions. Menu-equipped versions of the rankings are our adaptations (`pqcplan/fairness.py`) |
| Where does ranking fail? | Fan-out sweep, regret decomposition, regime map, gateway sensitivity (`docs/shared_actions.md`) |
| Can I plug in my own? | Yes: `@register_planner`, `register_action`, parameter overrides, a seeded benchmark and `python -m pqcplan.score` |

## Headline results (synthetic data, assumed parameters, conditional on them)

Main configuration (traffic recorded before quantum arrival only; in-transit and at-rest exposure separated), 25% budget, 30% of assets vendor-affected, 20 inventories of 60 assets. Details and intervals: [`docs/paper.md`](docs/paper.md), [`docs/assumptions.md`](docs/assumptions.md).

* **Base comparison.** The action-aware optimizer leaves 0.52 of the do-nothing exposure, against 0.63 for the best migrate-only plan and 0.64 to 0.73 for the published-score rankings (blocked reading; delayed is similar). The lead over migrate-only is 0.108 (95% bootstrap over inventories 0.101 to 0.116). An earlier version of the model credited whole-asset effectiveness and post-arrival traffic and reported a lead of 0.29; that was an error and is corrected ([`docs/phase1_results.md`](docs/phase1_results.md)).
* **Most of the lead over rankings is the menu, not the solver.** Rankings given the same menu (our adaptation, not the published methods) close 20 to 68% of their gap; the best remaining gap to the optimizer is 0.035. Exact solving adds 0.0007 over a greedy action-aware rule ([`docs/phase3_results.md`](docs/phase3_results.md)). Win counts against baselines are not used as evidence: an exact solver cannot lose on its own model.
* **The lead depends on how well non-migration actions work.** It falls to 0.028 at half the assumed effectiveness and 0.016 at a quarter. With 19 inputs varied together (2,000 draws) it is at least 0.02 in 73% of draws, and in 38% when compensate and hybridize both work at half the assumed level or less. It declines gradually; there is no sharp threshold. The in-transit share, which we assumed, matters as much as any action parameter ([`docs/phase2_results.md`](docs/phase2_results.md)).
* **Shared gateways are a conditional benefit.** With zones of 10 assets the shared-aware optimum leaves 0.38, group-aware greedy 0.45, ranking 0.65 (independent simulator: 0.40, 0.54, 0.76). Over 400 draws the gateway's extra lead is at least 0.02 in 50% of draws and below 0.005 in 43%, and it is decided by the gateway's price and effectiveness, which are unmeasured. If a gateway can fail, a naive shared plan can be worse than no gateway ([`docs/phase2_results.md`](docs/phase2_results.md), [`docs/shared_actions.md`](docs/shared_actions.md)).
* **Timing (secondary).** With a yearly cap on starts, optimize-then-schedule loses to ranking only if the scheduler is greedy; with an optimal scheduler it does not, and choosing action and start year jointly still helps ([`docs/phase3_results.md`](docs/phase3_results.md)).
* **Lee's time-indexed planner.** His plans are the only executable schedules in that comparison, the comparison is not like-for-like, and it was run before the model correction. It is not a claim to beat his planner ([`docs/lee_head_to_head.md`](docs/lee_head_to_head.md)).
* **Limits.** The independent simulator shares action delays, effectiveness values and the transit-share assumption with the planner. All parameters are assumptions and none has been measured or elicited; the main missing inputs are control effectiveness, the in-transit share, and gateway prices and failure rates.

## What is here

| Part | What it gives you |
|---|---|
| `pqcplan/` | **The action-aware system:** exposure model, action and planner registries, exact optimizer, shared actions, independent harm simulator, experiments, phased budgets, vendor readings |
| Benchmark `pqcplan-bench-v2` ([`docs/benchmark.md`](docs/benchmark.md)) | Seeded synthetic inventory generator (golden-hash test), sensitivity sweeps, short-horizon arrival set, one command to reproduce everything |
| CBOM adapter | A healthcare property set (`hcbom:`) for CycloneDX CBOM, a JSON Schema, and `python -m pqcplan.cbom --enrich` |
| Pages | Static results page and an in-browser explorer (JavaScript port, tested against Python) |
| `elicitation/` | Questionnaire, invitation draft and a script that turns expert answers into parameter overrides |
| `docs/review_protocol.md` | Draft scoping-review protocol for interim controls on non-migratable assets |
| Supporting evidence | The original TLS and certificate survey (`src/`, `data/`) and an ML-KEM (liboqs) benchmark, which motivate the problem and ground the cost assumptions |

## Quick start

```powershell
pip install -r requirements-pqcplan.txt   # pinned versions
pip install -e .
python -m pytest -q                 # all tests
python -m pqcplan.score             # compare planners on the benchmark
python -m pqcplan.reproduce         # ONE command: every CSV, figure, the explorer and results page (about 12 min)
python -m pqcplan.reproduce --core-only   # benchmark tables and figures only
```

## Add your own planner or action

Planners and actions register by name, so another group can score a new idea on the same seeded benchmark:

```python
# my_planner.py
from pqcplan.registry import register_planner
from pqcplan.planners import make_plan, defer_choices

@register_planner("my_planner")
def my_planner(problem, budget, rng):
    return make_plan("my_planner", defer_choices(problem.options))   # replace with your logic
```

```powershell
python -m pqcplan.score --planner my_planner:my_planner
```

To use your own parameter values instead of the assumed defaults, see [`docs/parameter_elicitation.md`](docs/parameter_elicitation.md) and `python -m pqcplan.params FILE`. Where every parameter comes from: [`results/parameters.md`](results/parameters.md).

## Documentation

- [`docs/paper.md`](docs/paper.md): the current paper draft; [`docs/assumptions.md`](docs/assumptions.md): every assumption in one table; [`docs/benchmark.md`](docs/benchmark.md): benchmark card
- [`docs/phase1_results.md`](docs/phase1_results.md), [`phase2`](docs/phase2_results.md), [`phase3`](docs/phase3_results.md): model correction, stress tests, fairness and solver checks
- [`docs/mitigation_model.md`](docs/mitigation_model.md): the model, actions and results
- [`docs/shared_actions.md`](docs/shared_actions.md): gateways and segments, the independent simulator, where ranking fails
- [`docs/timeline.md`](docs/timeline.md): phased budgets and start years
- [`docs/lee_head_to_head.md`](docs/lee_head_to_head.md): comparison with Lee's time-indexed planner, with the differences listed
- [`docs/baselines.md`](docs/baselines.md): every baseline and where it comes from
- [`docs/cbom_healthcare_property_set.md`](docs/cbom_healthcare_property_set.md): the CBOM property set
- [`docs/literature.md`](docs/literature.md), [`docs/prior_art.csv`](docs/prior_art.csv), [`docs/resources.md`](docs/resources.md): sources, with verification status
- [`docs/review_protocol.md`](docs/review_protocol.md): scoping-review protocol (draft)
- `docs/manuscript.md`: superseded earlier draft, kept for history (quotes the pre-correction numbers)

## Repository structure

```text
.
├── pqcplan/        # THE ACTION-AWARE SYSTEM (model, planners, shared actions, harm simulator, experiments, benchmark, CBOM adapter)
├── schemas/        # JSON Schema for the hcbom: property set
├── examples/       # CBOM and parameter-override examples
├── elicitation/    # expert questionnaire kit
├── results/        # generated by `python -m pqcplan.reproduce`
├── docs/           # documentation, results page, explorer, manuscript drafts
├── scripts/        # page and manuscript builders
├── tests/
├── .github/        # CI (tests on Linux and Windows; reproduce check)
├── src/            # original survey and ML-KEM benchmark scripts
├── data/           # raw SSLyze JSON and processed CSVs
└── notes/          # research and data-reconciliation notes
```

## Research questions

1. How do baseline migration plans compare with an action-aware mitigation plan?
2. How does residual exposure change as the budget and the vendor-controlled share change?
3. How sensitive are the results to assumptions about quantum arrival dates and action effectiveness?

## Open items

- Replace assumed parameters with expert-elicited or measured values (kit in `elicitation/`).
- Validate on at least one real CBOM from a healthcare setting.
- A faithful PQC Planner and QARS reimplementation (our baselines are mappings, not reproductions).
- Re-run the Lee comparison in the corrected model and on a shared benchmark.
- Register the `hcbom:` property prefix with the CycloneDX community.
- Complete the literature search and format the manuscript for a venue.

## Technology

Python 3.12 or newer (results produced on 3.13), NumPy; SciPy for the time-indexed MILP and the phase 2 and 3 analyses; optional matplotlib; pytest; SSLyze 7.0.1 and Cryptography 51.0.1 for the survey; liboqs for the ML-KEM benchmark.

## Supporting evidence: exploratory TLS and certificate survey

### Dataset

The exploratory survey contains 10 primary public-facing endpoints across five sectors:

| Sector | Endpoints |
|---|---:|
| Big Tech | 2 |
| Banking | 2 |
| Universities | 2 |
| Government | 2 |
| Hospitals | 2 |
| **Total** | **10** |

The raw directory also preserves supplemental scans, including an Apollo recheck and an earlier AIIMS exam-portal scan. These are not additional primary endpoints in the processed 10-site inventory.

### Processed files

**`data/processed/sites.csv`**

Contains endpoint-level observations, including:

- Scan timestamps
- Endpoint and sector
- Resolved IP addresses
- TLS version support
- Hybrid post-quantum key-exchange detection
- Detection method and notes

**`data/processed/certs.csv`**

Contains certificate-level observations, including:

- Endpoint
- Server deployment and certificate deployment
- Chain position and inferred certificate role
- Public-key type and size
- Signature algorithm
- Subject and issuer
- Validity dates
- Self-issued status

### Reproducing the processed inventory

#### Step 1: Clone the repository

```powershell
git clone https://github.com/Dinakaran-S/pqc-hospital-mitigation-planning.git
cd pqc-hospital-mitigation-planning
```

#### Step 2: Create and activate a virtual environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

#### Step 3: Install dependencies

```powershell
pip install -r requirements.txt
```

#### Step 4: Rebuild the processed CSV files

```powershell
python src/clean_inventory.py
```

This processes the included raw SSLyze JSON files. It does not perform fresh network scans.

### Preliminary observations

The selected 10-endpoint inventory recorded:

- TLS 1.3 support on 9 of 10 endpoints.
- TLS 1.2 support on 9 of 10 endpoints.
- Hybrid PQ key exchange detected on 5 of 10 endpoints.
- TLS 1.0 acceptance on 2 of 10 endpoints.
- TLS 1.1 acceptance on 2 of 10 endpoints.

These are observations from the collected scans, not permanent configuration claims.

## Ethics and limitations

- Only publicly accessible TLS endpoints were examined.
- No intrusion, exploitation, or access to private systems was performed.
- The sample is small and exploratory, not statistically representative.
- Public-facing endpoints do not represent an organization's entire infrastructure.
- The survey provides no direct evidence about internal hospital systems, electronic health records, PACS, or medical devices.
- Hybrid key-exchange detection does not establish that an entire organization is PQC-ready.
- Certificate signatures and TLS key exchange are separate cryptographic functions.
- Hosting-provider attribution has not been verified; IP or certificate clues alone are insufficient to establish ownership.
- Results describe observations at scan time and may change.

## Supporting evidence: ML-KEM benchmark

The repository includes a reproducible ML-KEM implementation benchmark using liboqs.

See [ML-KEM Benchmark Methodology](docs/mlkem_benchmark_methodology.md) for the native build configuration, experimental methodology, benchmark results, limitations, and reproduction instructions.

## Citation and licence

Cite this work with [`CITATION.cff`](CITATION.cff) (GitHub shows a "Cite this repository" button). Code is under the licence in [`LICENSE`](LICENSE); data terms are in [`DATA_LICENSE.md`](DATA_LICENSE.md). Release notes: [`CHANGELOG.md`](CHANGELOG.md).

This project is an academic research prototype for studying post-quantum mitigation planning. It is not a production security scanner or a certification of organizational security.
