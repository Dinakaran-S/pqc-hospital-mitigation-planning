"""Print one line describing a SSLyze JSON file: STATUS|scan_status|ip|tls13|groups.
STATUS is OK, INVALID_TARGET, BAD_JSON or EMPTY. Usage: python scripts/check_scan.py FILE"""
import json
import sys


def describe(path):
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
    except Exception:
        return "BAD_JSON|||||"
    if d.get("invalid_server_strings"):
        return "INVALID_TARGET|||||"
    res = d.get("server_scan_results") or []
    if not res:
        return "EMPTY|||||"
    r = res[0]
    sr = r.get("scan_result") or {}
    tls13 = (sr.get("tls_1_3_cipher_suites") or {}).get("status", "")
    groups = (sr.get("supported_groups") or {}).get("status", "")
    ip = (r.get("server_location") or {}).get("ip_address", "")
    return "OK|%s|%s|%s|%s" % (r.get("scan_status", ""), ip, tls13, groups)


if __name__ == "__main__":
    print(describe(sys.argv[1]))
