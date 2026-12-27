"""Build docs/explorer.html: a browser explorer that re-runs the planners.

Embeds five synthetic benchmark inventories (seeds 0-4) and the JavaScript
port in scripts/explorer_core.js. Run from the repo root:
    python scripts/build_explorer.py
tests/test_explorer_js.py checks the port against the Python code.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from pqcplan.inventory import generate_inventory  # noqa: E402


def main():
    inventories = {}
    for seed in range(5):
        assets = generate_inventory(60, seed, 0.30)
        inventories[str(seed)] = [
            {"id": a.asset_id, "cat": a.category, "role": a.role, "life": a.data_lifetime_years,
             "weight": a.weight, "complexity": a.complexity, "vendor_blocked": a.vendor_blocked,
             "floor": a.retention_floor_years} for a in assets]
    blob = json.dumps(inventories, separators=(",", ":")).replace("</", "<\\/")
    core = (ROOT / "scripts" / "explorer_core.js").read_text(encoding="utf-8")
    html = (ROOT / "scripts" / "explorer_template.html").read_text(encoding="utf-8")
    html = html.replace("__CORE__", core).replace("__INVENTORIES__", blob)
    out = ROOT / "docs" / "explorer.html"
    out.write_text(html, encoding="utf-8")
    print("Wrote", out, f"({len(html) // 1024} KB)")


if __name__ == "__main__":
    main()
