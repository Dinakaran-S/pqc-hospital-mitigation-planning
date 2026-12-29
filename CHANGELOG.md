# Changelog

## 0.4.1

- Bug fix: in `run_cell` (and the explorer's `buildActions`) the retention lifetime factor is now set before effectiveness scaling, so scaling is no longer undone. Lead over migrate-only is now 0.0 at zero effectiveness (was 0.015), 0.002 at 0.25, 0.015 at 0.5, 0.048 at 0.75; 0.108 at the assumed level is unchanged. Added `test_null_effectiveness_gives_no_lead`. Docs and explorer regenerated.

## 0.4.0 (2026-12-27)

- Model correction (Phase 1): harvest window "before_arrival" and in-transit/at-rest separation are now the default (`ModelOptions`); `LEGACY_OPTIONS` reproduces the earlier numbers. The optimizer's lead over migrate-only falls from 0.29 to 0.108. Benchmark renamed `hospmit-bench-v2`; v1 scores are not comparable.
- Stress tests (Phase 2): global sensitivity, shared-gateway sensitivity, correlated gateway failure, Shapley decomposition (`hospmit/phase2.py`).
- Fairness and solvers (Phase 3): menu-equipped ranking baselines labelled as our adaptation (`hospmit/fairness.py`), MILP status and gap, joint greedy scheduler, brute-force solver tests (`tests/test_solvers.py`). The `optimizer_wins_share` column was removed.
- Paper (Phase 4): `docs/paper.md`, `docs/assumptions.md`; `docs/manuscript.md` is superseded.
- Release (Phase 5): LICENSE and CITATION names, pinned `requirements-hospmit.txt`, CI workflow, `python -m hospmit.reproduce` now regenerates every table, figure and page, benchmark card `docs/benchmark.md`, planner count and complexity range corrected.

## 0.3.0 (2026-12-27)

- Shared (group) actions: gateways and segments with a fixed cost (`hospmit/shared.py`), a group-aware greedy planner, a "ranking plus gateway" baseline and an exact solver for disjoint groups. The master record's two constructed examples are unit tests.
- Independent Monte Carlo harm simulator (`hospmit/harm_sim.py`): continuous arrival, four harvest channels, perturbed action effects, CVaR95 and plan stability. It imports nothing from the planning code.
- Experiments (`hospmit/regime.py`): fan-out sweep, regret decomposition over three model features with Shapley attribution, regime map, gateway cost and effectiveness sensitivity. `python -m hospmit.reproduce` now writes `fanout.csv`, `fanout_summary.csv`, `lattice.csv`, `regime_map.csv`, `gateway_sensitivity.csv`.
- Week 1 closure notes: corrected `notes/day2_observations.md`, `notes/pqc_planner.md`, `notes/mosca.csv`, `notes/sizes.csv`, `notes/qars.md`, `notes/europol.md`, `notes/week1_summary.md`; `docs/prior_art.csv`; `docs/review_protocol.md`.
- `qars` planner: the QARS 2025 score (formulas and Table 2 example checked against the paper), with our field mapping documented. `notes/qars.md` now holds the exact formulas and the 2026 layer-specific summary. PQC Planner and the cost-of-delay definitions were also checked against their PDFs.
- Evidence check against supplied papers and data (`docs/evidence_check.md`): the Global Risk Institute range claim is corrected (2019 report verified at 12%-27%; 2024 and 2025 ranges are secondary and unverified), a `gri2025-v1` arrival set is added, HHS breach summary and a harvest-channel sensitivity (`results/harvest_sensitivity.csv`) are added, and a broad property-test suite (`tests/test_properties.py`) is added.
- README now leads with the action-aware planning system as the project's primary purpose.
- Fixed a wording error: only two of the ten surveyed endpoints are hospital sites.

## 0.2.0 (2026-12-27)

- `hospmit` package: exposure model, action and planner registries, exact multiple-choice knapsack optimizer, phased budgets and combined actions.
- Planners: defer, rank by risk, lifetime, weight, benefit per cost and Mosca margin, Europol-style and Europol-scored, AIVD-handbook, cost of delay, random, migrate-only optimum, greedy action, optimizer.
- Vendor control as "blocked" and "delayed" readings.
- CycloneDX CBOM healthcare property set (`hcbom:`), JSON Schema, adapter and `--enrich` command.
- Benchmark `hospmit-bench-v1` with sensitivity sweeps, short-horizon arrival set, seeded inventory generator `hospmit-inventory-v1.0` (golden hash test) and `python -m hospmit.reproduce`.
- Results page and interactive explorer (`docs/index.html`, `docs/explorer.html`), with a JavaScript port tested against Python.
- Provenance table for every parameter; no parameter is presented as measured unless it is.

## Unreleased
- Optional Lee head-to-head: `hospmit/lee_adapter.py`, `docs/lee_head_to_head.md`, `results/lee_head_to_head.csv`. Lee's code is not a dependency; mapping tests run without scipy.
