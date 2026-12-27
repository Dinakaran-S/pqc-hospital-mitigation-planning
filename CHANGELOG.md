# Changelog

## 0.2.0 (2026-12-27)

- `pqcplan` package: exposure model, action and planner registries, exact multiple-choice knapsack optimizer, phased budgets and combined actions.
- Planners: defer, rank by risk, lifetime, weight, benefit per cost and Mosca margin, Europol-style and Europol-scored, AIVD-handbook, cost of delay, random, migrate-only optimum, greedy action, optimizer.
- Vendor control as "blocked" and "delayed" readings.
- CycloneDX CBOM healthcare property set (`hcbom:`), JSON Schema, adapter and `--enrich` command.
- Benchmark `pqcplan-bench-v1` with sensitivity sweeps, short-horizon arrival set, seeded inventory generator `pqcplan-inventory-v1.0` (golden hash test) and `python -m pqcplan.reproduce`.
- Results page and interactive explorer (`docs/index.html`, `docs/explorer.html`), with a JavaScript port tested against Python.
- Provenance table for every parameter; no parameter is presented as measured unless it is.
