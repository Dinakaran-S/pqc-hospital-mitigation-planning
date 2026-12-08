
import csv
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
CERTS_FILE = BASE / "data" / "processed" / "certs.csv"


def load_certificates():
    with open(CERTS_FILE, newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def test_no_duplicate_certificate_positions():
    certificates = load_certificates()

    seen = set()

    for cert in certificates:
        key = (
            cert["site"],
            cert["server_deployment"],
            cert["deployment"],
            cert["chain_position"],
        )

        assert key not in seen, f"Duplicate certificate record: {key}"
        seen.add(key)


def test_required_certificate_fields():
    certificates = load_certificates()

    required_fields = [
        "site",
        "server_deployment",
        "deployment",
        "chain_position",
        "key_type",
        "key_bits",
        "subject",
        "issuer",
    ]

    for cert in certificates:
        for field in required_fields:
            assert cert[field].strip(), f"Missing {field}: {cert}"


def test_expected_certificate_count():
    certificates = load_certificates()

    assert len(certificates) == 38
