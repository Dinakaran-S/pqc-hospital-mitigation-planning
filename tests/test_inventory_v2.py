import pytest
from hospmit.inventory_v2 import build_structured_inventory, load_inventory_json


def test_oss_reference_inventory_loads_and_validates():
    assets = load_inventory_json("examples/cbom_hospital_oss_reference.json")
    assert len(assets) == 6
    ehr = next(a for a in assets if a.asset_id == "OSS-EHR-01")
    assert ehr.complexity == 6
    assert ehr.retention_floor_years <= ehr.data_lifetime_years


def test_structured_inventory_allows_complexity_6_and_7():
    assets = build_structured_inventory(n_assets=30, seed=42)
    assert len(assets) == 30
    assert max(a.complexity for a in assets) >= 6
    assert all(1 <= a.complexity <= 7 for a in assets)
