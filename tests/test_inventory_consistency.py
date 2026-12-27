"""Check the headline counts in README.md against data/processed/sites.csv."""

import csv
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
SITES_FILE = BASE / "data" / "processed" / "sites.csv"


def load_sites():
    with open(SITES_FILE, newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def count(rows, field):
    return sum(1 for r in rows if r[field] == "true")


def test_ten_sites_two_per_sector():
    rows = load_sites()
    assert len(rows) == 10
    sectors = [r["sector"] for r in rows]
    assert all(sectors.count(s) == 2 for s in set(sectors))


def test_readme_tls_and_pqc_counts():
    rows = load_sites()
    assert count(rows, "tls13") == 9
    assert count(rows, "tls12") == 9
    assert count(rows, "tls10") == 2
    assert count(rows, "tls11") == 2
    assert count(rows, "hybrid_kex") == 5


def test_hospital_rows_match_raw_scans():
    rows = {r["site"]: r for r in load_sites()}
    apollo = rows["www.apollohospitals.com"]
    aiims = rows["www.aiims.edu"]
    assert (apollo["tls12"], apollo["tls13"]) == ("false", "true")
    assert (aiims["tls10"], aiims["tls13"]) == ("true", "false")
