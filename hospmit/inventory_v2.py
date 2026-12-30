from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


CHANNEL_KEYS = ("wan_transit", "lan_transit", "at_rest_db", "backup_archive")


@dataclass(frozen=True)
class InventoryAsset:
    asset_id: str
    name: str
    category: str
    role: str  # "kex" | "sig" | "hybrid"
    complexity: int  # 1..7 (no silent 5-cap)
    cost_units: float
    data_lifetime_years: int
    retention_floor_years: int
    source_type: str  # "oss_reference" | "synthetic_stress" | "tls_scan"
    channel_shares: dict[str, float] = field(default_factory=dict)
    tags: tuple[str, ...] = ()

    def validate(self) -> None:
        if not (1 <= self.complexity <= 7):
            raise ValueError(f"{self.asset_id}: complexity {self.complexity} outside [1, 7]")
        if self.cost_units <= 0:
            raise ValueError(f"{self.asset_id}: cost_units must be > 0")
        if self.data_lifetime_years < 1:
            raise ValueError(f"{self.asset_id}: data_lifetime_years must be >= 1")
        if self.retention_floor_years < 0:
            raise ValueError(f"{self.asset_id}: retention_floor_years must be >= 0")
        if self.role not in {"kex", "sig", "hybrid"}:
            raise ValueError(f"{self.asset_id}: unsupported role {self.role!r}")
        if self.channel_shares:
            missing = set(CHANNEL_KEYS) - set(self.channel_shares.keys())
            if missing:
                raise ValueError(f"{self.asset_id}: missing channel keys {sorted(missing)}")
            total = sum(self.channel_shares.values())
            if abs(total - 1.0) > 1e-6:
                raise ValueError(f"{self.asset_id}: channel_shares sum to {total:.6f}, expected 1.0")


DEFAULT_CATEGORY_PROFILES: dict[str, dict[str, Any]] = {
    "ehr_core": {
        "role": "kex",
        "base_complexity": 6,
        "lifetime": 25,
        "retention_floor": 7,
        "channels": {"wan_transit": 0.20, "lan_transit": 0.20, "at_rest_db": 0.40, "backup_archive": 0.20},
    },
    "pacs_imaging": {
        "role": "kex",
        "base_complexity": 5,
        "lifetime": 20,
        "retention_floor": 7,
        "channels": {"wan_transit": 0.25, "lan_transit": 0.25, "at_rest_db": 0.30, "backup_archive": 0.20},
    },
    "hl7_fhir_gateway": {
        "role": "sig",
        "base_complexity": 4,
        "lifetime": 10,
        "retention_floor": 3,
        "channels": {"wan_transit": 0.45, "lan_transit": 0.25, "at_rest_db": 0.20, "backup_archive": 0.10},
    },
    "iam_sso": {
        "role": "sig",
        "base_complexity": 4,
        "lifetime": 8,
        "retention_floor": 2,
        "channels": {"wan_transit": 0.40, "lan_transit": 0.30, "at_rest_db": 0.20, "backup_archive": 0.10},
    },
    "backup_replica": {
        "role": "kex",
        "base_complexity": 3,
        "lifetime": 15,
        "retention_floor": 7,
        "channels": {"wan_transit": 0.10, "lan_transit": 0.05, "at_rest_db": 0.15, "backup_archive": 0.70},
    },
    "billing_payments": {
        "role": "sig",
        "base_complexity": 3,
        "lifetime": 7,
        "retention_floor": 5,
        "channels": {"wan_transit": 0.35, "lan_transit": 0.20, "at_rest_db": 0.30, "backup_archive": 0.15},
    },
}


def load_inventory_json(path: str | Path) -> list[InventoryAsset]:
    payload = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    source_type = payload.get("metadata", {}).get("source_type", "oss_reference")
    assets: list[InventoryAsset] = []
    for raw in payload["assets"]:
        asset = InventoryAsset(
            asset_id=raw["asset_id"],
            name=raw["name"],
            category=raw["category"],
            role=raw["role"],
            complexity=int(raw["complexity"]),
            cost_units=float(raw["cost_units"]),
            data_lifetime_years=int(raw["data_lifetime_years"]),
            retention_floor_years=int(raw["retention_floor_years"]),
            source_type=raw.get("source_type", source_type),
            channel_shares=dict(raw.get("channel_shares", {})),
            tags=tuple(raw.get("tags", [])),
        )
        asset.validate()
        assets.append(asset)
    ids = [a.asset_id for a in assets]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate asset_id detected in inventory")
    return assets


def build_structured_inventory(
    n_assets: int = 24,
    seed: int = 0,
    source_type: str = "synthetic_stress",
) -> list[InventoryAsset]:
    import random

    rng = random.Random(seed)
    categories = list(DEFAULT_CATEGORY_PROFILES.keys())
    assets: list[InventoryAsset] = []

    for i in range(n_assets):
        cat = categories[i % len(categories)]
        prof = DEFAULT_CATEGORY_PROFILES[cat]
        jitter = rng.choice([-1, 0, 0, 1])
        complexity = min(7, max(1, int(prof["base_complexity"]) + jitter))
        cost_units = round(rng.uniform(0.6, 2.8) * (1.0 + 0.15 * (complexity - 3)), 3)
        asset = InventoryAsset(
            asset_id=f"HOSP-{i+1:03d}",
            name=f"{cat} node #{i+1}",
            category=cat,
            role=prof["role"],
            complexity=complexity,
            cost_units=cost_units,
            data_lifetime_years=prof["lifetime"],
            retention_floor_years=prof["retention_floor"],
            source_type=source_type,
            channel_shares=dict(prof["channels"]),
            tags=(cat, source_type),
        )
        asset.validate()
        assets.append(asset)
    return assets
