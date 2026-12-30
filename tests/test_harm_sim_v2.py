import numpy as np
from hospmit.harm_sim_v2 import SimConfig, draw_effectiveness_multipliers, simulate_asset_exposure
from hospmit.inventory_v2 import load_inventory_json
from hospmit.model_v2 import ActionSpec, ExposureConfig


def test_mean_preserving_multipliers_centered_at_one():
    cfg = SimConfig(n_draws=5000, seed=7, mean_preserve_mult=True)
    mults = draw_effectiveness_multipliers(cfg)
    assert np.isclose(float(np.mean(mults)), 1.0, atol=1e-6)


def test_migrate_not_penalized_relative_to_compensate_on_mean_draw():
    assets = load_inventory_json("examples/cbom_hospital_oss_reference.json")
    ehr = next(a for a in assets if a.asset_id == "OSS-EHR-01")
    exp_cfg = ExposureConfig(arrival_year=12.0, horizon_years=20)
    sim_cfg = SimConfig(n_draws=500, seed=11, mean_preserve_mult=True, wan_harvest_mult=1.0)

    migrate_res = simulate_asset_exposure(
        ehr,
        ActionSpec(action="migrate", delay_years=2.0, transit_effectiveness=1.0, rest_effectiveness=1.0, rekeys_stored_kex=True),
        exp_cfg,
        sim_cfg,
    )
    comp_res = simulate_asset_exposure(
        ehr,
        ActionSpec(action="compensate", delay_years=1.0, transit_effectiveness=0.5, rest_effectiveness=0.0),
        exp_cfg,
        sim_cfg,
    )
    assert migrate_res["mean"] < comp_res["mean"]