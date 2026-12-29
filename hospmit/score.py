"""One-command benchmark scoring.

    python -m pqcplan.score                       # score all registered planners
    python -m pqcplan.score --planner pkg.mod:fn  # also score your planner
    python -m pqcplan.score --out results/scores.csv

`--planner` takes module:attribute, where the attribute is a function
(problem, budget, rng) -> Plan (see pqcplan.registry for the contract).
Planners passed this way are scored under the attribute's name and are not
added to the registry.
"""

import argparse
import csv
import importlib
from pathlib import Path

from .benchmark import BENCH_ID, score_planners, summarise_scores


def load_planner(spec):
    module, _, attr = spec.partition(":")
    if not attr:
        raise SystemExit(f"--planner must look like module:function, got {spec!r}")
    return attr, getattr(importlib.import_module(module), attr)


def write_csv(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--planner", action="append", default=[],
                        help="extra planner as module:function (repeatable)")
    parser.add_argument("--out", default=None, help="write summary CSV here")
    args = parser.parse_args(argv)
    extra = dict(load_planner(s) for s in args.planner)
    rows = score_planners(extra_planners=extra)
    summary = summarise_scores(rows)
    print(f"{BENCH_ID} (synthetic inventories; lower is better)")
    print(f"{'method':24s}{'mean rel. exposure':>20s}{'mean regret':>14s}")
    for r in summary:
        print(f"{r['method']:24s}{r['mean_relative_exposure']:20.4f}{r['mean_regret_vs_best']:14.4f}")
    if args.out:
        write_csv(args.out, summary)
        print("Wrote", args.out)
    return summary


if __name__ == "__main__":
    main()
