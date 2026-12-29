# Collecting real parameter values

The model's costs, effects, delays and lifetimes are assumptions. To replace them, ask hospital IT, security and clinical-informatics staff the questions below, record answers per action or system category, and put them in a JSON file for `python -m hospmit.params FILE` (see `examples/parameter_overrides.json`). Keep who answered, when, and how many people, in each `provenance` string. These questions are a starting point and were not piloted.

**Per action** (compensate, retain, hybridize, migrate, signature variants)
1. Relative to fully migrating one typical system of this category, what share of the effort and cost does the action need? (`cost_factor`)
2. After funding is approved, how many years until the action is in effect, including testing and change windows? (`delay_years`)
3. Of the exposure that migration would remove, what share does this action remove? Give a low, likely and high value. (`effectiveness`)
4. For retention: by what factor could data retention shrink without breaking legal, clinical or research duties? (`lifetime_factor`), and what is the legal minimum? (`retention_floor_years`, set per system in the inventory or CBOM)

**Per system category**
5. How many years does the data stay sensitive (clinical, genomic, paediatric, imaging)? (`hcbom:data-lifetime-years`)
6. Can your organisation change the cryptography, or does the vendor control it? If vendor-controlled, is there a roadmap date? (`hcbom:vendor-control`, `hcbom:vendor-delay-years`)
7. Relative harm if this data were exposed, on a 1 to 10 scale agreed in advance. (`hcbom:harm-weight`)
8. Relative effort to change this system, 1 to 10. (`hcbom:migration-complexity`)

**Scenarios.** Do not ask staff for arrival dates. Use published expert surveys (see `docs/literature.md`) and sweep the dates.

Use the low, likely and high answers as three runs, not as one average.

A ready-to-use kit is in `elicitation/` (questionnaire, response template, invitation email draft). `python -m hospmit.elicit` converts responses into override files.
