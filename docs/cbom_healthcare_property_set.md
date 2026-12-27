# Healthcare property set (`hcbom:`) for CycloneDX CBOM

CycloneDX 1.6 added the Cryptographic Bill of Materials: components of type `cryptographic-asset` with `cryptoProperties` (algorithm, certificate, key, protocol). A CBOM says what cryptography is used. It does not say how long the protected data stays sensitive, how bad exposure would be, or whether a vendor controls the cryptography. This property set adds those facts as ordinary CycloneDX `properties` (string name/value pairs).

The `hcbom:` prefix is ours and **not registered** with CycloneDX's property taxonomy. Register or rename it before relying on it in published work.

| Property | Required | Values |
|---|---|---|
| `hcbom:system-category` | yes | free text, e.g. `ehr_core`, `pacs_archive`, `imaging_modality` |
| `hcbom:data-lifetime-years` | yes | number >= 0 |
| `hcbom:harm-weight` | yes | number, relative harm if exposed |
| `hcbom:migration-complexity` | yes | integer 1-10 |
| `hcbom:vendor-control` | yes | `operator` or `vendor-blocked` |
| `hcbom:crypto-role` | no | `kex` or `sig`; derived from `cryptoProperties` when absent (algorithm primitive key-agree/kem/pke -> kex, signature -> sig, certificate -> sig, protocol -> kex) |
| `hcbom:vendor-delay-years` | no | number |
| `hcbom:retention-floor-years` | no | number |
| `hcbom:contains-phi` | no | `true`/`false` |
| `hcbom:regulatory-regime` | no | free text |

Files: `schemas/hcbom-properties.schema.json` (JSON Schema for the name-to-value mapping, generated from `pqcplan/cbom.py` and tested to match), `examples/cbom_hospital_minimal.json` (a TLS protocol asset and a signature asset), `examples/cbom_hospital_synthetic.json` (12 synthetic assets). Both examples validate against the official CycloneDX bom-1.6 JSON schema (checked 2026-12-27 against the schema in the CycloneDX specification repository).

Adapter: `pqcplan.cbom.inventory_from_cbom(doc)` returns assets for the planner; `inventory_to_cbom(assets)` exports. `python -m pqcplan.cbom FILE.json` validates a file. One component is one "crypto usage point" that can be mitigated as a unit; the survey's per-endpoint TLS data could be mapped the same way (not done).

Enrichment: scanners such as those listed in `docs/resources.md` produce CBOMs without these properties. `python -m pqcplan.cbom --enrich SCANNER_CBOM.json TABLE.csv OUT.json` adds them from a CSV with a `bom-ref` column plus the short property names above, and prints the rows and components that did not match.
