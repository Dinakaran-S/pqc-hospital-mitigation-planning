"""Results must not depend on Python's per-process string hash order."""
import subprocess
import sys
from pathlib import Path

CODE = """
import numpy as np
from hospmit.inventory import generate_inventory
from hospmit.model import VendorPolicy, full_migration_cost, make_problem
from hospmit.shared import build_shared_problem, make_groups, solve_shared_exact
out = []
for seed in range(6):
    assets = generate_inventory(40, seed=seed, vendor_blocked_share=0.3)
    pr = make_problem(assets, vendor=VendorPolicy("blocked"))
    sp = build_shared_problem(pr, make_groups(assets, 10))
    for frac in (0.1, 0.25, 0.5):
        plan = solve_shared_exact(sp, int(frac * full_migration_cost(assets)))
        out.append((round(plan.exposure, 9), sorted(plan.bought),
                    sorted(plan.choices.items())))
print(repr(out))
"""


FAIL_CODE = """
from hospmit.phase2 import failure_experiment, shared_sensitivity
print(repr(failure_experiment(qs=(0.25,), seeds=(0, 1, 2))))
print(repr(shared_sensitivity(n=12, seed=0)))
"""


def _run(hashseed, code=CODE):
    env = {"PYTHONHASHSEED": str(hashseed), "PYTHONPATH": str(Path(__file__).resolve().parent.parent)}
    return subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True, check=True).stdout


def test_shared_exact_solver_is_independent_of_hash_seed():
    assert _run(1) == _run(2) == _run(3)


def test_failure_and_shared_experiments_are_independent_of_hash_seed():
    assert _run(1, FAIL_CODE) == _run(2, FAIL_CODE) == _run(3, FAIL_CODE)


def test_normalise_line_endings_rewrites_crlf(tmp_path):
    from hospmit.reproduce import normalise_line_endings
    (tmp_path / "results").mkdir()
    (tmp_path / "docs").mkdir()
    f = tmp_path / "results" / "x.csv"
    f.write_bytes(b"a,b\r\n1,2\r\n")
    normalise_line_endings(tmp_path)
    assert f.read_bytes() == b"a,b\n1,2\n"
