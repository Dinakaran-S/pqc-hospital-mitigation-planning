"""Ground hybridize/migrate cost assumptions in this repo's ML-KEM benchmark.

Source: data/processed/mlkem_benchmark_release.csv (liboqs 0.16.0, Release
build, AMD Ryzen 7 5800H desktop CPU, Windows 11; see
docs/mlkem_benchmark_methodology.md).

CAVEAT: desktop-CPU numbers. They say nothing about embedded or legacy
medical devices, which may be tens to hundreds of times slower; the slowdown
factors below are ILLUSTRATIVE, not measurements.

What the numbers support: the cryptographic computation of ML-KEM is tens of
microseconds, so compute is not the cost driver of hybridize or migrate on
servers. The costs in the model (integration, testing, vendor coordination)
are therefore assumptions about labour and downtime, not about CPU time.
What can matter is message size: hybrid key shares add roughly a kilobyte
per direction, which can affect constrained links.
"""

import csv
import statistics
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
BENCHMARK = BASE / "data" / "processed" / "mlkem_benchmark_release.csv"
X25519_SHARE_BYTES = 32  # X25519 public share; hybrid size = ML-KEM size + 32


def load_benchmark(path=BENCHMARK):
    """Return {algorithm: {metric: median, sizes..., n}}."""
    rows = {}
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            rows.setdefault(r["algorithm"], []).append(r)
    out = {}
    for alg, rs in rows.items():
        stats = {m: statistics.median(float(r[m]) for r in rs)
                 for m in ("keygen_us", "encaps_us", "decaps_us")}
        stats["handshake_us"] = sum(stats.values())
        stats["public_key_bytes"] = int(rs[0]["public_key_bytes"])
        stats["ciphertext_bytes"] = int(rs[0]["ciphertext_bytes"])
        stats["n"] = len(rs)
        stats["library_version"] = rs[0]["library_version"]
        out[alg] = stats
    return out


def hybrid_extra_bytes(stats):
    """Client + server key-share bytes of ML-KEM added to a TLS 1.3 handshake
    (public key sent by client, ciphertext by server)."""
    return stats["public_key_bytes"] + stats["ciphertext_bytes"]


def slowdown_table(stats, factors=(1, 10, 100)):
    """Illustrative ML-KEM handshake compute time on slower hardware (us)."""
    return {f: stats["handshake_us"] * f for f in factors}
