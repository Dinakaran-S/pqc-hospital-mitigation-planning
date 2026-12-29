# Review of third-party PQC repositories (2026-12-27)

Twelve repositories supplied by the author were opened and their READMEs and key files read. Nothing from them was run, and no code or text was copied into this project. Links inside them were **not** all checked; anything marked "lead" is unverified.

## Relevant to this project

| Repository | What it is | Use for us |
|---|---|---|
| **PQCTools** (CADI index) | Index of cryptographic asset discovery tools, sourced from NIST SP 1800-38B and vendor pages: IBM CBOMkit and Sonar plugin, OmniTrust CBOM Lens and CBOM Repository, Santander CryptoMon and CryptoBOM-Forge, pqc-monitor, qrp-mcp, and commercial scanners. Many export CycloneDX 1.6 CBOM. Also a PQC implementation tools index. Vendor-supplied data; maintainers do not verify it. | **Where our CBOM input comes from.** A real hospital inventory would be produced by such a scanner, then enriched with the healthcare properties. `python -m hospmit.cbom --enrich` does that enrichment. Cite NIST SP 1800-38B as the source of the discovery process. |
| **pqc-migration-skill** (agent skill, MIT) | Scanner and TLS probe that sorts findings into Do now, Plan, Stay agile and Ignore. Its core rule: key exchange confidentiality (harvest-now-decrypt-later) is urgent, authentication is less urgent, symmetric crypto is not flagged, and exposure (internet vs private network) changes urgency. It exports CycloneDX 1.6 CBOM. | Supports our split into key-exchange and signature assets, and the idea that exposure matters. A practitioner rule set, not an optimisation method. Its triage buckets could become a further baseline (`triage_buckets`) if the author wants it. |
| **awesome-pqc** and **Awesome-PQC-Resources** | Curated link lists: standards, roadmaps, handbooks, discovery and inventory tools, research. Healthcare coverage: none found. | Source of leads (below). Link lists are not evidence. |
| **pqccm** (PKI Consortium PQC Capabilities Matrix, archived) | Matrix of products with PQC support; now archived in favour of the PQC Maturity Model. | Possible evidence for vendor PQC support when setting the vendor-blocked share for real products. Only the index page and an archive page are in this zip, so there is no product data here. |

## Not relevant

| Repository | What it is | Why not |
|---|---|---|
| **pqc** (OpenSSL examples) | Korean textbook C examples converted to ML-KEM, ML-DSA and hybrid TLS with OpenSSL 3.5. | Teaching code. Possibly useful later for a lab setup. |
| **pqcrypto** (Python, backbone-hq) and **pqcrypto** (Rust) | Python bindings over Rust implementations; the Rust crates are marked **unmaintained** by their own README. | Not needed. Our benchmark uses liboqs. If the author wants a Python library for a future experiment, avoid the unmaintained Rust crates. |
| **PQCrypto-LWEKE** (FrodoKEM) | C reference library for FrodoKEM, with Python reference code (about 150 MB unpacked). | Algorithm library. FrodoKEM is not among our actions. |
| **PQCrypto-SIDH** | Isogeny-based SIKE library. Its README warns SIDH and SIKE were broken and **must not be used** in production. | Historical only. A reminder that unbroken status is not permanent, which supports crypto-agility as a cost. |
| **PQCrypto-VPN** | Microsoft Research OpenVPN fork; README says the project is no longer active. | Not relevant. |
| **pqc-certificates** | IETF Hackathon X.509 PQC and composite certificate interop artifacts and result matrices (about 443 MB). Opened later; no inventory or planning content. | Not relevant. |

## New leads for the literature review (unverified; found only as links or titles)

- Europol, *Prioritising post-quantum cryptography migration activities in financial services* (2026). **Now read** (PDF supplied by the author); see `docs/literature.md` and the `europol_scored` baseline.
- AIVD, CWI, TNO, *The PQC Migration Handbook* (2nd ed., 117 pages). **Partly read** (sections 2.4, 3.1, 3.3); see `docs/literature.md`.
- NIST SP 1800-38A, B and C (NCCoE preliminary drafts, 2023), on migration preparation, cryptographic discovery and testing.
- CISA, *Strategy for Migrating to Automated Post-Quantum Cryptography Discovery and Inventory Tools* (Sep 2024).
- PQC Coalition migration roadmap (May 2025); European Commission coordinated implementation roadmap (June 2025).
- Possible related tools named in awesome-pqc: `QryptPath` (assesses a supplied inventory, models migration dependencies and confidentiality deadlines), `anshug/pqc-migration-kit` (templates including a CBOM workbook), `prateek121/enterprise-pqc-migration` (checks a migration inventory). Check them before claiming any gap.

## What we changed because of this review

- Added `enrich_cbom` and `python -m hospmit.cbom --enrich SCANNER_CBOM.json TABLE.csv OUT.json`, so a CBOM from any scanner can receive the healthcare properties from a table that hospital staff fill in. Tested.

`pqc-certificates` (IETF Hackathon X.509 PQC interoperability artifacts, about 443 MB): opened and found not relevant to planning. It could be cited as evidence of which libraries handle PQC certificates; do not vendor it.
