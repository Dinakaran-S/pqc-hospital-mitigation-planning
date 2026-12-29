import json
from pathlib import Path

import pytest

from hospmit import generate_inventory
from hospmit.cbom import (
    CBOMError, SCHEMA_PATH, build_schema, inventory_from_cbom, inventory_to_cbom,
    properties_dict, validate_properties,
)

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


def load(name):
    return json.loads((EXAMPLES / name).read_text(encoding="utf-8"))


def test_round_trip_preserves_inventory():
    inv = generate_inventory(40, seed=2)
    assert inventory_from_cbom(inventory_to_cbom(inv)) == inv


def test_examples_load():
    assert len(inventory_from_cbom(load("cbom_hospital_synthetic.json"))) == 12
    minimal = inventory_from_cbom(load("cbom_hospital_minimal.json"))
    assert [a.role for a in minimal] == ["kex", "sig"]      # derived from cryptoProperties
    assert [a.vendor_blocked for a in minimal] == [False, True]


def test_schema_file_matches_specs():
    assert json.loads(SCHEMA_PATH.read_text(encoding="utf-8")) == build_schema()


def test_schema_and_validator_agree():
    jsonschema = pytest.importorskip("jsonschema")
    schema = build_schema()
    good = properties_dict(load("cbom_hospital_minimal.json")["components"][0])
    jsonschema.validate(good, schema)
    assert validate_properties(good) == []
    bad_values = [
        dict(good, **{"data-lifetime-years": "ten"}),
        dict(good, **{"vendor-control": "maybe"}),
        {k: v for k, v in good.items() if k != "harm-weight"},
        dict(good, extra="x"),
    ]
    for bad in bad_values:
        assert validate_properties(bad)
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate(bad, schema)


def test_errors_are_reported():
    doc = load("cbom_hospital_minimal.json")
    doc["components"][0]["properties"] = [
        p for p in doc["components"][0]["properties"] if p["name"] != "hcbom:harm-weight"]
    with pytest.raises(CBOMError, match="harm-weight"):
        inventory_from_cbom(doc)
    with pytest.raises(CBOMError):
        inventory_from_cbom({"bomFormat": "SPDX"})
    with pytest.raises(CBOMError, match="no cryptographic-asset"):
        inventory_from_cbom({"bomFormat": "CycloneDX", "specVersion": "1.6", "components": []})


def test_complexity_range_checked():
    props = properties_dict(load("cbom_hospital_minimal.json")["components"][0])
    props["migration-complexity"] = "11"
    assert any("1-10" in e for e in validate_properties(props))


def test_enrich_adds_properties_and_reports_gaps(tmp_path):
    from hospmit.cbom import enrich_cbom, main
    scanner_doc = {  # shaped like output of a CBOM scanner: no hcbom: properties
        "bomFormat": "CycloneDX", "specVersion": "1.6", "version": 1,
        "components": [
            {"type": "cryptographic-asset", "bom-ref": "crypto/protocol/portal",
             "name": "portal TLS 1.3",
             "cryptoProperties": {"assetType": "protocol",
                                  "protocolProperties": {"type": "tls", "version": "1.3"}}},
            {"type": "cryptographic-asset", "bom-ref": "crypto/protocol/other",
             "name": "other",
             "cryptoProperties": {"assetType": "protocol"}},
        ]}
    rows = [{"bom-ref": "crypto/protocol/portal", "system-category": "patient_portal",
             "data-lifetime-years": "10", "harm-weight": "4", "migration-complexity": "3",
             "vendor-control": "operator"},
            {"bom-ref": "missing", "system-category": "x"}]
    doc, report = enrich_cbom(scanner_doc, rows)
    assert report == {"unmatched_rows": ["missing"],
                      "crypto_components_without_row": ["crypto/protocol/other"]}
    assert "properties" not in scanner_doc["components"][0]          # input untouched
    assets = inventory_from_cbom(doc)
    assert [a.asset_id for a in assets] == ["crypto/protocol/portal"]
    assert assets[0].role == "kex"
    # CLI path
    src = tmp_path / "in.json"; src.write_text(json.dumps(scanner_doc))
    table = tmp_path / "t.csv"
    table.write_text("bom-ref,system-category,data-lifetime-years,harm-weight,"
                     "migration-complexity,vendor-control\n"
                     "crypto/protocol/portal,patient_portal,10,4,3,operator\n")
    out = tmp_path / "out.json"
    assert main(["--enrich", str(src), str(table), str(out)]) == 0
    assert len(inventory_from_cbom(json.loads(out.read_text()))) == 1
