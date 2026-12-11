# Action-Aware Post-Quantum Mitigation Planning for Hospital Cryptographic Inventories

## Project Status

**Week 1 of 12 — TLS and PQC survey completed.**

The initial endpoint inventory and certificate analysis are complete. The mitigation optimizer has not yet been implemented.

## 1. Problem Statement

Existing post-quantum cryptography (PQC) prioritization approaches often produce migration rankings or migration-only plans.

However, hospitals may depend on long-lived sensitive data, vendor-controlled infrastructure, and systems that cannot be migrated immediately.

This research explores post-quantum mitigation planning as an action-selection problem under budget and vendor constraints. It will compare an action-aware mitigation plan against ranking-based baseline approaches.

## 2. Research Questions

1. How do different baseline migration plans compare with an action-aware mitigation plan?
2. How does residual cryptographic exposure change as the available budget and vendor-blocked share change?
3. How sensitive are mitigation results to assumptions about quantum-computing arrival dates and action effectiveness?

## 3. Repository Structure

```text
pqc-paper/
│
├── data/
│   ├── raw/             # Original SSLyze JSON scan results
│   └── processed/       # Extracted CSV inventories
│
├── notes/               # Research and validation notes
├── src/
│   └── clean_inventory.py
│
├── tests/
│   └── test_certs.py
│
├── docs/                # Supporting research documents
│
├── requirements.txt
├── README.md
└── .gitignore
```

## 4. Technology Stack

- Python 3.14
- SSLyze 7.0.1
- Cryptography 51.0.1
- Pytest
- Git and GitHub

## 5. Dataset

The exploratory survey contains 10 primary public-facing endpoints across five sectors:

| Sector | Endpoints |
|---|---:|
| Big Tech | 2 |
| Banking | 2 |
| Universities | 2 |
| Government | 2 |
| Hospitals | 2 |
| **Total** | **10** |

The raw directory also preserves supplemental scans, including an Apollo recheck and an earlier AIIMS exam-portal scan. These are not additional primary endpoints in the processed 10-site inventory.

### Processed files

**`data/processed/sites.csv`**

Contains endpoint-level observations, including:

- Scan timestamps
- Endpoint and sector
- Resolved IP addresses
- TLS version support
- Hybrid post-quantum key-exchange detection
- Detection method and notes

**`data/processed/certs.csv`**

Contains certificate-level observations, including:

- Endpoint
- Server deployment and certificate deployment
- Chain position and inferred certificate role
- Public-key type and size
- Signature algorithm
- Subject and issuer
- Validity dates
- Self-issued status

## 6. Reproducing the Processed Inventory

### Step 1: Clone the repository

```powershell
git clone https://github.com/Dinakaran-S/pqc-hospital-mitigation-planning.git
cd pqc-hospital-mitigation-planning
```

### Step 2: Create and activate a virtual environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### Step 3: Install dependencies

```powershell
pip install -r requirements.txt
```

### Step 4: Rebuild the processed CSV files

```powershell
python src/clean_inventory.py
```

This processes the included raw SSLyze JSON files. It does not perform fresh network scans.

### Step 5: Run automated tests

```powershell
python -m pytest -v
```

## 7. Preliminary Observations

The selected 10-endpoint inventory recorded:

- TLS 1.3 support on 9 of 10 endpoints.
- TLS 1.2 support on 9 of 10 endpoints.
- Hybrid PQ key exchange detected on 5 of 10 endpoints.
- TLS 1.0 acceptance on 2 of 10 endpoints.
- TLS 1.1 acceptance on 2 of 10 endpoints.

These are observations from the collected scans, not permanent configuration claims.

## 8. Ethics and Limitations

- Only publicly accessible TLS endpoints were examined.
- No intrusion, exploitation, or access to private systems was performed.
- The sample is small and exploratory, not statistically representative.
- Public-facing endpoints do not represent an organization's entire infrastructure.
- The survey provides no direct evidence about internal hospital systems, electronic health records, PACS, or medical devices.
- Hybrid key-exchange detection does not establish that an entire organization is PQC-ready.
- Certificate signatures and TLS key exchange are separate cryptographic functions.
- Hosting-provider attribution has not been verified; IP or certificate clues alone are insufficient to establish ownership.
- Results describe observations at scan time and may change.

## 9. Planned Work

- Review relevant PQC migration and prioritization literature.
- Build cryptographic exposure and mitigation-action models.
- Add budget and vendor constraints.
- Implement ranking-based baselines.
- Develop the action-aware optimizer.
- Compare mitigation outcomes through experiments and sensitivity analysis.

## 10. Research Scope

This project is an academic research prototype intended to investigate practical post-quantum mitigation planning. It is not a production security scanner or a certification of organizational security.

## ML-KEM Benchmark Documentation

The repository includes a reproducible ML-KEM implementation benchmark using liboqs.

See [ML-KEM Benchmark Methodology](docs/mlkem_benchmark_methodology.md) for the native build configuration, experimental methodology, benchmark results, limitations, and reproduction instructions.
