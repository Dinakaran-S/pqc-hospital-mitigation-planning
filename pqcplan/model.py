"""Exposure and mitigation-action model for hospital cryptographic assets.

Parameters here are ASSUMPTIONS unless pqcplan/provenance.py says otherwise.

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


for _action in (
    Action("defer", 0.0, 0.0, math.inf, ("kex", "sig"), False),
    Action("compensate", 0.15, 0.5, 1.0, ("kex",), False),
    Action("retain", 0.10, 0.0, 1.0, ("kex",), False, lifetime_factor=0.5),
    Action("retain_purge", 0.25, 0.0, 2.0, ("kex",), False,
           lifetime_factor=0.5, retroactive=True),
    Action("hybridize", 0.40, 0.9, 2.0, ("kex",), True),
    Action("migrate", 1.00, 1.0, 4.0, ("kex",), True),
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


def scenario_exposure(asset, action, arrival_year, horizon=HORIZON_YEARS, delay_extra=0.0):
    delay = action.delay_years + delay_extra
    if asset.role == "sig":
        unprotected = delay > arrival_year
        factor = 1.0 if unprotected else 1.0 - action.effectiveness
        return asset.weight * SIG_EQUIVALENT_YEARS * factor

    total = 0.0
    for cohort in range(horizon):
        life = asset.data_lifetime_years
        if action.lifetime_factor < 1.0 and (action.retroactive or cohort >= delay):
            life = min(life, max(asset.retention_floor_years,
                                 life * action.lifetime_factor))
        if cohort + life <= arrival_year:
            continue
        total += (1.0 - action.effectiveness) if cohort >= delay else 1.0
    return asset.weight * total


def expected_exposure(asset, action, scenarios=SCENARIOS, horizon=HORIZON_YEARS,
                      delay_extra=0.0):
    return sum(
        s.probability * scenario_exposure(asset, action, s.arrival_year, horizon, delay_extra)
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
                 horizon=HORIZON_YEARS):
    actions = tuple(actions) if actions is not None else default_actions()
    assets = tuple(assets)
    options = {}
    for asset in assets:
        options[asset.asset_id] = [
            Option(
                asset.asset_id, action.name, action_cost(asset, action),
                expected_exposure(asset, action, scenarios, horizon,
                                  extra_delay(asset, action, vendor)),
            )
            for action in actions
            if is_available(asset, action, vendor)
        ]
    return Problem(assets, options, actions, tuple(scenarios), vendor, horizon)
