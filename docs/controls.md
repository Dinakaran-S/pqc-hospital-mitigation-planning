# The controls, as concrete things

Every number is an assumption (see `results/parameters.md`). This page says what
each action physically is, which data it can protect, and how it fails. The
code enforces the "can protect" column: `tests/test_controls.py` checks that the
simulator gives zero effect outside an action's scope and that the planning
model agrees with it.

Data is split into **in transit** (WAN and LAN traffic) and **at rest** (stored
data and backups). The split by asset category is `TRANSIT_SHARE` in
`hospmit/model.py` (the same numbers as the WAN+LAN shares in
`hospmit/harm_sim.py`, so planner and simulator share this assumption).

| Action | What it is | Protects | Cannot protect | Failure modes (not yet modelled unless stated) |
|---|---|---|---|---|
| compensate | Hardening of the asset's network path: restricted access, monitoring, an encrypted tunnel with a post-quantum-safe layer where one exists. | In transit, at 50% | Stored data. | Bypass paths; misconfiguration; a tunnel endpoint that is itself quantum-vulnerable. Effectiveness is the main uncertainty (see `docs/effectiveness_priors.md`). |
| hybridize | Run a classical and a post-quantum key exchange together for the asset's sessions. Needs the vendor. | In transit, at 90% | Stored data, and sessions with peers that do not support it. | Downgrade to classical by an attacker or an old peer; vendor delay (modelled as blocked or delayed). |
| migrate | Replace public-key mechanisms, including key wrapping, and re-encrypt or re-wrap stored data. Needs the vendor. | Everything (100% in the model; 90% in the simulator for stored data). | Nothing assumed. | Incomplete re-wrapping of old stored data; vendor delay. |
| retain / retain_purge | Keep data for a shorter time. Purge also deletes past data. | Stored data only: shortens its sensitive life. | Traffic already recorded in transit; it cannot be un-captured. | A floor on how short retention can legally or clinically be (retention floor); backups that outlive the purge. |
| gateway | A shared device in front of a zone that wraps in-zone traffic in a post-quantum-safe tunnel. Fixed price per zone. | In transit, at 90%, for every covered asset. | Stored data. | **Correlated failure**: one outage or misconfiguration removes protection for the whole zone at once, and the zone's assets may route around it. Planned for Phase 2. |
| segment | Network segmentation that limits how far an attacker can reach inside a zone. | LAN traffic at 70% and stored data reachable from the zone at 30% (simulator values; the model uses 40% for both). | WAN traffic that leaves the zone. | Flat networks inside a segment; exceptions added over time; correlated failure as for a gateway. |
| compensate_sig / migrate_sig | Signature assets: a compensating check, or a replacement signature scheme. | Authenticity. | n/a (no data channel). | Same vendor delay as migration. |

Two changes follow from writing this down, both reported in
`docs/phase1_results.md`: the simulator no longer credits `compensate` (10%) or
`hybridize` (20%) with protecting stored data, and `segment` no longer protects
WAN traffic (it was 30%).

What is not claimed: that any effectiveness value is measured. They are
assumptions until expert elicitation or vendor data replaces them.
