# Expert questionnaire: post-quantum mitigation of hospital cryptography

**Purpose.** A research project plans which post-quantum protection steps a hospital should take first. Its model needs realistic effort, delay and effectiveness numbers, and we have none from practice. Your estimates replace assumptions.

**What we ask.** About 20 minutes. Answer only what you can judge; leave other rows blank. Give three numbers per row: a low, a most likely and a high estimate. A rough guess with a wide range is more useful than a precise-looking one.

**Privacy.** Do not tell us about any real system, vendor product, patient or incident. Answer for a "typical" system of the kind described. Responses are recorded under a code (R1, R2, ...) with your general role only. Participation is voluntary and you may stop at any time. Aggregated medians will be published; individual rows will not.

**Background (optional).** Your role (for example IT security, clinical informatics, biomedical engineering, researcher) and years of experience.

## The actions

*Fully migrating a typical system* means replacing its quantum-vulnerable cryptography with post-quantum cryptography. All effort and cost answers are relative to that: 1.0 means as costly as full migration.

| Action | What it means |
|---|---|
| compensate | Protect the system without changing its cryptography, for example by isolating it, tunnelling its traffic through a protected gateway, or restricting who can record its traffic. |
| retain | Shorten how long the sensitive data is kept online or in recorded form, where legal, clinical and research duties allow. |
| hybridize | Add a post-quantum key exchange next to the existing one (for example in TLS or a VPN) without removing the old one. |
| migrate | Full replacement with post-quantum cryptography. |
| compensate_sig / migrate_sig | The same for digital signatures and certificates. |

## Questions (fill `response_template.csv`, one row per question)

**A. Cost, relative to full migration of one typical system (`cost_factor`).** If full migration = 1.0, what is the effort and cost of: compensate? retain? hybridize? migrate (use 1.0 unless you disagree)? compensate_sig? migrate_sig?

**B. Time to take effect (`delay_years`).** After funding is approved, how many years until the action is working, including testing, change windows and approvals?

**C. Effectiveness (`effectiveness`).** Of the exposure that full migration would remove, what share (0 to 1) does the action remove? Apply to compensate, hybridize and compensate_sig.

**D. Retention (`lifetime_factor`).** By what factor could the retained sensitive data shrink (1.0 = no change, 0.5 = half as long)?

**E. Vendor delay (action `vendor`, `delay_years`).** For systems whose cryptography only the vendor can change, how many extra years beyond your own change time would vendor support typically take?

## After the responses arrive

```
python -m pqcplan.elicit elicitation/responses.csv elicitation/out
python -m pqcplan.params elicitation/out/overrides_likely.json
```
Run all three of `overrides_low.json`, `overrides_likely.json` and `overrides_high.json`. Report the three results together. For effectiveness, "low" means less effective, so low and high runs are not worst and best case for every parameter.
