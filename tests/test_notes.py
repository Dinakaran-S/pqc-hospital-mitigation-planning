"""Sanity checks for the Week 1 note tables."""

import csv
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent


def rows(name):
    with open(BASE / "notes" / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_sizes_table_has_five_algorithms_with_sources():
    data = rows("sizes.csv")
    assert [r["algorithm"] for r in data] == [
        "X25519", "ML-KEM-768", "Ed25519", "ML-DSA-65", "RSA-2048"]
    assert all(r["source"] for r in data)
    by = {r["algorithm"]: r for r in data}
    assert by["ML-KEM-768"]["public_key_bytes"] == "1184"
    assert by["ML-KEM-768"]["second_value_bytes"] == "1088"
    assert by["ML-DSA-65"]["second_value_bytes"] == "3309"


def test_mosca_table_formulas_point_at_their_own_row():
    data = rows("mosca.csv")
    assert len(data) == 6
    for i, r in enumerate(data, start=2):
        for z in (10, 15, 20):
            f = r[f"Z{z}"]
            assert f == f'=IF(B{i}+C{i}>{z},"RISK","ok")', (i, f)
        assert float(r["X_years_confidential"]) > 0 and float(r["Y_years_migration"]) > 0


def test_prior_art_rows_are_well_formed():
    with open(BASE / "docs" / "prior_art.csv", newline="", encoding="utf-8") as f:
        data = list(csv.DictReader(f))
    assert len(data) >= 9
    assert len({r["id"] for r in data}) == len(data)
    assert all(r["status"] in ("READ", "ABSTRACT", "LISTED", "UNVERIFIED") for r in data)
    assert all(r["verified_by_me"] in ("yes", "no") for r in data)
