"""Extract the supplementary scans (not part of the 10-endpoint inventory).

Includes the earlier AIIMS exam-portal scan and the Apollo recheck, so the
paper can report both AIIMS endpoints. Writes data/processed/sites_supplementary.csv.
Uses only the standard library.
"""

import csv
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
RAW_DATA = BASE / "data" / "raw"
PROCESSED_DATA = BASE / "data" / "processed"

# JSON filename, website, sector, why it is supplementary
SUPPLEMENTARY = [
    ("20261208_105355Z_aiims.json", "www.aiimsexams.ac.in", "Hospital",
     "earlier AIIMS exam-portal scan; the main AIIMS endpoint in sites.csv is www.aiims.edu"),
    ("20261208_115321Z_apollo_recheck.json", "www.apollohospitals.com", "Hospital",
     "recheck of the Apollo scan in sites.csv"),
]


def tls_supported(result, version):
    section = result.get(version + "_cipher_suites") or {}
    if section.get("status") != "COMPLETED":
        return "UNKNOWN"
    value = (section.get("result") or {}).get("is_tls_version_supported")
    return {True: "true", False: "false"}.get(value, "UNKNOWN")


def main():
    rows = []
    for filename, site, sector, reason in SUPPLEMENTARY:
        with open(RAW_DATA / filename, encoding="utf-8") as f:
            data = json.load(f)
        deployment = data["server_scan_results"][0]
        result = deployment.get("scan_result") or {}
        groups = (result.get("supported_groups") or {}).get("result") or {}
        pq = groups.get("supported_post_quantum_groups") or []
        rows.append({
            "scan_start_utc": data.get("date_scans_started", ""),
            "site": site,
            "sector": sector,
            "resolved_ip": (deployment.get("server_location") or {}).get("ip_address", ""),
            "tls10": tls_supported(result, "tls_1_0"),
            "tls11": tls_supported(result, "tls_1_1"),
            "tls12": tls_supported(result, "tls_1_2"),
            "tls13": tls_supported(result, "tls_1_3"),
            "hybrid_kex": str(bool(pq)).lower(),
            "hybrid_groups": ";".join(sorted(pq)),
            "source_file": filename,
            "reason": reason,
        })
    PROCESSED_DATA.mkdir(parents=True, exist_ok=True)
    with open(PROCESSED_DATA / "sites_supplementary.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print("Supplementary sites:", len(rows))


if __name__ == "__main__":
    main()
