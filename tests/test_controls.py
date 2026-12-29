"""Phase 1 correctness: what each control is allowed to protect, and the two switches."""
from dataclasses import replace

import numpy as np
import pytest

from hospmit import ACTION_REGISTRY
from hospmit.benchmark import SEEDS, run_cell
from hospmit.harm_sim import ACTION_EFFECTS, ACTION_SCOPE, CHANNELS, evaluate_plans
from hospmit.model import (DEFAULT_OPTIONS, LEGACY_OPTIONS, SCENARIOS, Asset, ModelOptions,
                           expected_exposure, scenario_exposure, transit_share)
from hospmit.shared import GATEWAY, SEGMENT


def kex(cat="ehr_core", life=12.0, weight=2.0, floor=0.0):
    return Asset("a", cat, "kex", life, weight, 3, False, floor)


def test_simulator_effects_are_zero_outside_each_actions_scope():
    for name, scope in ACTION_SCOPE.items():
        eff = ACTION_EFFECTS[name]["eff"]
        for ch, e in zip(CHANNELS, eff):
            if ch not in scope:
                assert e == 0, (name, ch, e)
    assert set(ACTION_SCOPE) >= {n for n in ACTION_EFFECTS}


def test_key_exchange_actions_and_gateway_never_touch_stored_data():
    for name in ("compensate", "hybridize", "gateway"):
        eff = dict(zip(CHANNELS, ACTION_EFFECTS[name]["eff"]))
        assert eff["at_rest"] == 0 and eff["backup"] == 0
    for action in (ACTION_REGISTRY["compensate"], ACTION_REGISTRY["hybridize"], GATEWAY):
        assert not action.rest_effectiveness      # None or 0.0


def test_model_and_simulator_agree_on_which_actions_reach_stored_data():
    pairs = {"compensate": ACTION_REGISTRY["compensate"], "hybridize": ACTION_REGISTRY["hybridize"],
             "migrate": ACTION_REGISTRY["migrate"], "gateway": GATEWAY, "segment": SEGMENT}
    for name, action in pairs.items():
        sim_reaches = ACTION_EFFECTS[name]["eff"][1] > 0
        assert sim_reaches == bool(action.rest_effectiveness), name


def test_full_effectiveness_keyexchange_action_cannot_remove_at_rest_share():
    asset = kex()
    t = transit_share(asset)
    defer = expected_exposure(asset, ACTION_REGISTRY["defer"], SCENARIOS)
    perfect = replace(ACTION_REGISTRY["hybridize"], effectiveness=1.0, delay_years=0.0)
    left = expected_exposure(asset, perfect, SCENARIOS)
    # with no delay and full effectiveness, exactly the in-transit share is removed
    assert left / defer == pytest.approx(1.0 - t, rel=1e-9)
    # the original whole-asset model gave it credit for everything
    assert expected_exposure(asset, perfect, SCENARIOS, opts=LEGACY_OPTIONS) == pytest.approx(0.0, abs=1e-12)


def test_retention_does_not_reduce_in_transit_exposure():
    asset = kex(cat="bedside_device", life=20.0)       # 90% in transit
    retain = ACTION_REGISTRY["retain"]
    d = expected_exposure(asset, ACTION_REGISTRY["defer"], SCENARIOS)
    r = expected_exposure(asset, retain, SCENARIOS)
    assert r <= d
    assert (d - r) / d <= (1 - transit_share(asset)) + 1e-9   # at most the stored share


def test_simulator_retention_has_no_effect_on_a_wan_only_world():
    asset = Asset("a", "default", "kex", 15.0, 1.0, 3, False, 0.0)
    wan_only = {"wan": 1.0, "at_rest": 0.0, "lan": 0.0, "backup": 0.0}
    res = evaluate_plans([asset], {"d": {}, "r": {"a": "retain"}, "p": {"a": "retain_purge"}},
                         runs=200, seed=0, harvest_prob=wan_only)
    assert res["r"]["mean"] == pytest.approx(res["d"]["mean"])
    assert res["p"]["mean"] == pytest.approx(res["d"]["mean"])


def test_pre_arrival_window_counts_a_subset_of_the_all_years_exposure():
    asset = kex()
    for a in ("defer", "compensate", "migrate"):
        act = ACTION_REGISTRY[a]
        for opts_pair in ((True, True), (False, False)):
            main = ModelOptions("before_arrival", opts_pair[0])
            sens = ModelOptions("all", opts_pair[1])
            assert expected_exposure(asset, act, SCENARIOS, opts=main) <= \
                expected_exposure(asset, act, SCENARIOS, opts=sens) + 1e-12


def test_simulator_window_all_years_is_never_below_pre_arrival():
    assets = [kex(), Asset("b", "patient_portal", "kex", 8.0, 1.5, 2, False, 0.0)]
    plans = {"d": {}, "m": {"a": "migrate", "b": "hybridize"}}
    main = evaluate_plans(assets, plans, runs=300, seed=3, window="before_arrival")
    allw = evaluate_plans(assets, plans, runs=300, seed=3, window="all")
    for n in plans:
        assert main[n]["mean"] <= allw[n]["mean"] + 1e-9


def test_beyond_longest_arrival_horizon_does_not_change_main_exposure():
    asset = kex(life=40.0)
    act = ACTION_REGISTRY["defer"]
    base = expected_exposure(asset, act, SCENARIOS, 30)         # latest arrival is 25 years
    assert expected_exposure(asset, act, SCENARIOS, 60) == pytest.approx(base)
    assert expected_exposure(asset, act, SCENARIOS, 30, opts=LEGACY_OPTIONS) < \
        expected_exposure(asset, act, SCENARIOS, 60, opts=LEGACY_OPTIONS)   # old model grows with horizon


def test_legacy_options_reproduce_the_published_headline():
    """Sensitivity mode must reproduce the number reported before Phase 1
    (optimizer 0.2759 at a 25% budget, 30% blocked, 20 seeds, blocked mode)."""
    vals = []
    for seed in SEEDS:
        plans, _, pr = run_cell({"budget_fraction": 0.25, "blocked_share": 0.30, "vendor_mode": "blocked",
                                 "harvest_window": "all", "channel_aware": False}, seed, ["optimizer"])
        ref = sum(o[0].exposure for o in pr.options.values())
        vals.append(plans[0].exposure / ref)
    assert np.mean(vals) == pytest.approx(0.2759, abs=5e-4)
