# Day 2 — TLS and Post-Quantum Cryptography Survey

**Project:** Action-Aware Post-Quantum Mitigation Planning for Hospital Cryptographic Inventories

**Date:** 8 December 2026

## 1. Objective

The objective of Day 2 was to expand the initial TLS survey by scanning public-facing endpoints from different sectors, including banking, education, government and healthcare.

The survey aimed to identify:

- Supported TLS protocol versions.
- Certificate public-key algorithms and key sizes.
- Certificate signature algorithms.
- Certificate expiry dates.
- Support for hybrid post-quantum key exchange.

## 2. Methodology

The following tools and libraries were used:

- **Python:** Data extraction and processing.
- **SSLyze 7.0.1:** TLS configuration and supported-group scanning.
- **Cryptography:** X.509 certificate inspection.
- **CSV:** Structured storage of survey results.

The scans examined publicly accessible TLS configurations. No exploitation or intrusive testing was performed.

## 3. Survey Dataset

A total of 10 public-facing endpoints were examined across five categories.

| Category | Website |
|---|---|
| Big Tech | Cloudflare |
| Big Tech | Google |
| Bank | SBI |
| Bank | HDFC Bank |
| University | IIT Madras |
| University | Amrita University |
| Government | India.gov.in |
| Government | MeitY |
| Hospital | Apollo Hospitals |
| Hospital | AIIMS Exams |

## 4. Statistical Findings

| Metric | Result |
|---|---:|
| Total endpoints scanned | 10 |
| TLS 1.3 supported | 10 |
| PQC key exchange detected | 5 |
| PQC key exchange not detected | 5 |
| Endpoints accepting TLS 1.0 or TLS 1.1 | 1 |

### PQC Detection Results

| Website | PQC Key Exchange |
|---|---|
| Cloudflare | Detected |
| Google | Detected |
| SBI | Not detected |
| HDFC Bank | Detected |
| IIT Madras | Not detected |
| Amrita University | Not detected |
| India.gov.in | Detected |
| MeitY | Detected |
| Apollo Hospitals | Not detected |
| AIIMS Exams | Not detected |

PQC detection was based on the supported post-quantum groups reported by SSLyze.

## 5. Important Observations

### Observation 1: TLS 1.3 does not guarantee PQC support

All 10 scanned endpoints supported TLS 1.3, but only five demonstrated support for the tested post-quantum key-exchange groups.

This demonstrates that modern TLS support and post-quantum readiness are separate properties.

### Observation 2: Hybrid PQC support varies

Some endpoints supported hybrid key exchange, particularly `X25519MLKEM768`, while others did not support any of the tested post-quantum groups.

### Observation 3: Conventional certificates coexist with PQC key exchange

Several endpoints with detected hybrid PQC support still used conventional RSA certificates.

This is not contradictory because TLS key exchange and certificate authentication perform different cryptographic functions.

### Observation 4: Legacy TLS support was observed

Google was the only endpoint in this sample accepting TLS 1.0 and TLS 1.1.

This is a configuration observation and does not independently establish that the endpoint is compromised.

## 6. Healthcare Endpoint Observations

Two healthcare-related endpoints were examined:

| Parameter | Apollo Hospitals | AIIMS Exams |
|---|---|---|
| TLS 1.2 | Not accepted in scan | Supported |
| TLS 1.3 | Supported | Supported |
| PQC key exchange | Not detected | Not detected |
| Certificate public key | RSA | RSA |
| Key size | 2048 bits | 2048 bits |
| Certificate signature | SHA256 with RSA | SHA256 with RSA |

Both endpoints used conventional RSA-2048 certificates and did not demonstrate support for the tested hybrid post-quantum groups.

These findings apply only to the scanned public endpoints.

## 7. Limitations

1. The survey contains only 10 public-facing endpoints.
2. The observations represent the configurations visible at the time of scanning.
3. The results cannot represent the complete cryptographic infrastructure of an organization.
4. PQC key-exchange support does not establish PQC certificate-signature support.
5. Some certificate fields remain unverified for SBI and HDFC Bank.
6. Apollo's TLS 1.2 result should be treated as an endpoint-level observation requiring further validation.
7. The dataset is exploratory and is not a complete healthcare cryptographic inventory.

## 8. Research