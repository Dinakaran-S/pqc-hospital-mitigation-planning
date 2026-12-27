"""Build docs/index.html, a self-contained results page, from results/*.csv.

Run after `python -m pqcplan.reproduce`:  python scripts/build_site.py
The page embeds the data it shows, so it works offline and on GitHub Pages
(set Pages to serve the /docs folder of the main branch).
"""
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "results"


def read_csv(name):
    with open(RES / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def num(rows, keys):
    for r in rows:
        for k in keys:
            r[k] = float(r[k])
    return rows


def parameter_rows():
    rows = []
    text = (RES / "parameters.md").read_text(encoding="utf-8")
    for line in text.splitlines():
        if line.startswith("| ") and not line.startswith("| Parameter") and not line.startswith("|---"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) == 5 and cells[2] in ("assumption", "derived-from-repo", "source-checked", "unverified"):
                rows.append(dict(zip(("parameter", "value", "status", "reference", "note"), cells)))
    return rows


def main():
    manifest = json.loads((RES / "manifest.json").read_text(encoding="utf-8"))
    data = {
        "bench": num(read_csv("benchmark_scores.csv"), ["mean_relative_exposure", "mean_regret_vs_best"]),
        "sweeps": [dict(r, value=float(r["value"]), m=float(r["mean_relative_exposure"]),
                        sd=float(r["sd_relative_exposure"])) for r in read_csv("sweeps_summary.csv")],
        "scen": num(read_csv("scenario_sets.csv"), ["budget_fraction", "mean_relative_exposure"]),
        "usage": num(read_csv("action_usage.csv"), ["budget_fraction", "share_of_assets"]),
        "ablation": num(read_csv("ablation.csv"), ["mean_relative_exposure"]),
        "breakeven": num(read_csv("breakeven.csv"), ["effectiveness_scale", "optimizer", "mean_gap_vs_migrate_only"]),
        "params": parameter_rows(),
        "meta": {"version": manifest["pqcplan_version"], "benchmark": manifest["benchmark"],
                 "generator": manifest["generator_version"], "seeds": len(manifest["seeds"]),
                 "n_assets": manifest["n_assets"]},
    }
    for r in data["sweeps"]:
        for k in ("mean_relative_exposure", "sd_relative_exposure", "n_seeds"):
            r.pop(k, None)
    blob = json.dumps(data, separators=(",", ":")).replace("</", "<\\/")
    html = (ROOT / "scripts" / "site_template.html").read_text(encoding="utf-8").replace("__DATA__", blob)
    out = ROOT / "docs" / "index.html"
    out.write_text(html, encoding="utf-8")
    print("Wrote", out, f"({len(html) // 1024} KB)")


if __name__ == "__main__":
    main()
