"""Independent Monte Carlo harm simulator.

Purpose: evaluate plans under a model that is NOT the one the optimizer
optimizes, so a plan cannot look good merely because it exploits its own
objective (circularity). This module imports nothing from pqcplan.model,
pqcplan.planners, pqcplan.shared or the optimizer; tests/test_harm_sim.py
enforces that. It reads only plain attributes of assets and a plan's
`choices` mapping {asset_id: action_name}.

What differs from the planning model:
* CRQC arrival is a continuous random draw, not three scenarios.
* Harm is channel-resolved (WAN, at-rest breach, LAN, backup). Whether a cohort
  is harvested is a random event per channel, and actions protect channels
  differently (a gateway does nothing for stolen at-rest data).
* Action effectiveness is perturbed per run (a shared multiplier per action).
* Vendor patch dates for blocked assets are random.

EVERY NUMBER BELOW IS AN ASSUMPTION. They are chosen to be plausible and to
differ from the planner's parameters; none is measured. Output units are
"expected exposed record-years" on this simulator's own scale; compare plans
relative to the do-nothing plan, not across simulators.
"""

import numpy as np

CHANNELS = ("wan", "at_rest", "lan", "backup")
COHORTS = 30
SIG_EQUIVALENT_YEARS = 5.0

# P(an attacker harvests a given cohort through the channel). Assumption.
HARVEST_PROB = {"wan": 0.50, "at_rest": 0.10, "lan": 0.15, "backup": 0.05}

# Share of an asset's exposure per channel, by category. Assumption.
CHANNEL_SHARES = {
    "default": (0.40, 0.30, 0.20, 0.10),
    "ehr_core": (0.25, 0.45, 0.15, 0.15),
    "patient_portal": (0.60, 0.25, 0.10, 0.05),
    "pacs_archive": (0.15, 0.45, 0.10, 0.30),
    "imaging_modality": (0.30, 0.10, 0.55, 0.05),
    "bedside_device": (0.20, 0.05, 0.70, 0.05),
    "lab_interface": (0.40, 0.20, 0.35, 0.05),
    "health_exchange": (0.75, 0.15, 0.05, 0.05),
    "remote_access_vpn": (0.85, 0.05, 0.05, 0.05),
    "backup_replica": (0.05, 0.25, 0.05, 0.65),
    "billing_payments": (0.60, 0.30, 0.05, 0.05),
}

# Share of each channel removed once the action is in place. Assumption.
# (wan, at_rest, lan, backup) ; "life" = retention lifetime factor ; "delay" years.
ACTION_EFFECTS = {
    "defer":          dict(eff=(0, 0, 0, 0), life=1.0, delay=float("inf"), vendor=False),
    "compensate":     dict(eff=(0.5, 0.1, 0.5, 0.0), life=1.0, delay=1.0, vendor=False),
    "retain":         dict(eff=(0, 0, 0, 0), life=0.5, delay=1.0, vendor=False),
    "retain_purge":   dict(eff=(0, 0, 0, 0), life=0.5, delay=2.0, vendor=False, retro=True),
    "hybridize":      dict(eff=(0.9, 0.2, 0.9, 0.0), life=1.0, delay=2.0, vendor=True),
    "migrate":        dict(eff=(1.0, 0.9, 1.0, 0.9), life=1.0, delay=4.0, vendor=True),
    "gateway":        dict(eff=(0.9, 0.0, 0.9, 0.0), life=1.0, delay=1.0, vendor=False),
    "segment":        dict(eff=(0.3, 0.3, 0.7, 0.0), life=1.0, delay=1.0, vendor=False),
    "compensate_sig": dict(eff=(0.3,) * 4, life=1.0, delay=1.0, vendor=False),
    "migrate_sig":    dict(eff=(1.0,) * 4, life=1.0, delay=5.0, vendor=True),
}


def _effects(name):
    key = name.split(":")[-1] if name.startswith("via:") else name
    return ACTION_EFFECTS[key]


def draw_world(runs, seed, arrival="continuous", delayed_vendor=True, harvest_prob=None):
    """Common random draws shared by every plan evaluated with the same seed."""
    rng = np.random.default_rng(seed)
    if arrival == "continuous":
        z = np.clip(rng.lognormal(np.log(15.0), 0.45, runs), 3.0, 60.0)
    elif arrival == "short":
        z = np.clip(rng.lognormal(np.log(7.0), 0.35, runs), 2.0, 40.0)
    else:
        raise ValueError(f"unknown arrival model {arrival!r}")
    return {
        "z": z,
        "patch": rng.uniform(2.0, 8.0, runs) if delayed_vendor else np.full(runs, np.inf),
        "mult": {n: np.clip(rng.lognormal(0.0, 0.25, runs), 0.4, 1.5)
                 for n in ACTION_EFFECTS},
        "seed": seed,
        "runs": runs,
        "harvest": {**HARVEST_PROB, **(harvest_prob or {})},
    }


def _asset_loss(asset, action, world, index):
    """Per-run loss for one asset under one action; uses world's common draws."""
    runs, z = world["runs"], world["z"]
    fx = _effects(action)
    blocked = bool(getattr(asset, "vendor_blocked", False))
    delay = np.full(runs, fx["delay"])
    if fx["vendor"] and blocked:
        delay = delay + world["patch"]
    mult = world["mult"][action.split(":")[-1] if action.startswith("via:") else action]
    weight = float(asset.weight)

    if asset.role == "sig":
        eff = min(1.0, max(fx["eff"]) * 1.0) * mult
        unprotected = delay > z
        return weight * SIG_EQUIVALENT_YEARS * np.where(unprotected, 1.0, 1.0 - np.minimum(eff, 1.0))

    rng = np.random.default_rng([world["seed"], index])
    harvested = rng.random((runs, COHORTS, len(CHANNELS))) < np.array(
        [world["harvest"][c] for c in CHANNELS])
    shares = np.array(CHANNEL_SHARES.get(asset.category, CHANNEL_SHARES["default"]))
    cohort = np.arange(COHORTS)[None, :]
    base_life = float(asset.data_lifetime_years)
    floor = float(getattr(asset, "retention_floor_years", 0.0))
    reduced = min(base_life, max(floor, base_life * fx["life"]))
    active = cohort >= delay[:, None]
    if fx["life"] < 1.0:
        applies = active | bool(fx.get("retro", False))
        life = np.where(applies, reduced, base_life)
    else:
        life = np.full((runs, COHORTS), base_life)
    exposed = (cohort + life) > z[:, None]                       # runs x cohorts
    eff = np.array(fx["eff"])[None, None, :] * mult[:, None, None]
    residual = np.where(active[:, :, None], 1.0 - np.minimum(eff, 1.0), 1.0)
    harm = (harvested * residual * shares[None, None, :]).sum(axis=2)  # runs x cohorts
    return weight * (harm * exposed).sum(axis=1)


def cvar(x, alpha=0.95):
    x = np.sort(np.asarray(x))
    k = max(1, int(np.ceil((1 - alpha) * len(x))))
    return float(x[-k:].mean())


def evaluate_plans(assets, plans, runs=1000, seed=0, arrival="continuous",
                   delayed_vendor=True, eps=0.05, harvest_prob=None):
    """Evaluate several plans on common random draws.

    plans: {name: choices} where choices maps asset_id -> action name.
    harvest_prob: optional {channel: probability} overriding HARVEST_PROB, for
    robustness checks (e.g. a breach-dominated world).
    A vendor-dependent action on a blocked asset is only valid when
    delayed_vendor is True; otherwise it has no effect (treated as defer).
    Returns {name: {mean, rel, cvar95, stability}} where rel = mean / mean(defer)
    and stability = share of runs where the plan is within eps of the best plan
    in that run.
    """
    world = draw_world(runs, seed, arrival, delayed_vendor, harvest_prob)
    totals = {n: np.zeros(runs) for n in plans}
    defer = np.zeros(runs)
    for idx, asset in enumerate(assets):
        cache = {}
        for n, choices in plans.items():
            action = choices.get(asset.asset_id, "defer")
            fx = _effects(action)
            if fx["vendor"] and asset.vendor_blocked and not delayed_vendor:
                action = "defer"
            if action not in cache:
                cache[action] = _asset_loss(asset, action, world, idx)
            totals[n] += cache[action]
        if "defer" not in cache:
            cache["defer"] = _asset_loss(asset, "defer", world, idx)
        defer += cache["defer"]
    best = np.min(np.vstack(list(totals.values())), axis=0)
    base = defer.mean()
    return {
        n: {
            "mean": float(t.mean()),
            "rel": float(t.mean() / base) if base else float("nan"),
            "cvar95": cvar(t),
            "stability": float(np.mean(t <= best * (1 + eps) + 1e-12)),
        }
        for n, t in totals.items()
    }
