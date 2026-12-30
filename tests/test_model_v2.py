from hospmit.inventory_v2 import load_inventory_json
from hospmit.model_v2 import ActionSpec, ExposureConfig, compute_asset_exposure


def test_retention_does_not_erase_exfiltrated_hndl():
    assets = load_inventory_json("examples/cbom_hospital_oss_reference.json")
    ehr = next(a for a in assets if a.asset_id == "OSS-EHR-01")
    cfg = ExposureConfig(arrival_year=12.0, horizon_years=20, retroactive_purge_exfiltrated=False)

    baseline = compute_asset_exposure(ehr, ActionSpec(action="defer"), cfg)
    short_ret = compute_asset_exposure(
        ehr,
        ActionSpec(action="retain", retention_years=1),
        cfg,
    )

    assert short_ret["hndl_exposure"] == baseline["hndl_exposure"]
    assert short_ret["storage_exposure"] <= baseline["storage_exposure"]


def test_retention_respects_regulatory_floor():
    assets = load_inventory_json("examples/cbom_hospital_oss_reference.json")
    ehr = next(a for a in assets if a.asset_id == "OSS-EHR-01")
    cfg = ExposureConfig(arrival_year=12.0, horizon_years=20)

    floor_ret = compute_asset_exposure(ehr, ActionSpec(action="retain", retention_years=0), cfg)
    at_floor = compute_asset_exposure(
        ehr,
        ActionSpec(action="retain", retention_years=ehr.retention_floor_years),
        cfg,
    )
    assert floor_ret == at_floor