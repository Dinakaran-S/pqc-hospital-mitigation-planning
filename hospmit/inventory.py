"""Versioned SYNTHETIC hospital cryptographic inventory generator.

Nothing here was measured. Categories are illustrative hospital systems and
every number is an assumption. Inventories are a pure function of
(GENERATOR_VERSION, n_assets, seed, vendor_blocked_share); changing any
distribution below requires bumping GENERATOR_VERSION so published results
stay attributable to a fixed benchmark. tests/test_inventory.py pins a hash.
"""

import csv
import hashlib
import json
from pathlib import Path

import numpy as np

from .model import Asset

GENERATOR_VERSION = "hospmit-inventory-v1.0"

# category: (role, share, lifetime_yr, weight, complexity, vendor_propensity, retention_floor_yr)
# All values are assumptions. Floors approximate "records must be kept for
# some years"; real retention law varies by jurisdiction and record type.
CATEGORIES = {
    "ehr_core":          ("kex", 0.08, 30, 10.0, 6, 0.8, 10),
    "patient_portal":    ("kex", 0.08, 10, 4.0, 3, 0.4, 6),
    "pacs_archive":      ("kex", 0.08, 25, 6.0, 5, 1.5, 10),
    "imaging_modality":  ("kex", 0.12, 25, 3.0, 4, 2.5, 10),
    "bedside_device":    ("kex", 0.12, 8, 1.5, 4, 3.0, 2),
    "lab_interface":     ("kex", 0.10, 20, 3.0, 3, 1.2, 7),
    "health_exchange":   ("kex", 0.06, 30, 6.0, 4, 1.0, 10),
    "remote_access_vpn": ("kex", 0.06, 15, 5.0, 3, 0.8, 1),
    "backup_replica":    ("kex", 0.08, 30, 6.0, 3, 0.6, 10),
    "billing_payments":  ("kex", 0.06, 7, 3.0, 3, 0.8, 7),
    "firmware_signing":  ("sig", 0.06, 15, 4.0, 5, 2.0, 0),
    "internal_pki":      ("sig", 0.06, 10, 6.0, 4, 0.3, 0),
    "identity_provider": ("sig", 0.04, 10, 5.0, 3, 0.5, 0),
}

FIELDS = [
    "asset_id", "category", "role", "data_lifetime_years", "weight",
    "complexity", "vendor_blocked", "retention_floor_years",
    "synthetic", "generator_version",
]


def generate_inventory(n_assets=60, seed=0, vendor_blocked_share=0.30):
    """Return a list of Asset.

    Non-vendor attributes depend only on (n_assets, seed). A larger
    vendor_blocked_share blocks a superset of a smaller share's assets.
    """
    rng = np.random.default_rng(seed)
    names = list(CATEGORIES)
    shares = np.array([CATEGORIES[n][1] for n in names])
    picks = rng.choice(len(names), size=n_assets, p=shares / shares.sum())
    life_noise = rng.uniform(0.7, 1.3, n_assets)
    weight_noise = rng.lognormal(0.0, 0.4, n_assets)
    complexity_noise = rng.integers(-1, 2, n_assets)
    u = rng.uniform(0.01, 1.0, n_assets)

    drafts = []
    for i, k in enumerate(picks):
        name = names[k]
        role, _, life, weight, cx, prop, floor = CATEGORIES[name]
        life_i = round(life * life_noise[i], 1)
        drafts.append({
            "asset_id": f"A{i:03d}",
            "category": name,
            "role": role,
            "life": life_i,
            "weight": round(weight * weight_noise[i], 2),
            "complexity": int(max(1, cx + complexity_noise[i])),
            "floor": float(min(floor, life_i)),
            "score": u[i] / prop,   # lower = more likely vendor-blocked
        })

    n_blocked = int(round(vendor_blocked_share * n_assets))
    blocked_ids = {
        d["asset_id"] for d in sorted(drafts, key=lambda d: d["score"])[:n_blocked]
    }
    return [
        Asset(d["asset_id"], d["category"], d["role"], d["life"], d["weight"],
              d["complexity"], d["asset_id"] in blocked_ids, d["floor"])
        for d in drafts
    ]


def inventory_hash(assets):
    """Stable SHA-256 of an inventory (order and values)."""
    rows = [
        [a.asset_id, a.category, a.role, a.data_lifetime_years, a.weight,
         a.complexity, a.vendor_blocked, a.retention_floor_years]
        for a in assets
    ]
    return hashlib.sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest()


def write_inventory_csv(assets, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        for a in assets:
            writer.writerow({
                "asset_id": a.asset_id, "category": a.category, "role": a.role,
                "data_lifetime_years": a.data_lifetime_years, "weight": a.weight,
                "complexity": a.complexity,
                "vendor_blocked": str(a.vendor_blocked).lower(),
                "retention_floor_years": a.retention_floor_years,
                "synthetic": "true", "generator_version": GENERATOR_VERSION,
            })
