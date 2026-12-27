# Data Reconciliation: Notes vs CSVs vs Raw Scans

**Checked against:** `data/raw/*.json` (parsed directly), `src/clean_inventory.py`, `data/processed/sites.csv`.

## Decision (author, 2026-12-27): report both AIIMS endpoints

`www.aiims.edu` stays the primary hospital endpoint in `sites.csv`; the exam portal `www.aiimsexams.ac.in` is reported as a supplementary row in `data/processed/sites_supplementary.csv` (`src/supplementary_sites.py`). The "stale" wording below means the Day 2 note and `tls_survey.csv` do not say which scan they describe.

## Verdict

`data/processed/sites.csv`, the README and `notes/inventory_validation.md` agree with the raw scans. `notes/day2_observations.md` and `data/tls_survey.csv` are out of date.

## Why they differ

`clean_inventory.py` maps the second hospital to the scan `20261208_114553Z_aiims_hospital.json` (**www.aiims.edu**). The Day 2 note and `tls_survey.csv` describe an earlier scan, `20261208_105355Z_aiims.json` (**www.aiimsexams.ac.in**, the exam portal). The two scans give different answers:

| Raw scan | TLS 1.0 | TLS 1.1 | TLS 1.2 | TLS 1.3 | Hybrid PQ |
|---|---|---|---|---|---|
| www.aiimsexams.ac.in (earlier, not in inventory) | no | no | yes | yes | none |
| www.aiims.edu (in inventory) | **yes** | **yes** | yes | **no** | none (no TLS 1.3, only secp256r1 offered) |

## Claim by claim

| Claim | Source | Correct? |
|---|---|---|
| TLS 1.3 on 10/10 | Day 2 note | No. 9/10: `www.aiims.edu` does not support TLS 1.3. |
| TLS 1.3 on 9/10 | README, inventory_validation | Yes |
| Only Google accepts TLS 1.0/1.1 | Day 2 note | No. `www.aiims.edu` also accepts both, so 2/10. |
| TLS 1.0/1.1 on 2/10 | README, inventory_validation | Yes |
| TLS 1.2 on 9/10 | README, inventory_validation | Yes (Apollo is the exception; the recheck scan confirms it) |
| Hybrid PQ on 5/10 | all sources | Yes (Cloudflare, Google, HDFC, india.gov.in, MeitY) |
| Apollo is TLS 1.3 only | tls_survey.csv, Day 2, sites.csv | Yes, and `apollo_recheck.json` reproduces it |
| AIIMS entry is `www.aiimsexams.ac.in`, TLS 1.2+1.3 | tls_survey.csv, Day 2 | Describes the earlier scan, not the inventory entry |
| HDFC certificate "not yet extracted" | tls_survey.csv | Stale: `certs.csv` has records for HDFC if the chain was captured; re-check |

## Suggested fixes (not applied, these are the author's notes)

1. Add an erratum to `day2_observations.md` stating the corrected counts (9/10 TLS 1.3, 2/10 legacy TLS) and that its AIIMS column refers to the exam portal.
2. Regenerate or retire `tls_survey.csv`; it is hand-written and no longer matches `sites.csv`.
3. Decide whether the exam portal or the main hospital site is the intended "AIIMS" endpoint. Hospital-sector counts differ between them.
4. The `aiims.edu` result (TLS 1.0 to 1.2 only) is the most unusual in the sample. As with Google, verify with an independent client before citing it.

`tests/test_inventory_consistency.py` now pins the README counts to `sites.csv`.
