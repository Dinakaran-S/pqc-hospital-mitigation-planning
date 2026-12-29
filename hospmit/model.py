"""Exposure and mitigation-action model for hospital cryptographic assets.

Parameters here are ASSUMPTIONS unless hospmit/provenance.py says otherwise.

Time is in years from the planning date. Two kinds of asset:

* "kex" assets protect confidentiality via public-key key exchange. They face
  harvest-now-decrypt-later (HNDL): traffic captured in year s is exposed if
  its data is still sensitive when a cryptographically relevant quantum
  computer (CRQC) arrives, i.e. s + effective lifetime > arrival year.
* "sig" assets protect authenticity. They are exposed only if unprotected at
  the arrival date.

Actions can (a) protect traffic once in place (effectiveness, delay) and/or
(b) shrink how long data stays sensitive (lifetime_factor, e.g. retention
reduction), never below an asset's retention floor.
"""

import math
from dataclasses import dataclass, replace

from .registry import ACTION_REGISTRY, default_actions, register_action

BASE_COST_K = 10          # cost of one complexity unit of full migration (k)
HORIZON_YEARS = 30        # number of yearly harvest cohorts
SIG_EQUIVALENT_YEARS = 5  # assumption: puts sig and kex exposure on one scale


@dataclass(frozen=True)
class ModelOptions:
    """Switches that change what the exposure model counts.

    harvest_window:
      "before_arrival" (main): only traffic recorded before the quantum computer
          arrives is harvested, so cohort c counts only if c < arrival. This is
          the harvest-now-decrypt-later threat as defined.
      "all" (sensitivity): all `horizon` cohorts count, including traffic
          recorded after arrival (the original model, kept for comparison).
    channel_aware:
      True (main): an asset's exposure is split into an in-transit part and an
          at-rest part (share by category, below). An action is credited only
          for the part it can protect; retention only shortens at-rest data.
      False (sensitivity): one effectiveness applies to the whole asset (the
          original model).
    """
    harvest_window: str = "before_arrival"
    channel_aware: bool = True

    def __post_init__(self):
        if self.harvest_window not in ("before_arrival", "all"):
            raise ValueError(f"Unknown harvest_window: {self.harvest_window}")


DEFAULT_OPTIONS = ModelOptions()
LEGACY_OPTIONS = ModelOptions(harvest_window="all", channel_aware=False)

# Share of a key-exchange asset's exposure that is data in transit (WAN + LAN),
# by category. ASSUMPTION; the numbers equal the WAN+LAN shares in
# hospmit/harm_sim.py CHANNEL_SHARES, so planner and simulator share this
# assumption. The remainder is data at rest (stored data and backups).
TRANSIT_SHARE = {
    "default": 0.60, "ehr_core": 0.40, "patient_portal": 0.70, "pacs_archive": 0.25,
    "imaging_modality": 0.85, "bedside_device": 0.90, "lab_interface": 0.75,
    "health_exchange": 0.80, "remote_access_vpn": 0.90, "backup_replica": 0.10,
    "billing_payments": 0.65,
}


def transit_share(asset):
    return TRANSIT_SHARE.get(asset.category, TRANSIT_SHARE["default"])


@dataclass(frozen=True)
class Asset:
    asset_id: str
    category: str
    role: str                   # "kex" or "sig"
    data_lifetime_years: float  # how long the protected data stays sensitive
    weight: float               # relative harm if exposed
    complexity: int             # relative effort to change this asset
    vendor_blocked: bool        # vendor controls the crypto
    retention_floor_years: float = 0.0  # shortest lifetime retention can reach


@dataclass(frozen=True)
class Action:
    name: str
    cost_factor: float        # fraction of the asset's full-migration cost
    effectiveness: float      # share of exposure removed once in place (0-1)
    delay_years: float        # time until the action is in effect
    roles: tuple              # asset roles the action applies to
    needs_vendor: bool        # affected by vendor blocking
    lifetime_factor: float = 1.0   # <1 shrinks the data lifetime
    retroactive: bool = False      # lifetime change also covers past cohorts
    provenance: str = "assumption"
    # Share of the AT-REST part of an asset's exposure the action removes. None
    # means the action cannot protect stored data (0.0). Only used when
    # ModelOptions.channel_aware is True; otherwise `effectiveness` applies to
    # the whole asset (the original, coarser model).
    rest_effectiveness: float = None


@dataclass(frozen=True)
class Scenario:
    name: str
    arrival_year: float
    probability: float


@dataclass(frozen=True)
class VendorPolicy:
    """How vendor-blocked assets treat vendor-dependent actions.

    mode "blocked": such actions are unavailable.
    mode "delayed": available, but only after `delay_years` extra years.
    """
    mode: str = "blocked"
    delay_years: float = 4.0

    def __post_init__(self):
        if self.mode not in ("blocked", "delayed"):
            raise ValueError(f"Unknown vendor mode: {self.mode}")


@dataclass(frozen=True)
class Option:
    asset_id: str
    action: str
    cost: int
    exposure: float


@dataclass
class Problem:
    assets: tuple
    options: dict       # asset_id -> [Option, ...], defer first
    actions: tuple
    scenarios: tuple
    vendor: VendorPolicy
    horizon: int
    model_options: ModelOptions = DEFAULT_OPTIONS


for _action in (
    Action("defer", 0.0, 0.0, math.inf, ("kex", "sig"), False),
    Action("compensate", 0.15, 0.5, 1.0, ("kex",), False),
    Action("retain", 0.10, 0.0, 1.0, ("kex",), False, lifetime_factor=0.5),
    Action("retain_purge", 0.25, 0.0, 2.0, ("kex",), False,
           lifetime_factor=0.5, retroactive=True),
    Action("hybridize", 0.40, 0.9, 2.0, ("kex",), True),
    # migrate also re-keys and re-wraps stored data (assumed 100% of the at-rest part)
    Action("migrate", 1.00, 1.0, 4.0, ("kex",), True, rest_effectiveness=1.0),
    Action("compensate_sig", 0.20, 0.3, 1.0, ("sig",), False),
    Action("migrate_sig", 1.00, 1.0, 5.0, ("sig",), True),
):
    register_action(_action)

# Named scenario sets. Years are assumptions; the central set is checked
# against the Global Risk Institute 10-year range in tests (see provenance).
SCENARIO_SETS = {
    "central-v1": (
        Scenario("early", 8.0, 0.25),
        Scenario("central", 15.0, 0.50),
        Scenario("late", 25.0, 0.25),
    ),
    # Short-horizon sensitivity set (assumption, not a forecast): quantum
    # arrival in 5 / 7 / 9 years, same probabilities as the central set.
    # Calibrated to the 2025 Quantum Threat Timeline range for 10 years (28%-49%,
    # as reported by Baradziej 2026 and Shaw 2026; the primary 2025 report was
    # not read): P(<=10y) = 0.38, P(<=15y) = 0.65 (Shaw quotes 51%-70%).
    "gri2025-v1": (
        Scenario("early", 8.0, 0.38),
        Scenario("central", 15.0, 0.27),
        Scenario("late", 25.0, 0.35),
    ),
    "short-v1": (
        Scenario("early", 5.0, 0.25),
        Scenario("central", 7.0, 0.50),
        Scenario("late", 9.0, 0.25),
    ),
}
SCENARIOS = SCENARIO_SETS["central-v1"]


def shift_scenarios(scenarios, delta_years):
    return tuple(
        replace(s, arrival_year=max(1.0, s.arrival_year + delta_years))
        for s in scenarios
    )


SCALED_ACTIONS = ("compensate", "compensate_sig", "retain", "retain_purge", "hybridize")


def scale_effectiveness(actions, factor, names=SCALED_ACTIONS):
    """Scale how well the named actions work (capped). For retention actions
    the lifetime reduction (1 - lifetime_factor) is scaled."""
    scaled = []
    for a in actions:
        if a.name not in names:
            scaled.append(a)
            continue
        scaled.append(replace(
            a,
            effectiveness=min(1.0, a.effectiveness * factor),
            lifetime_factor=min(1.0, max(0.0, 1.0 - (1.0 - a.lifetime_factor) * factor)),
        ))
    return tuple(scaled)


def is_available(asset, action, vendor=VendorPolicy()):
    if asset.role not in action.roles:
        return False
    if action.needs_vendor and asset.vendor_blocked and vendor.mode == "blocked":
        return False
    return True


def extra_delay(asset, action, vendor=VendorPolicy()):
    if action.needs_vendor and asset.vendor_blocked and vendor.mode == "delayed":
        return vendor.delay_years
    return 0.0


def action_cost(asset, action):
    """Integer cost in k units. Defer is free; anything else costs at least 1."""
    if action.cost_factor == 0:
        return 0
    return max(1, round(BASE_COST_K * asset.complexity * action.cost_factor))


def _cohort_total(life0, floor, eff, delay, lf, retro, arrival, horizon, window):
    """Number of exposed cohort-equivalents for one part of a key-exchange asset."""
    total = 0.0
    for cohort in range(horizon):
        if window == "before_arrival" and cohort >= arrival:
            continue                        # recorded after arrival: not harvested
        life = life0
        if lf < 1.0 and (retro or cohort >= delay):
            life = min(life, max(floor, life * lf))
        if cohort + life <= arrival:
            continue
        total += (1.0 - eff) if cohort >= delay else 1.0
    return total


def scenario_exposure(asset, action, arrival_year, horizon=HORIZON_YEARS, delay_extra=0.0,
                      opts=DEFAULT_OPTIONS):
    delay = action.delay_years + delay_extra
    if asset.role == "sig":
        unprotected = delay > arrival_year
        factor = 1.0 if unprotected else 1.0 - action.effectiveness
        return asset.weight * SIG_EQUIVALENT_YEARS * factor

    life0, floor = asset.data_lifetime_years, asset.retention_floor_years
    if not opts.channel_aware:
        return asset.weight * _cohort_total(
            life0, floor, action.effectiveness, delay, action.lifetime_factor,
            action.retroactive, arrival_year, horizon, opts.harvest_window)

    t = transit_share(asset)
    rest_eff = action.rest_effectiveness or 0.0
    in_transit = _cohort_total(life0, floor, action.effectiveness, delay, 1.0,
                               False, arrival_year, horizon, opts.harvest_window)
    at_rest = _cohort_total(life0, floor, rest_eff, delay, action.lifetime_factor,
                            action.retroactive, arrival_year, horizon, opts.harvest_window)
    return asset.weight * (t * in_transit + (1.0 - t) * at_rest)


def expected_exposure(asset, action, scenarios=SCENARIOS, horizon=HORIZON_YEARS,
                      delay_extra=0.0, opts=DEFAULT_OPTIONS):
    return sum(
        s.probability * scenario_exposure(asset, action, s.arrival_year, horizon, delay_extra, opts)
        for s in scenarios
    )


def full_migration_cost(assets):
    """Cost to fully migrate every asset (ignores vendor blocking)."""
    total = 0
    for a in assets:
        name = "migrate" if a.role == "kex" else "migrate_sig"
        total += action_cost(a, ACTION_REGISTRY[name])
    return total


def make_problem(assets, actions=None, scenarios=SCENARIOS, vendor=VendorPolicy(),
                 horizon=HORIZON_YEARS, model_options=DEFAULT_OPTIONS):
    actions = tuple(actions) if actions is not None else default_actions()
    assets = tuple(assets)
    options = {}
    for asset in assets:
        options[asset.asset_id] = [
            Option(
                asset.asset_id, action.name, action_cost(asset, action),
                expected_exposure(asset, action, scenarios, horizon,
                                  extra_delay(asset, action, vendor), model_options),
            )
            for action in actions
            if is_available(asset, action, vendor)
        ]
    return Problem(assets, options, actions, tuple(scenarios), vendor, horizon, model_options)
