from __future__ import annotations

from dataclasses import dataclass
import statistics

from hospmit.harm_sim_v2 import SimConfig, simulate_asset_exposure
from hospmit.inventory_v2 import InventoryAsset, build_structured_inventory
from hospmit.model_v2 import ActionSpec, ExposureConfig


VALID_WINDOWS = ("before_arrival",)


@dataclass(frozen=True)
class Phase2Config:
    n_assets: int = 24
    seed: int = 42
    window: str = "before_arrival"
    arrival_year: float = 12.0
    horizon_years: int = 20
    n_draws: int = 500
    wan_harvest_mult: float = 1.0

    def validate(self) -> None:
        if self.window not in VALID_WINDOWS:
            raise ValueError(
                f"Unsupported window {self.window!r}; retired 'all' window is not allowed in Phase 2 v2."
            )


def run_phase2_summary(cfg: Phase2Config) -> dict[str, float | int | str]:
    """Run an isolated Phase 2 sweep without mutating module globals."""
    cfg.validate()
    assets: list[InventoryAsset] = build_structured_inventory(
        n_assets=cfg.n_assets,
        seed=cfg.seed,
        source_type="synthetic_stress",
    )
    exp_cfg = ExposureConfig(
        arrival_year=cfg.arrival_year,
        horizon_years=cfg.horizon_years,
        retroactive_purge_exfiltrated=False,
    )
    sim_cfg = SimConfig(
        n_draws=cfg.n_draws,
        seed=cfg.seed,
        mean_preserve_mult=True,
        wan_harvest_mult=cfg.wan_harvest_mult,
    )

    defer_spec = ActionSpec(action="defer")
    migrate_spec = ActionSpec(
        action="migrate",
        delay_years=2.0,
        transit_effectiveness=1.0,
        rest_effectiveness=1.0,
        rekeys_stored_kex=True,
    )

    leads: list[float] = []
    for asset in assets:
        base_mean = simulate_asset_exposure(asset, defer_spec, exp_cfg, sim_cfg)["mean"]
        mig_mean = simulate_asset_exposure(asset, migrate_spec, exp_cfg, sim_cfg)["mean"]
        leads.append(base_mean - mig_mean)

    n = len(leads)
    over_002 = sum(1 for x in leads if x > 0.02)
    return {
        "window": cfg.window,
        "n_assets": n,
        "median_lead": round(float(statistics.median(leads)), 6),
        "mean_lead": round(float(statistics.mean(leads)), 6),
        "share_lead_over_0_02": round(over_002 / n, 4),
    }