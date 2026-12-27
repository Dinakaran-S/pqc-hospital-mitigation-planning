import json
from pathlib import Path

import pytest

from pqcplan import generate_inventory
from pqcplan.cbom import (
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
