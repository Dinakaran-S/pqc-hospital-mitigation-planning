"""Turn expert-elicitation responses into parameter-override files.

    python -m pqcplan.elicit elicitation/responses.csv OUT_DIR

Input CSV columns: respondent_id, role, action, parameter, low, likely, high
(other columns are ignored). `action` is a model action name, or `vendor`
for the vendor delay. `parameter` is one of cost_factor, effectiveness,
delay_years, lifetime_factor (for vendor: delay_years).

Output: overrides_low.json, overrides_likely.json, overrides_high.json
(median across respondents of each statistic, loadable by
`python -m pqcplan.params`) and summary.csv. "low" and "high" are raw values:
for effectiveness, low means LESS effective; for cost and delay, low means
cheaper or faster. Run all three; do not average them.
Fewer than 3 respondents are reported, not hidden: the provenance string says n.
"""
import csv
import json
import statistics
import sys
from pathlib import Path

from .params import apply_overrides

PARAMS = ("cost_factor", "effectiveness", "delay_years", "lifetime_factor")
STATS = ("low", "likely", "high")


def load(path):
    rows = []
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if not r.get("action") or not r.get("parameter"):
                continue
            if all((r.get(s) or "").strip() == "" for s in STATS):
                continue
            rows.append(r)
    return rows


def aggregate(rows):
    """Return {(action, parameter): {stat: median, 'n': respondents}}."""
    cells = {}
    for r in rows:
        key = (r["action"].strip(), r["parameter"].strip())
        if key[1] not in PARAMS:
            raise ValueError(f"unknown parameter {key[1]!r} (allowed: {PARAMS})")
        bucket = cells.setdefault(key, {s: [] for s in STATS} | {"who": set()})
        bucket["who"].add(r.get("respondent_id", "?"))
        for s in STATS:
            v = (r.get(s) or "").strip()
            if v != "":
                bucket[s].append(float(v))
    out = {}
    for key, b in cells.items():
        out[key] = {s: statistics.median(b[s]) for s in STATS if b[s]}
        out[key]["n"] = len(b["who"])
    return out


def to_overrides(agg, stat, label):
    spec = {"actions": {}}
    for (action, param), v in sorted(agg.items()):
        if stat not in v:
            continue
        prov = f"elicited: median of {v['n']} respondent(s), {stat} estimate; {label}"
        if action == "vendor":
            spec["vendor"] = {"mode": "delayed", "delay_years": v[stat]}
            continue
        entry = spec["actions"].setdefault(action, {})
        entry[param] = v[stat]
        entry["provenance"] = prov
    apply_overrides(spec)          # validates names and ranges; raises on bad input
    return spec


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    agg = aggregate(load(argv[0]))
    out = Path(argv[1])
    out.mkdir(parents=True, exist_ok=True)
    label = f"source file {Path(argv[0]).name}"
    for stat in STATS:
        with open(out / f"overrides_{stat}.json", "w", encoding="utf-8") as f:
            json.dump(to_overrides(agg, stat, label), f, indent=2)
            f.write("\n")
    with open(out / "summary.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["action", "parameter", "n_respondents", "low", "likely", "high"])
        for (a, p), v in sorted(agg.items()):
            w.writerow([a, p, v["n"], v.get("low", ""), v.get("likely", ""), v.get("high", "")])
    small = [f"{a}.{p} (n={v['n']})" for (a, p), v in agg.items() if v["n"] < 3]
    print(f"Wrote 3 override files and summary.csv to {out}")
    if small:
        print("WARNING: fewer than 3 respondents for:", ", ".join(small))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
