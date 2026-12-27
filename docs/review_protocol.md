# Scoping review protocol (draft v0.1)

Status: **draft for discussion with the supervisor, not yet registered.** Adapted from section 7.3 of the project master record. Nothing has been searched yet; counts below are the record's planning estimates.

## Title

Interim and compensating controls for non-migratable quantum-vulnerable assets in healthcare and related OT and IoMT: a scoping review.

## Why a scoping review and why this scope

Generic reviews of PQC migration and Mosca-type prioritization already exist, so a generic review would overlap. The narrower question below is the one the empirical paper needs answered, and its evidence table becomes the parameter ledger for that paper. Evidence is expected to be mostly guidance and vendor material, so grading evidence is itself a finding. "Not found" would mean not found by this search, not proven absent.

## Review questions

1. What interim and compensating controls are proposed for quantum-vulnerable assets that cannot be migrated?
2. What evidence supports their effectiveness and cost (measured, modelled, guidance, vendor claim)?
3. Which harvest channels does each control address?
4. How do published prioritization and planning models represent these controls and vendor-blocked assets?

## Draft search string (adapt syntax per database)

```
("post-quantum" OR "quantum-safe" OR "quantum-resistant" OR PQC)
AND (legacy OR "non-upgradable" OR "cannot be upgraded" OR constrained
     OR "end-of-life" OR "vendor-locked" OR IoMT OR "medical device" OR OT OR ICS)
AND (proxy OR gateway OR segmentation OR microsegmentation OR isolation
     OR "compensating control" OR "interim" OR tunnel OR hybrid OR "crypto-agility")
```

Terminology to cover in synonyms: post-quantum, quantum-safe, quantum-resistant; legacy, non-upgradable, constrained, vendor-locked, end-of-life; proxy, gateway, VPN wrapper, TLS terminator, tunnel, hybrid, segmentation, isolation, air gap, compensating control, crypto-agility, retention reduction; medical device, IoMT, OT, ICS, SCADA, PACS, DICOM, HL7, FHIR.

## Sources

| Type | Where | Note |
|---|---|---|
| Databases | IEEE Xplore, ACM Digital Library, Scopus or Web of Science, arXiv, PubMed, Google Scholar | record date, exact string and hit count for each; export to Zotero |
| Standards and regulators | NIST, CISA, NSA, ENISA, ETSI, UK NCSC, Europol, Indian government sources | grey literature, graded C |
| Industry | healthcare security vendors | labelled vendor material, graded D unless data are shown |
| Snowballing | references and citing papers of included studies | forward citation through Scholar |

## Eligibility

Include: published 2016 to 2026, English; addresses interim or compensating controls for quantum-vulnerable cryptography in systems that cannot be migrated immediately; healthcare, medical IoT, OT or comparable constrained systems, or planning models that represent such controls; peer-reviewed or recognised grey literature (labelled).

Exclude: pure algorithm design or cryptanalysis with no deployment angle; QKD-only or QRNG-only studies; marketing pages with no technical detail; duplicates and earlier versions.

## Screening, extraction, grading

* Planned funnel (estimate): about 600 to 1,000 records, about 150 to 200 full-text checks, 60 to 100 included, 20 to 30 read deeply.
* Tools: Zotero for references; Rayyan or a spreadsheet for screening. Pilot-screen the first 50 records to refine criteria.
* Second reviewer screens 10 to 20 percent independently; report Cohen's kappa.
* Extraction fields: citation, year, venue, source type, system or sector, asset type, control or action, harvest channel addressed, claimed effect, cost reported, evidence type, evidence grade, limitations, a "verified by me" flag. `docs/prior_art.csv` is the starting skeleton.
* Evidence grades: A measured on a real or prototype system; B modelled or simulated; C official guidance; D vendor claim or opinion.
* Synthesis: taxonomy of controls; action by channel by evidence matrix; gap list; research agenda; PRISMA-ScR flow diagram and checklist (Tricco et al., 2018 [verify citation]).
* Register the protocol on OSF before searching so it is timestamped; re-run the searches shortly before submission.

## Timeline (from the record; exams begin 24 Jan 2027)

| Dates | Phase |
|---|---|
| 28 Dec to 10 Jan | protocol, pilot search, tool setup |
| 11 to 23 Jan | full searches, title and abstract screening |
| 24 Jan to 7 Feb | mid-semester exams, light reading only |
| 8 Feb to 7 Mar | full-text screening, extraction, grading |
| 8 Mar to 4 Apr | synthesis |
| 5 Apr to 2 May | writing, supervisor feedback, preprint |

## Questions for the supervisor

See section 7.8 of the master record: acceptability of review-then-empirical plan and co-authorship; whether the elicitation needs ethics approval and who can be introduced; venue preferences and open-access funding; data and code sharing expectations; a second screener; policy on disclosing AI assistance.
