from __future__ import annotations

from dataclasses import dataclass
import numpy as np

from hospmit.inventory_v2 import InventoryAsset
from hospmit.model_v2 import ActionSpec, ExposureConfig, compute_asset_exposure


@dataclass(frozen=True)
class SimConfig:
    n_draws: int = 2000
    seed: int = 42
    sigma_lognormal: float = 0.25
    clip_low: float = 0.4
    clip_high: float = 1.5
    mean_preserve_mult: bool = True
    wan_harvest_mult: float = 1.0  # Explicit ablation knob; 1.0 = no silent WAN skew


def draw_effectiveness_multipliers(cfg: SimConfig) -> np.ndarray:
    """Draw bounded effectiveness multipliers with optional mean-preservation."""
    rng = np.random.default_rng(cfg.seed)
    raw = rng.lognormal(mean=0.0, sigma=cfg.sigma_lognormal, size=cfg.n_draws)
    clipped = np.clip(raw, cfg.clip_low, cfg.clip_high)
    if cfg.mean_preserve_mult:
        mean_val = float(np.mean(clipped))
        if mean_val > 0.0:
            clipped = clipped / mean_val
    return clipped


def simulate_asset_exposure(
    asset: InventoryAsset,
    spec: ActionSpec,
    exp_cfg: ExposureConfig,
    sim_cfg: SimConfig,
) -> dict[str, float]:
    """Run Monte Carlo draws without silent Jensen clipping bias on migrate."""
    mults = draw_effectiveness_multipliers(sim_cfg)
    totals = np.empty(sim_cfg.n_draws, dtype=np.float64)

    base_t = spec.transit_effectiveness
    base_r = spec.rest_effectiveness

    for i, m in enumerate(mults):
        eff_spec = ActionSpec(
            action=spec.action,
            delay_years=spec.delay_years,
            transit_effectiveness=float(np.clip(base_t * m * sim_cfg.wan_harvest_mult, 0.0, 1.0)),
            rest_effectiveness=float(np.clip(base_r * m, 0.0, 1.0)),
            retention_years=spec.retention_years,
            rekeys_stored_kex=spec.rekeys_stored_kex,
        )
        totals[i] = compute_asset_exposure(asset, eff_spec, exp_cfg)["total_exposure"]

    return {
        "mean": round(float(np.mean(totals)), 6),
        "median": round(float(np.median(totals)), 6),
        "p05": round(float(np.percentile(totals, 5)), 6),
        "p95": round(float(np.percentile(totals, 95)), 6),
    }