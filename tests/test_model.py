import math
from dataclasses import replace

import pytest

from hospmit import ACTION_REGISTRY, Asset, VendorPolicy, generate_inventory, make_problem
from hospmit.model import (
    LEGACY_OPTIONS, SCENARIOS, expected_exposure, is_available, scale_effectiveness,
    scenario_exposure, shift_scenarios,
)

A = ACTION_REGISTRY


def kex_asset(blocked=False, life=20.0, floor=0.0):
    return Asset("T1", "ehr_core", "kex", life, 2.0, 4, blocked, floor)


def test_scenario_probabilities_sum_to_one():
    assert math.isclose(sum(s.probability for s in SCENARIOS), 1.0)


def test_defer_is_worst_for_every_available_action():
    for asset in generate_inventory(40, seed=3):
        base = expected_exposure(asset, A["defer"])
        for action in A.values():
            if is_available(asset, action):
                assert expected_exposure(asset, action) <= base + 1e-9


def test_blocked_mode_removes_vendor_actions():
    asset = kex_asset(blocked=True)
    assert not is_available(asset, A["migrate"])
    assert not is_available(asset, A["hybridize"])
    assert is_available(asset, A["compensate"])
    assert is_available(asset, A["retain"])


def test_delayed_mode_keeps_vendor_actions_but_slower():
    asset = kex_asset(blocked=True)
    delayed = VendorPolicy("delayed", 4.0)
    assert is_available(asset, A["migrate"], delayed)
    fast = make_problem([kex_asset()]).options["T1"]
    slow = make_problem([asset], vendor=delayed).options["T1"]
    exp = lambda opts, name: next(o.exposure for o in opts if o.action == name)
    assert exp(slow, "migrate") > exp(fast, "migrate")
    assert exp(slow, "migrate") < exp(slow, "defer")
    assert exp(slow, "retain") == exp(fast, "retain")   # not vendor dependent


def test_zero_delay_vendor_mode_equals_unblocked():
    blocked = kex_asset(blocked=True)
    a = make_problem([blocked], vendor=VendorPolicy("delayed", 0.0)).options["T1"]
    b = make_problem([kex_asset()]).options["T1"]
    assert [o.exposure for o in a] == [o.exposure for o in b]


def test_bad_vendor_mode_rejected():
    with pytest.raises(ValueError):
        VendorPolicy("sometimes")


def test_roles_restrict_actions():
    sig = Asset("S1", "internal_pki", "sig", 10, 1.0, 3, False)
    assert is_available(sig, A["migrate_sig"])
    assert not is_available(sig, A["migrate"])
    assert not is_available(sig, A["hybridize"])


def test_instant_perfect_action_removes_exposure():
    perfect = replace(A["migrate"], delay_years=0.0, effectiveness=1.0)
    assert scenario_exposure(kex_asset(), perfect, 10.0) == 0.0


def test_faster_action_has_lower_exposure():
    asset = kex_asset()
    slow = replace(A["hybridize"], delay_years=5.0)
    fast = replace(A["hybridize"], delay_years=1.0)
    assert expected_exposure(asset, fast) < expected_exposure(asset, slow)


def test_later_arrival_never_increases_exposure_when_all_years_count():
    # Sensitivity mode: traffic recorded after arrival also counts.
    asset = kex_asset()
    early = expected_exposure(asset, A["defer"], shift_scenarios(SCENARIOS, -5), opts=LEGACY_OPTIONS)
    late = expected_exposure(asset, A["defer"], shift_scenarios(SCENARIOS, 5), opts=LEGACY_OPTIONS)
    assert late <= early


def test_later_arrival_never_decreases_exposure_when_only_pre_arrival_traffic_counts():
    # Main mode: more traffic is recorded before a later arrival, so exposure
    # of an unprotected asset cannot fall (it saturates at the data lifetime).
    asset = kex_asset()
    early = expected_exposure(asset, A["defer"], shift_scenarios(SCENARIOS, -5))
    late = expected_exposure(asset, A["defer"], shift_scenarios(SCENARIOS, 5))
    assert late >= early


def test_retention_reduces_exposure_and_respects_floor():
    asset = kex_asset(life=30.0)
    assert expected_exposure(asset, A["retain"]) < expected_exposure(asset, A["defer"])
    # Floor at the full lifetime means retention cannot help.
    stuck = kex_asset(life=30.0, floor=30.0)
    assert expected_exposure(stuck, A["retain"]) == expected_exposure(stuck, A["defer"])


def test_retroactive_purge_beats_forward_only_retention():
    asset = kex_asset(life=30.0)
    forward = replace(A["retain"], delay_years=2.0)
    purge = replace(A["retain_purge"], delay_years=2.0, cost_factor=forward.cost_factor)
    assert expected_exposure(asset, purge) < expected_exposure(asset, forward)


def test_scale_effectiveness_capped_selective_and_scales_retention():
    scaled = {a.name: a for a in scale_effectiveness(tuple(A.values()), 2.0)}
    assert scaled["hybridize"].effectiveness == 1.0
    assert scaled["migrate"].effectiveness == A["migrate"].effectiveness
    assert scaled["retain"].lifetime_factor == 0.0
    half = {a.name: a for a in scale_effectiveness(tuple(A.values()), 0.5)}
    assert half["retain"].lifetime_factor == 0.75


def test_options_list_defer_first_and_cost_zero():
    problem = make_problem(generate_inventory(20, seed=1))
    for opts in problem.options.values():
        assert opts[0].action == "defer" and opts[0].cost == 0


def test_null_effectiveness_gives_no_lead():
    from hospmit.analysis import breakeven_experiment
    rows = breakeven_experiment(seeds=range(3), scales=(0.0,))
    assert all(abs(r["mean_gap_vs_migrate_only"]) < 1e-9 for r in rows)
