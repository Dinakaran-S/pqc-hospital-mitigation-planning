"""Reproduce results/phase1_*.csv. Run from the repo root: python scripts/run_phase1.py"""
import csv, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pqcplan import phase1

JOBS = {
    "phase1_window_channel.csv": phase1.window_channel,
    "phase1_breakeven_by_config.csv": phase1.breakeven_by_config,
    "phase1_horizon.csv": phase1.horizon,
    "phase1_cost_rounding.csv": phase1.cost_rounding,
    "phase1_signature.csv": phase1.signature,
    "phase1_credit_audit.csv": phase1.credit_audit,
}
for name, fn in JOBS.items():
    rows = fn()
    with open(os.path.join("results", name), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print("wrote", name, len(rows), "rows")
