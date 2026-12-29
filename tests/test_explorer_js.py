"""The browser explorer's JavaScript port must match the Python model."""
import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from hospmit.benchmark import run_cell
from hospmit.inventory import generate_inventory

ROOT = Path(__file__).resolve().parent.parent
CASES = [
    {"seed": 0, "budget_fraction": 0.25, "vendor_mode": "blocked"},
    {"seed": 1, "budget_fraction": 0.10, "vendor_mode": "delayed", "vendor_delay": 2.0},
    {"seed": 2, "budget_fraction": 0.50, "vendor_mode": "blocked", "arrival_shift": -3.0},
    {"seed": 3, "budget_fraction": 0.25, "vendor_mode": "delayed", "effectiveness_scale": 0.25},
    {"seed": 4, "budget_fraction": 0.15, "vendor_mode": "blocked", "scenario_set": "short-v1"},
    {"seed": 5, "budget_fraction": 0.25, "vendor_mode": "blocked", "harvest_window": "all", "channel_aware": False},
    {"seed": 6, "budget_fraction": 0.25, "vendor_mode": "delayed", "harvest_window": "all"},
    {"seed": 7, "budget_fraction": 0.25, "vendor_mode": "blocked", "channel_aware": False},
]
NAMES = ["defer_all", "rank_risk", "migrate_only_optimal", "optimizer"]


def asset_json(assets):
    return [{"id": a.asset_id, "cat": a.category, "role": a.role, "life": a.data_lifetime_years, "weight": a.weight,
             "complexity": a.complexity, "vendor_blocked": a.vendor_blocked,
             "floor": a.retention_floor_years} for a in assets]


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_js_matches_python(tmp_path):
    jobs, expected = [], []
    for c in CASES:
        c = dict(c)
        seed = c.pop("seed")
        plans, budget, _ = run_cell(c, seed, NAMES)
        expected.append({"budget": budget, **{p.method: [p.cost, p.exposure] for p in plans}})
        assets = generate_inventory(60, seed, 0.30)
        jobs.append({"assets": asset_json(assets), "bf": c["budget_fraction"],
                     "p": {"setName": c.get("scenario_set", "central-v1"), "shift": c.get("arrival_shift", 0.0),
                           "effScale": c.get("effectiveness_scale", 1.0), "retention": 0.5,
                           "mode": c["vendor_mode"], "delay": c.get("vendor_delay", 4.0),
                           "window": c.get("harvest_window", "before_arrival"),
                           "channel": c.get("channel_aware", True)}})
    (tmp_path / "jobs.json").write_text(json.dumps(jobs))
    script = (
        "const c=require(process.argv[1]);const jobs=JSON.parse(require('fs').readFileSync(process.argv[2]));"
        "console.log(JSON.stringify(jobs.map(j=>{const r=c.planAll(j.assets,j.p,j.bf);"
        "const o={budget:r.budget};r.plans.forEach(p=>o[p.method]=[p.cost,p.exposure]);return o;})));")
    out = subprocess.run(["node", "-e", script, str(ROOT / "scripts" / "explorer_core.js"), str(tmp_path / "jobs.json")],
                         capture_output=True, text=True, check=True).stdout
    got = json.loads(out)
    for e, g in zip(expected, got):
        assert e["budget"] == g["budget"]
        for n in NAMES:
            assert e[n][0] == g[n][0], (n, e[n], g[n])
            assert abs(e[n][1] - g[n][1]) < 1e-6, (n, e[n], g[n])
