"""Phase 1 model-correctness experiments.

Every table here is synthetic and conditional on assumed parameters. Nothing is
tuned: each run changes one modelling choice and reports the effect, including
changes that make the action-aware lead smaller.

Experiments
  window_channel : the four combinations of harvest window x channel awareness
  horizon        : the number of yearly cohorts (model and independent simulator)
  cost_rounding  : integer cost resolution (x1 versus x10 finer)
  signature      : weight of signature assets (SIG_EQUIVALENT_YEARS)
  credit_audit   : share of an asset's exposure each action can remove at most
"""
import numpy as np

from . import harm_sim, model
from .benchmark import SEEDS, run_cell
from .inventory import generate_inventory
from .model import ModelOptions, VendorPolicy, make_problem

NAMES = ["optimizer", "migrate_only_optimal", "rank_risk"]
HEAD = {"budget_fraction": 0.25, "blocked_share": 0.30}
CONFIGS = {
    "main: before arrival, in-transit/at-rest separated": dict(harvest_window="before_arrival", channel_aware=True),
    "before arrival, whole-asset effectiveness": dict(harvest_window="before_arrival", channel_aware=False),
    "all 30 years, in-transit/at-rest separated": dict(harvest_window="all", channel_aware=True),
    "legacy: all 30 years, whole-asset effectiveness": dict(harvest_window="all", channel_aware=False),
}


def _cell(extra, modes=("blocked", "delayed"), seeds=SEEDS):
    """Mean relative exposure per planner over seeds, per vendor mode."""
    out = {}
    for mode in modes:
        acc = {n: [] for n in NAMES}
        for seed in seeds:
            plans, _, problem = run_cell({**HEAD, "vendor_mode": mode, **extra}, seed, NAMES)
            ref = sum(o[0].exposure for o in problem.options.values())
            for p in plans:
                acc[p.method].append(p.exposure / ref)
        out[mode] = {n: float(np.mean(v)) for n, v in acc.items()}
    return out


def _rows(label_key, label, res):
    rows = []
    for mode, d in res.items():
        rows.append({label_key: label, "vendor_mode": mode, "optimizer": round(d["optimizer"], 4),
                     "migrate_only_optimal": round(d["migrate_only_optimal"], 4),
                     "rank_risk": round(d["rank_risk"], 4),
                     "lead_over_migrate_only": round(d["migrate_only_optimal"] - d["optimizer"], 4)})
    return rows


def window_channel(seeds=SEEDS):
    rows = []
    for label, extra in CONFIGS.items():
        rows += _rows("config", label, _cell(extra, seeds=seeds))
    return rows


def breakeven_by_config(scales=(0.25, 0.5, 0.75, 1.0), seeds=SEEDS):
    """Lead over migrate-only as non-migration effectiveness is scaled, per config."""
    rows = []
    for label, extra in CONFIGS.items():
        for sc in scales:
            res = _cell({**extra, "effectiveness_scale": sc}, seeds=seeds)
            for r in _rows("config", label, res):
                rows.append({**r, "effectiveness_scale": sc})
    return rows


def horizon(horizons=(10, 20, 30, 40, 60), seeds=SEEDS, sim_runs=300):
    """Vary the number of cohorts, in the planning model and in the simulator."""
    rows = []
    for h in horizons:
        for label, extra in (("main", {}), ("all years", dict(harvest_window="all"))):
            res = _cell({**extra, "horizon": h}, seeds=seeds)
            for r in _rows("window", label, res):
                rows.append({**r, "horizon_years": h, "view": "planner"})
        # independent simulator, main window and all-years window
        for label, win in (("main", "before_arrival"), ("all years", "all")):
            acc = {n: [] for n in NAMES}
            for seed in seeds[:10]:
                plans, _, _ = run_cell({**HEAD, "vendor_mode": "blocked", "horizon": h}, seed, NAMES)
                assets = generate_inventory(60, seed, 0.30)
                sim = harm_sim.evaluate_plans(assets, {p.method: p.choices for p in plans},
                                              runs=sim_runs, seed=seed, window=win, cohorts=h)
                for n in NAMES:
                    acc[n].append(sim[n]["rel"])
            d = {n: float(np.mean(v)) for n, v in acc.items()}
            rows.append({"window": label, "vendor_mode": "blocked", "optimizer": round(d["optimizer"], 4),
                         "migrate_only_optimal": round(d["migrate_only_optimal"], 4),
                         "rank_risk": round(d["rank_risk"], 4),
                         "lead_over_migrate_only": round(d["migrate_only_optimal"] - d["optimizer"], 4),
                         "horizon_years": h, "view": "simulator"})
    return rows


def cost_rounding(seeds=SEEDS):
    """Cost units 10x finer (rounding error shrinks by 10x). Budget scales with it."""
    rows = []
    old = model.BASE_COST_K
    try:
        for k in (10, 100):
            model.BASE_COST_K = k
            for r in _rows("cost_resolution", f"x{k // 10}", _cell({}, seeds=seeds)):
                rows.append(r)
    finally:
        model.BASE_COST_K = old
    return rows


def signature(values=(0.0, 1.0, 5.0, 20.0), seeds=SEEDS):
    """Vary how much a signature asset counts relative to a key-exchange asset."""
    rows = []
    old = model.SIG_EQUIVALENT_YEARS
    try:
        for v in values:
            model.SIG_EQUIVALENT_YEARS = v
            for r in _rows("sig_equivalent_years", str(v), _cell({}, seeds=seeds)):
                rows.append(r)
    finally:
        model.SIG_EQUIVALENT_YEARS = old
    return rows


def credit_audit(seeds=range(5)):
    """For key-exchange assets: the largest share of exposure each action can
    remove, with separation on and off. With separation on, a key-exchange
    action cannot remove the at-rest share, whatever its effectiveness."""
    rows = []
    actions = {a.name: a for a in model.default_actions()}
    scen = model.SCENARIOS
    for label, opts in (("separated (main)", ModelOptions("before_arrival", True)),
                        ("whole asset (sensitivity)", ModelOptions("before_arrival", False))):
        for name in ("compensate", "hybridize", "migrate"):
            red, base = 0.0, 0.0
            for seed in seeds:
                for a in generate_inventory(60, seed, 0.0):
                    if a.role != "kex":
                        continue
                    d = model.expected_exposure(a, actions["defer"], scen, opts=opts)
                    x = model.expected_exposure(a, replace_eff(actions[name], 1.0), scen, opts=opts)
                    red += d - x
                    base += d
            rows.append({"model": label, "action": name,
                         "max_share_removed_at_100pct_effectiveness_zero_delay": round(red / base, 4)})
    return rows


def replace_eff(action, eff):
    from dataclasses import replace
    return replace(action, effectiveness=eff, delay_years=0.0)
