"""Tests for the optional Lee adapter. Mapping tests need no scipy or checkout."""
from hospmit.lee_adapter import choices_to_naive_schedule, lee_to_assets, lee_plan_to_choices


def _rec(i, cost, lag, w_conf=0.2, w_sig=0.0, tr=True):
    return {"asset_id": f"A{i}", "transition_required": tr, "cost_direct_ncu": cost,
            "cost_hybrid_ncu": cost * 1.2, "vendor_readiness_lag_q": lag,
            "w_conf": w_conf, "w_sig": w_sig, "confidentiality_shelf_life_years": 10,
            "duration_direct_q": 4, "duration_hybrid_q": 2, "evidence_work_pw": 0.5}


def test_lee_to_assets_maps_roles_vendor_and_skips_non_transition():
    cbom = [_rec(i, 10 * (i + 1), 0 if i < 3 else 6) for i in range(5)]
    cbom.append(_rec(9, 5, 0, tr=False))
    cbom[1]["w_sig"], cbom[1]["w_conf"] = 0.5, 0.1
    rec, assets = lee_to_assets(cbom, vendor_lag_q=4)
    assert len(assets) == 5 and len(rec) == 5
    assert [a.vendor_blocked for a in assets] == [False, False, False, True, True]
    assert assets[1].role == "sig" and assets[0].role == "kex"
    assert [a.complexity for a in assets] == [1, 2, 3, 4, 5]


def test_route_and_action_translation_round_trip():
    assert lee_plan_to_choices({"A": {"route": "D"}, "B": {"route": "H"}}) == {"A": "migrate", "B": "hybridize"}
    by_id = {"A0": _rec(0, 10, 2), "A1": _rec(1, 10, 2)}
    s = choices_to_naive_schedule({"A0": "migrate", "A1": "hybridize", "A2": "compensate"}, by_id | {"A2": _rec(2, 1, 0)})
    assert set(s) == {"A0", "A1"}
    assert s["A0"]["final"] == 16 and s["A1"]["final"] == 8 + 2
