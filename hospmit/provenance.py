"""Where each model parameter comes from.

status values:
  assumption          chosen by us for sensitivity analysis; not sourced
  derived-from-repo   computed from data in this repository
  source-checked      a source was opened and read on 2026-12-27 (see ref)
  unverified          a source is named but not confirmed; author must verify

Most parameters are assumptions. That is intentional and stated: no source
verified in this work gives per-asset hospital migration costs, delays or
data lifetimes.
"""

from collections import namedtuple

Param = namedtuple("Param", "name value status ref note")

PARAMETERS = [
    Param("scenario arrival years (8, 15, 25)", "8/15/25 yr", "assumption", "",
          "Consistency check only: central-v1 implies P(CRQC within 10 yr) = 0.25, inside "
          "the 2019 range (12%-27%) and the 2024 range (19%-34%) but BELOW the 2025 range "
          "(28%-49%). The set gri2025-v1 (0.38/0.27/0.35) is calibrated to the 2025 range."),
    Param("scenario probabilities (0.25/0.5/0.25)", "", "assumption", "", ""),
    Param("Quantum Threat Timeline 2019: P(10 years)", "12% to 27%", "source-checked",
          "Mosca & Piani, Quantum Threat Timeline Report (Global Risk Institute, 2019 "
          "edition, 22 experts), Table 1 and appendix",
          "Computed from Table 1 with the report's own pessimistic and optimistic "
          "assignments. 15 years: 26.5% to 51.5%; 20 years: 52% to 79%."),
    Param("Quantum Threat Timeline 2024: P(10 years)", "19% to 34%", "unverified",
          "Reported by Baradziej, Frontiers in Quantum Science and Technology 2026 "
          "(frqst.2026.1918786)",
          "Secondary source; the 2024 report itself was not read here."),
    Param("Quantum Threat Timeline 2025: P(10 years)", "28% to 49%", "unverified",
          "Reported by Baradziej 2026 and Shaw arXiv:2610.09029 (which also quotes 51%-70% "
          "within 15 years)", "Secondary sources; the 2025 report itself was not read here."),
    Param("NIST IR 8547 transition dates", "deprecate after 2030, disallow after 2035",
          "source-checked", "NIST IR 8547, Transition to Post-Quantum Cryptography "
          "Standards (approved 2026-10-21 per NIST page)",
          "Policy deadlines for quantum-vulnerable public-key algorithms; for high-value "
          "assets the page cites earlier OMB M-26-15 dates (kex 2030-12-31, signatures "
          "2031-12-31). Reference only: not used in scoring."),
    Param("Europol prioritisation idea (quantum risk x migration time)", "",
          "source-checked", "Europol QSFF, 'Towards coordinated quantum security in the "
          "financial sector' (2026), which refers to a separate paper 'Prioritising "
          "Post-Quantum Cryptography Migration Activities in Financial Services' "
          "(Europol, FS-ISAC, QRWG-CFDIR)",
          "Only the two-criteria idea was read. The 5-level ordinal scale and the use of "
          "complexity as migration time in `europol_style` are our assumptions."),
    Param("HIPAA documentation retention", "6 years", "source-checked",
          "45 CFR 164.316(b)(2)(i), via law.cornell.edu",
          "Applies to security-rule documentation, NOT to medical records; medical-record "
          "retention is set by other (state/national) law and is not sourced here. "
          "Reference only: not used in scoring."),
    Param("CycloneDX CBOM structure", "type cryptographic-asset, cryptoProperties.assetType",
          "source-checked", "cyclonedx.org use-case pages; examples validated against the "
          "official bom-1.6 JSON schema from the CycloneDX specification repository",
          "The hcbom: property prefix is ours and unregistered."),
    Param("ML-KEM compute per handshake", "see docs/parameters.md (generated)",
          "derived-from-repo", "data/processed/mlkem_benchmark_release.csv",
          "Desktop CPU, liboqs 0.16.0 Release. Not representative of medical devices."),
    Param("ML-KEM key/ciphertext sizes", "512: 800/768, 768: 1184/1088, 1024: 1568/1568 B",
          "derived-from-repo", "same CSV", "Hybrid X25519MLKEM768 adds a 32-byte X25519 share each way."),
    Param("action costs (compensate .15, retain .10, retain_purge .25, hybridize .40, "
          "migrate 1.0 of full migration)", "", "assumption", "",
          "Labour/integration/testing; benchmark shows compute is negligible, so these "
          "are NOT derived from CPU time."),
    Param("action effectiveness (compensate .5, hybridize .9, migrate 1.0, sig comp. .3)",
          "", "assumption", "", ""),
    Param("action delays (1, 2, 4, 5 yr)", "", "assumption", "", ""),
    Param("retention lifetime factor (0.5) and retention floors", "", "assumption", "",
          "Floors are not legal values."),
    Param("data lifetimes, harm weights, complexity, vendor propensity per category",
          "", "assumption", "", "Synthetic inventory v1.0."),
    Param("vendor 'delayed' extra years (4)", "", "assumption", "",
          "Swept 0 to 8 in experiments."),
    Param("SIG_EQUIVALENT_YEARS (5)", "", "assumption", "", ""),
    Param("PQC Planner (name given by coordinator)", "", "unverified", "",
          "A web search found no paper or tool by this name. Not implemented; it cannot "
          "be reproduced from an abstract. If you have a citation, add it and compare."),
]
