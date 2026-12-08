
import json
import csv
from pathlib import Path
from cryptography import x509
from cryptography.hazmat.primitives.asymmetric import rsa, ec

BASE = Path(__file__).resolve().parent.parent
RAW_DATA = BASE / "data" / "raw"
PROCESSED_DATA = BASE / "data" / "processed"

# JSON filename, website, sector
SITES = [
    ("20261207_054247Z_cloudflare.json", "www.cloudflare.com", "Big Tech"),
    ("20261207_062636Z_google.json", "www.google.com", "Big Tech"),
    ("20261208_053738Z_sbi.json", "www.sbi.co.in", "Bank"),
    ("20261208_054512Z_hdfc.json", "www.hdfcbank.com", "Bank"),
    ("20261208_101850Z_iitm.json", "www.iitm.ac.in", "University"),
    ("20261208_103642Z_amrita.json", "www.amrita.edu", "University"),
    ("20261208_104121Z_india_gov.json", "www.india.gov.in", "Government"),
    ("20261208_104452Z_meity.json", "www.meity.gov.in", "Government"),
    ("20261208_104818Z_apollo.json", "www.apollohospitals.com", "Hospital"),
    ("20261208_114553Z_aiims_hospital.json", "www.aiims.edu", "Hospital"),
]

site_rows = []
cert_rows = []


def load_json(filename):
    with open(RAW_DATA / filename, encoding="utf-8") as f:
        return json.load(f)


def get_tls_support(result, version):
    section = result.get(version + "_cipher_suites") or {}

    if section.get("status") != "COMPLETED":
        return "UNKNOWN"

    tls_result = section.get("result") or {}
    value = tls_result.get("is_tls_version_supported")

    if value is True:
        return "true"
    elif value is False:
        return "false"

    return "UNKNOWN"


def aggregate_status(statuses):
    if not statuses or "UNKNOWN" in statuses:
        return "UNKNOWN"

    if all(status == "true" for status in statuses):
        return "true"

    if all(status == "false" for status in statuses):
        return "false"

    return "MIXED"


for filename, site, sector in SITES:

    data = load_json(filename)
    deployments = data.get("server_scan_results", [])

    ips = []
    pq_groups = set()
    pq_statuses = []

    tls_statuses = {
        "tls_1_0": [],
        "tls_1_1": [],
        "tls_1_2": [],
        "tls_1_3": [],
    }

    for deployment_index, deployment in enumerate(deployments, 1):

        location = deployment.get("server_location") or {}
        ip = location.get("ip_address")

        if ip and ip not in ips:
            ips.append(ip)

        result = deployment.get("scan_result") or {}

        # Collect TLS results
        for version in tls_statuses:
            tls_statuses[version].append(
                get_tls_support(result, version)
            )

        # Collect PQ key exchange results
        groups_scan = result.get("supported_groups") or {}

        if groups_scan.get("status") == "COMPLETED":

            groups_result = groups_scan.get("result") or {}

            groups = groups_result.get(
                "supported_post_quantum_groups"
            )

            pq_groups.update(groups or [])

            pq_value = groups_result.get(
                "supports_post_quantum_key_exchange"
            )

            if pq_value is True:
                pq_statuses.append("true")
            elif pq_value is False:
                pq_statuses.append("false")
            else:
                pq_statuses.append("UNKNOWN")

        else:
            pq_statuses.append("UNKNOWN")

        # Extract certificate chains
        cert_info = result.get("certificate_info") or {}
        cert_result = cert_info.get("result") or {}

        for dep_cert_index, deployment_cert in enumerate(
            cert_result.get("certificate_deployments", [])
        ):

            chain = deployment_cert.get(
                "received_certificate_chain", []
            )

            for cert_index, item in enumerate(chain):

                cert = x509.load_pem_x509_certificate(
                    item["as_pem"].encode()
                )

                key = cert.public_key()

                if isinstance(key, rsa.RSAPublicKey):
                    key_type = "RSA"
                elif isinstance(key, ec.EllipticCurvePublicKey):
                    key_type = "EC"
                else:
                    key_type = type(key).__name__

                cert_rows.append({
                    "site": site,
                    "server_deployment": deployment_index,
                    "deployment": dep_cert_index + 1,
                    "chain_position": cert_index + 1,
                    "certificate_role": (
                        "leaf" if cert_index == 0 else "chain"
                    ),
                    "key_type": key_type,
                    "key_bits": key.key_size,
                    "sig_alg": cert.signature_algorithm_oid._name,
                    "subject": cert.subject.rfc4514_string(),
                    "issuer": cert.issuer.rfc4514_string(),
                    "not_before": cert.not_valid_before_utc.isoformat(),
                    "not_after": cert.not_valid_after_utc.isoformat(),
                    "is_self_issued": str(
                        cert.subject == cert.issuer
                    ).lower(),
                    "chain_length": len(chain),
                })

    # Aggregate TLS results
    tls_final = {
        version: aggregate_status(statuses)
        for version, statuses in tls_statuses.items()
    }

    # Aggregate PQ key exchange results
    pq_detected = aggregate_status(pq_statuses)

    # Create one inventory row per site
    site_rows.append({
        "scan_start_utc": data.get("date_scans_started", ""),
        "scan_end_utc": data.get("date_scans_completed", ""),
        "site": site,
        "sector": sector,
        "resolved_ips": ";".join(ips),
        "provider": "Not verified",
        "tls10": tls_final["tls_1_0"],
        "tls11": tls_final["tls_1_1"],
        "tls12": tls_final["tls_1_2"],
        "tls13": tls_final["tls_1_3"],
        "hybrid_kex": pq_detected,
        "hybrid_groups": ";".join(sorted(pq_groups)),
        "detection_method": "SSLyze 7.0.1 supported_groups scan",
        "notes": ""
    })


def write_csv(filename, rows):

    if not rows:
        print("No records:", filename)
        return

    with open(
        PROCESSED_DATA / filename,
        "w",
        newline="",
        encoding="utf-8"
    ) as f:

        writer = csv.DictWriter(
            f,
            fieldnames=rows[0].keys()
        )

        writer.writeheader()
        writer.writerows(rows)


# Generate processed inventory files
PROCESSED_DATA.mkdir(parents=True, exist_ok=True)

write_csv("sites.csv", site_rows)
write_csv("certs.csv", cert_rows)

print("EXTRACTION COMPLETE")
print("Sites:", len(site_rows))
print("Certificates:", len(cert_rows))
print("Files created: data/processed/sites.csv and data/processed/certs.csv")
