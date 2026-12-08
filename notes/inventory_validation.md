# Inventory Validation Report

**Project:** Action-Aware Post-Quantum Mitigation Planning for Hospital Cryptographic Inventories

**Validation date:** 8 December 2026

## Dataset summary

- Total public-facing endpoints: 10
- Total certificate records: 38
- Sectors: Big Tech, Banking, Universities, Government, Hospitals
- Endpoints per sector: 2

## TLS observations

| TLS Version | Supported Endpoints |
|---|---:|
| TLS 1.0 | 2/10 |
| TLS 1.1 | 2/10 |
| TLS 1.2 | 9/10 |
| TLS 1.3 | 9/10 |

## Hybrid PQ key exchange

- Detected: 5 endpoints
- Not detected: 5 endpoints
- Mixed: 0 endpoints
- Unknown: 0 endpoints

## Certificate inventory

- Total certificate records: 38
- Certificate records extracted from SSLyze JSON scan results.
- Certificate public-key types, key sizes, signature algorithms, issuers and expiry dates recorded.

## Validation

- 10 site records successfully generated.
- 38 certificate records successfully generated.
- TLS results aggregated across deployments.
- PQ key exchange status handled using true, false, MIXED and UNKNOWN.
- Raw scan JSON files retained for reproducibility.

## Limitations

This is a small exploratory sample containing two public-facing endpoints per sector. The findings must not be generalized to entire organizations or sectors. Hybrid key exchange detection does not establish complete post-quantum readiness. Certificate authentication and TLS key exchange are separate cryptographic functions.