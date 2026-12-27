# Action-Aware Post-Quantum Mitigation Planning for Hospital Cryptographic Inventories

**The primary purpose of this project is the action-aware planning system.** Most post-quantum prioritization methods rank assets and migrate them in order. A hospital cannot always do that: some assets are controlled by vendors and cannot migrate in time, and some of the cheapest protection comes from steps that are not migration at all (a gateway in front of a whole network zone, a compensating control, shorter data retention). This project treats mitigation as **choosing an action for every asset under a budget and vendor constraints**, solves that choice exactly, and evaluates it against ranking-based plans on a reproducible, open benchmark.

**Live pages:** [results](https://dinakaran-s.github.io/pqc-hospital-mitigation-planning/) · [interactive explorer](https://dinakaran-s.github.io/pqc-hospital-mitigation-planning/explorer.html) · [manuscript draft](docs/manuscript.md)

> **Read this first.** The planner and benchmark run on **synthetic** hospital inventories with **assumed** parameters. Every result is conditional on those assumptions and says nothing about any real hospital. The TLS survey further down is real but small (10 public endpoints, two of them hospitals). The paper is a working draft; no claim of novelty is made. See [`docs/literature.md`](docs/literature.md) for related work and verification status.

## The action-aware system in one picture

For each asset the planner picks one action: do nothing, compensate, reduce retention, hybridize, migrate, or put the asset behind a shared gateway or segment. It minimizes expected exposure to harvest-now-decrypt-later attacks within the budget. Vendor control is modelled two ways, "blocked" (the vendor-dependent actions are unavailable) and "delayed" (available after extra years); both are reported.

| Question | Answer in this repository |
|---|---|
| What can be chosen? | Eight per-asset actions plus gateway and segment shared actions (`pqcplan/model.py`, `pqcplan/shared.py`) |
| How is exposure measured? | Expected exposure over quantum-arrival scenarios (planner), and independently by a Monte Carlo harm simulator with harvest channels and CVaR95 (`pqcplan/harm_sim.py`) |
| How is the best plan found? | Exact multiple-choice knapsack, extended to fixed-charge shared actions for disjoint groups (`pqcplan/planners.py`, `pqcplan/shared.py`) |
| What is it compared with? | 17 single-action planners including QARS, Europol 2026 and AIVD handbook scoring, a cost-of-delay planner, a migrate-only optimum, plus group-aware greedy and a "ranking plus gateway" rule |
| Where does ranking fail? | Fan-out sweep, regret decomposition, regime map, gateway sensitivity (`docs/shared_actions.md`) |
| Can I plug in my own? | Yes: `@register_planner`, `register_action`, parameter overrides, a seeded benchmark and `python -m pqcplan.score` |

## Headline results (synthetic data, assumed parameters)

* At a 25% budget with 30% of assets vendor-affected, the action-aware optimizer leaves about 0.28 of the do-nothing exposure, against 0.57 to 0.69 for ranking and migrate-only plans. The gain comes mainly from allowing actions other than migration, not from better ordering or exact solving, and it shrinks if those actions are much less effective than assumed ([`docs/mitigation_model.md`](docs/mitigation_model.md)).
* With shared gateways (zones of 10 assets), the shared-aware optimum leaves about 0.12, group-aware greedy 0.26, and ranking 0.59. On the independent simulator the same plans score 0.27, 0.41 and 0.70: the planner is optimistic because the simulator knows a gateway does not protect stolen at-rest data, but the ordering of methods is unchanged.
* **This depends on assumed gateway cost and effectiveness.** If the gateway costs 8 times the assumed price, or protects only 30%, shared actions add nothing in these runs. Real quotes and expert-elicited values are the main missing input. Details and caveats: [`docs/shared_actions.md`](docs/shared_actions.md).
* **Timing does not undo the lead.** With the budget arriving over six yearly tranches the optimizer's exposure rises from 0.28 to 0.31 but stays far below ranked migrate-only plans (0.61); choosing start years jointly with actions adds only a few percent ([`docs/timeline.md`](docs/timeline.md)).
* **Head-to-head with Lee's time-indexed planner** (run on his own synthetic inventories): his plans are the only ones that respect staffing, window, RTO and precedence limits, so ours are not deployable schedules under his model. On our simulator and on his metric the two answer different questions, so this is not a claim to beat his planner ([`docs/lee_head_to_head.md`](docs/lee_head_to_head.md)).
* **How to read these.** The ranking baselines can only migrate, so the headline gap is mostly a difference in menu, not in solver. The exact optimizer is scored on its own model, so its wins are expected. The independent simulator reuses the planner's action parameters. After an independent review these limits are written out in [`docs/mitigation_model.md`](docs/mitigation_model.md), [`docs/shared_actions.md`](docs/shared_actions.md) and [`docs/lee_head_to_head.md`](docs/lee_head_to_head.md).
* **The lead depends on how well the non-migration actions really work.** With effectiveness drawn from priors, the optimizer's plan keeps a large lead when those actions work as assumed or somewhat worse, but loses to migrate-only at roughly half the assumed effectiveness; planning under the prior softens the loss ([`docs/effectiveness_priors.md`](docs/effectiveness_priors.md)).

## What is here

| Part | What it gives you |
|---|---|
| `pqcplan/` | **The action-aware system:** exposure model, action and planner registries, exact optimizer, shared actions, independent harm simulator, experiments, phased budgets, vendor readings |
| Benchmark `pqcplan-bench-v1` | Seeded synthetic inventory generator (golden-hash test), sensitivity sweeps, short-horizon arrival set, one command to reproduce everything |
| CBOM adapter | A healthcare property set (`hcbom:`) for CycloneDX CBOM, a JSON Schema, and `python -m pqcplan.cbom --enrich` |
| Pages | Static results page and an in-browser explorer (JavaScript port, tested against Python) |
| `elicitation/` | Questionnaire, invitation draft and a script that turns expert answers into parameter overrides |
| `docs/review_protocol.md` | Draft scoping-review protocol for interim controls on non-migratable assets |
| Supporting evidence | The original TLS and certificate survey (`src/`, `data/`) and an ML-KEM (liboqs) benchmark, which motivate the problem and ground the cost assumptions |

## Quick start

```powershell
pip install -r requirements-pqcplan.txt
python -m pytest -q                 # all tests
python -m pqcplan.score             # compare planners on the benchmark
python -m pqcplan.reproduce         # regenerate results/ (CSVs, figures, manifest)
python scripts/build_site.py        # rebuild docs/index.html
python scripts/build_explorer.py    # rebuild docs/explorer.html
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

- [`docs/mitigation_model.md`](docs/mitigation_model.md): the model, actions and results
- [`docs/shared_actions.md`](docs/shared_actions.md): gateways and segments, the independent simulator, where ranking fails
- [`docs/timeline.md`](docs/timeline.md): phased budgets and start years
- [`docs/lee_head_to_head.md`](docs/lee_head_to_head.md): comparison with Lee's time-indexed planner, with the differences listed
- [`docs/baselines.md`](docs/baselines.md): every baseline and where it comes from
- [`docs/cbom_healthcare_property_set.md`](docs/cbom_healthcare_property_set.md): the CBOM property set
- [`docs/literature.md`](docs/literature.md), [`docs/prior_art.csv`](docs/prior_art.csv), [`docs/resources.md`](docs/resources.md): sources, with verification status
- [`docs/review_protocol.md`](docs/review_protocol.md): scoping-review protocol (draft)
- [`docs/manuscript.md`](docs/manuscript.md): assembled paper draft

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
- Build a time-indexed model (bridge with a gateway until the vendor patch arrives) and a faithful PQC Planner reimplementation.
- Compare with timing-based planners (for example Lee's `open_pqc_transition_planner`) on a shared benchmark.
- Register the `hcbom:` property prefix with the CycloneDX community.
- Complete the literature search and format the manuscript for a venue.

## Technology

Python 3.14, NumPy, optional matplotlib, pytest; SSLyze 7.0.1 and Cryptography 51.0.1 for the survey; liboqs for the ML-KEM benchmark.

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
