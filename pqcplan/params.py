"""Override model parameters from a JSON file (for real or elicited values).

    python -m pqcplan.params examples/parameter_overrides.json

Results are labelled "custom parameters" and are NOT benchmark-v1 scores:
benchmark v1 fixes the assumed defaults so scores stay comparable.

File format (every key optional):
{
  "actions": {"hybridize": {"cost_factor": 0.35, "effectiveness": 0.9,
                            "delay_years": 2.5, "provenance": "who/when/how"}},
  "scenarios": [{"name": "early", "arrival_year": 10, "probability": 1.0}],
  "vendor": {"mode": "delayed", "delay_years": 3}
}
"""

import json
import math
import sys
from dataclasses import replace

import numpy as np

from .model import SCENARIOS, Scenario, VendorPolicy, full_migration_cost, make_problem
from .registry import default_actions

ALLOWED = {"cost_factor", "effectiveness", "delay_years", "lifetime_factor",
           "retroactive", "provenance"}


class ParamError(ValueError):
    pass


def apply_overrides(spec, actions=None, scenarios=SCENARIOS):
    """Return (actions, scenarios, vendor) with `spec` applied. Validates ranges."""
    actions = tuple(actions) if actions is not None else default_actions()
    by_name = {a.name: a for a in actions}
    for name, fields in spec.get("actions", {}).items():
        if name not in by_name:
            raise ParamError(f"unknown action: {name}")
        unknown = set(fields) - ALLOWED
        if unknown:
            raise ParamError(f"{name}: unknown fields {sorted(unknown)}")
        action = replace(by_name[name], **fields)
        if action.cost_factor < 0 or not 0 <= action.effectiveness <= 1 \
                or not 0 <= action.lifetime_factor <= 1 or action.delay_years < 0:
            raise ParamError(f"{name}: value out of range")
        by_name[name] = action
    actions = tuple(by_name[a.name] for a in actions)

    if "scenarios" in spec:
        scenarios = tuple(Scenario(s["name"], float(s["arrival_year"]), float(s["probability"]))
                          for s in spec["scenarios"])
        if not math.isclose(sum(s.probability for s in scenarios), 1.0, abs_tol=1e-6):
            raise ParamError("scenario probabilities must sum to 1")
        if any(s.arrival_year <= 0 for s in scenarios):
            raise ParamError("arrival_year must be positive")
    v = spec.get("vendor", {})
    vendor = VendorPolicy(v.get("mode", "blocked"), float(v.get("delay_years", 4.0)))
    return actions, scenarios, vendor


def main(argv):
    if len(argv) != 1:
        print(__doc__)
        return 2
    from .inventory import generate_inventory
    from .planners import run_planners
    with open(argv[0], encoding="utf-8") as f:
        spec = json.load(f)
    actions, scenarios, vendor = apply_overrides(spec)
    totals = {}
    seeds = range(20)
    for seed in seeds:
        assets = generate_inventory(60, seed, 0.30)
        problem = make_problem(assets, actions, scenarios, vendor)
        budget = int(0.25 * full_migration_cost(assets))
        ref = sum(o[0].exposure for o in problem.options.values())
        for p in run_planners(problem, budget, np.random.default_rng(1000 + seed)):
            totals.setdefault(p.method, []).append(p.exposure / ref)
    print(f"CUSTOM PARAMETERS (not pqcplan-bench-v1), vendor={vendor.mode}, "
          f"synthetic inventories, budget 25%")
    for name, vals in sorted(totals.items(), key=lambda kv: np.mean(kv[1])):
        print(f"{name:24s}{np.mean(vals):8.4f}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
