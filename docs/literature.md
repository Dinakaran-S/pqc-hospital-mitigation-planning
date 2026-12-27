# Literature and source notes

**Verification status.** "Read" means the page or abstract was opened on 2026-12-27 and the details below come from it. "Listed only" means it appeared in search results and the details have not been checked. Nothing here is a systematic review; the search was a handful of web queries. **No claim of novelty is made.** The closest items found are below; none was found that selects among several mitigation actions under a budget with vendor constraints, but a limited search cannot show that none exists.

## Read

| Ref | Details | Relevance |
|---|---|---|
| Mosca, *Cybersecurity in an era with quantum computers: will we be ready?*, IACR ePrint 2015/1075 | Single author; says systems needing long-term confidentiality must migrate sooner. The abstract page shows no inequality. | Origin cited for the data-lifetime plus migration-time versus arrival-time argument. The exact "x + y > z" form is **not confirmed from this page**; check the paper's body before attributing it. |
| Loebenberger, Gazdag, Herzinger, Hirsch, Näther, Steghöfer, *On the Formalization of Cryptographic Migration*, arXiv:2408.05997 (2024, v4 2025) | Formal model of dependencies in migration projects; expected complexity; GitLab CI/CD and power-grid cases. | Models migration effort and dependencies; we model per-asset actions without dependencies. A dependency extension should build on it. |
| Näther, Herzinger, Gazdag, Steghöfer, Daum, Loebenberger, *Migrating Software Systems towards Post-Quantum-Cryptography: A Systematic Literature Review*, arXiv:2404.12854 (2024) | Finds inconsistent terminology; four migration phases; high effort and complexity. | Background and terminology. |
| Zelenovic, Taghizadeh, Pena-Gonzalez, Gomez Garcia, Preneel, *Post-Quantum Discovery as a Governance Capability*, arXiv:2605.16549 (May 2026) | Case study of a European service provider; exposure register prioritising by criticality, confidentiality longevity and migration feasibility. | Closest to our ranking baselines; prioritisation, not optimisation (the page does not use that word). |
| Europol, Quantum Safe Financial Forum, *Towards coordinated quantum security in the financial sector* (2026) | Prioritises by quantum risk and migration time; refers to a separate Europol / FS-ISAC / QRWG-CFDIR paper on prioritisation. | Basis for the `europol_style` baseline idea. Its scales were not read. |
| NIST IR 8547, *Transition to Post-Quantum Cryptography Standards* (approved 2026-10-21 per NIST page) | Quantum-vulnerable public-key algorithms deprecated after 2030, disallowed after 2035; earlier OMB M-26-15 dates for high-value systems. | Policy context for migration deadlines. Not used in scoring. |
| Mosca and Piani, *Quantum Threat Timeline Report 2024*, Global Risk Institute (executive summary, Dec 2024) | 32 experts; about 19% to 34% for a quantum threat within 10 years. | Our central scenario set (25% within 10 years) is checked against this range. |
| Forescout Vedere Labs, *PQC in Healthcare: From Data Risk to Migration Readiness* (2026, vendor report) | 2.5M devices in 50+ healthcare networks; IoMT about 5% of devices; PQC on TLS 5.6% (IoT and IoMT) vs 8% (IT); TLS 1.3 on 31% of exposed healthcare systems. | Evidence that medical devices lag, supporting a vendor-blocked share. Vendor grey literature, not peer reviewed. |
| CycloneDX CBOM (spec 1.6+; also standardised as ECMA-424) | `cryptographic-asset` components with `cryptoProperties`. | Base for the `hcbom:` property set. The ECMA-424 detail was seen in search results only. |
| 45 CFR 164.316(b)(2)(i) | Security-rule documentation kept 6 years. | Reference only; it does not set medical-record retention. |

## Listed only (verify before citing)

- Joseph et al., *Transitioning organizations to post-quantum cryptography*, Nature 605 (2022), DOI 10.1038/s41586-022-04623-2 (volume, year and DOI from a search listing; author list not read).
- A TU Dresden publication on quantum cryptography and data protection for medical devices "before and after Q-Day" (title seen in a search listing; authors and year unknown).
- NIST FIPS 203 (ML-KEM): standard, but not opened here. The key and ciphertext sizes we use come from this repository's own benchmark output.
- The IETF hybrid key-exchange draft for X25519MLKEM768: not opened.
- Smith's rule (weighted shortest processing time, W. E. Smith 1956): not opened; cite from the original or a scheduling textbook.
- "PQC Planner": no paper or tool found by this name. Add the citation if you have one.

## Gap statement the author may want to test

Prioritisation work found ranks assets by risk-like criteria (Europol material, the governance case study). Our contribution is framed as comparing such rankings against an action-selection plan under budget and vendor constraints in a transparent, reusable benchmark. Whether that is new needs a proper literature search.
