from __future__ import annotations

from dataclasses import dataclass

from hospmit.inventory_v2 import InventoryAsset


@dataclass(frozen=True)
class ExposureConfig:
    arrival_year: float = 12.0
    horizon_years: int = 20
    retroactive_purge_exfiltrated: bool = False  # True only for explicit ablation runs


@dataclass(frozen=True)
class ActionSpec:
    action: str  # "defer" | "migrate" | "hybridize" | "compensate" | "retain"
    delay_years: float = 0.0
    transit_effectiveness: float = 0.0
    rest_effectiveness: float = 0.0
    retention_years: int | None = None
    rekeys_stored_kex: bool = False


def compute_asset_exposure(
    asset: InventoryAsset,
    spec: ActionSpec,
    cfg: ExposureConfig,
) -> dict[str, float]:
    """Compute decoupled storage, HNDL, and total residual exposure for one asset."""
    asset.validate()

    effective_retention = asset.data_lifetime_years
    if spec.retention_years is not None:
        effective_retention = max(asset.retention_floor_years, int(spec.retention_years))

    channels = asset.channel_shares or {
        "wan_transit": 0.25,
        "lan_transit": 0.25,
        "at_rest_db": 0.30,
        "backup_archive": 0.20,
    }
    transit_share = channels["wan_transit"] + channels["lan_transit"]
    rest_share = channels["at_rest_db"] + channels["backup_archive"]

    # Cohort horizon [0, horizon_years)
    cohort_hndl = 0.0
    cohort_storage = 0.0
    n_cohorts = max(1, cfg.horizon_years)

    for cohort in range(n_cohorts):
        # Record confidentiality still active at CRQC arrival
        still_sensitive = (cohort + asset.data_lifetime_years) > cfg.arrival_year
        if not still_sensitive:
            continue

        # Record still present in hospital storage at arrival (bounded by floor)
        still_on_disk = (cohort + effective_retention) > cfg.arrival_year

        active_after_delay = cohort >= spec.delay_years
        if spec.action == "migrate":
            t_eff = spec.transit_effectiveness if active_after_delay else 0.0
            if asset.role == "kex" and spec.rekeys_stored_kex and active_after_delay:
                r_eff = spec.rest_effectiveness
            else:
                r_eff = 0.0
        elif spec.action == "hybridize":
            t_eff = spec.transit_effectiveness if active_after_delay else 0.0
            r_eff = 0.0
        elif spec.action == "compensate":
            t_eff = spec.transit_effectiveness if active_after_delay else 0.0
            r_eff = 0.0
        elif spec.action == "retain":
            t_eff = 0.0
            r_eff = 0.0
        else:
            t_eff = 0.0
            r_eff = 0.0

        # Exfiltrated traffic cannot be retroactively purged by local retention deletion
        if cfg.retroactive_purge_exfiltrated and spec.action == "retain" and not still_on_disk:
            hndl_factor = 0.0
        else:
            hndl_factor = 1.0 - t_eff

        storage_factor = (1.0 - r_eff) if still_on_disk else 0.0

        cohort_hndl += transit_share * max(0.0, hndl_factor)
        cohort_storage += rest_share * max(0.0, storage_factor)

    hndl_exposure = cohort_hndl / n_cohorts
    storage_exposure = cohort_storage / n_cohorts
    return {
        "hndl_exposure": round(hndl_exposure, 6),
        "storage_exposure": round(storage_exposure, 6),
        "total_exposure": round(hndl_exposure + storage_exposure, 6),
    }