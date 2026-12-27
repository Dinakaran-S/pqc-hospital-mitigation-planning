import ast
from pathlib import Path

import numpy as np
import pytest

from pqcplan.harm_sim import cvar, evaluate_plans
from pqcplan.inventory import generate_inventory

ROOT = Path(__file__).resolve().parent.parent / "pqcplan"


def test_simulator_is_independent_of_planning_code():
    tree = ast.parse((ROOT / "harm_sim.py").read_text())
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            imported.add((node.module or "") if node.level == 0 else "." + (node.module or ""))
        elif isinstance(node, ast.Import):
            imported.update(n.name for n in node.names)
    assert not any(m.startswith(".") or m.startswith("pqcplan") for m in imported), imported


def _plans(assets):
    defer = {a.asset_id: "defer" for a in assets}
    mig = {a.asset_id: ("migrate" if a.role == "kex" else "migrate_sig") for a in assets}
    return {"defer": defer, "migrate_all": mig}


def test_defer_is_baseline_and_migrating_everything_helps():
    assets = generate_inventory(20, seed=0, vendor_blocked_share=0.0)
    res = evaluate_plans(assets, _plans(assets), runs=300, seed=1)
    assert res["defer"]["rel"] == pytest.approx(1.0)
    assert res["migrate_all"]["rel"] < 0.6
    assert res["migrate_all"]["cvar95"] < res["defer"]["cvar95"]


def test_reproducible_from_seed():
    assets = generate_inventory(15, seed=2)
    a = evaluate_plans(assets, _plans(assets), runs=200, seed=5)
    b = evaluate_plans(assets, _plans(assets), runs=200, seed=5)
    assert a == b


def test_gateway_does_not_protect_at_rest_data():
    assets = [a for a in generate_inventory(40, seed=3) if a.category == "backup_replica"][:3]
    assert assets
    plans = {
        "defer": {a.asset_id: "defer" for a in assets},
        "gw": {a.asset_id: "via:Z00:gateway" for a in assets},
        "mig": {a.asset_id: "migrate" for a in assets},
    }
    res = evaluate_plans(assets, plans, runs=400, seed=0, delayed_vendor=True)
    # backup/at-rest dominated assets: a gateway helps little, migration helps much more
    assert res["gw"]["rel"] > res["mig"]["rel"] + 0.2


def test_blocked_vendor_action_has_no_effect_when_not_delayed():
    assets = generate_inventory(30, seed=4, vendor_blocked_share=1.0)
    plans = {"defer": {a.asset_id: "defer" for a in assets},
             "mig": {a.asset_id: ("migrate" if a.role == "kex" else "migrate_sig") for a in assets}}
    res = evaluate_plans(assets, plans, runs=200, seed=0, delayed_vendor=False)
    assert res["mig"]["rel"] == pytest.approx(1.0)


def test_cvar_at_least_mean():
    x = np.random.default_rng(0).random(1000)
    assert cvar(x) >= x.mean()
