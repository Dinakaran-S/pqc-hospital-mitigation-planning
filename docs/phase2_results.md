# Phase 2: stress-testing the central claim (synthetic, conditional)

Reproduce with `python scripts/run_phase2.py` (about a minute). Files:
`results/phase2_*.csv`. Code: `pqcplan/phase2.py`. All parameter ranges below are
our assumptions, deliberately wide, and not elicited. Nothing was tuned after
seeing results.

**Central claim tested:** under stated assumptions, actions beyond migration
reduce modelled exposure only above a certain effectiveness; we map where the
advantage disappears.

**How "the claim holds" is defined (fixed before running).** The optimizer's
menu contains migration, so its exposure can never exceed the best migrate-only
plan's. The lead (best migrate-only minus optimizer, both relative to doing
nothing) is therefore always at least zero, and the question is whether it is
material. We call it material when the lead is at least 0.02, and also report
0.05. The 0.02 is a convention, not a finding.

## 1. Global sensitivity: all inputs varied together

2,000 Latin-hypercube draws over 17 numeric inputs and 2 categorical ones:
effectiveness of compensate and hybridize, costs of compensate, hybridize and
retain, all delays, retention factor, arrival shift, vendor-blocked share, vendor
delay, budget fraction, the in-transit share, signature weight, and four
generator-structure inputs (category mix, lifetime scale, weight spread,
complexity level), plus vendor reading and harvest window. Each draw uses a
new inventory from a sensitivity generator (not the benchmark generator).

| Subset of draws | Draws | Median lead | 10th to 90th percentile | Lead >= 0.02 | Lead >= 0.05 |
|---|---|---|---|---|---|
| All | 2000 | 0.042 | 0.008 to 0.116 | **73%** | **43%** |
| Replication with a different sample | 2000 | 0.043 | 0.008 to 0.118 | 73% | 44% |
| Vendor "blocked" / "delayed" | 1000 each | 0.047 / 0.037 | | 80% / 67% | 47% / 39% |
| Main harvest window / all years | 1000 each | 0.050 / 0.034 | | 81% / 66% | 50% / 37% |
| Compensate and hybridize both <= 0.5x assumed effectiveness | 150 | 0.014 | 0.003 to 0.056 | **38%** | 11% |
| Compensate and hybridize both >= 0.9x assumed effectiveness | 146 | 0.080 | 0.024 to 0.167 | 92% | 65% |

**Reading.** The advantage is usually small and sometimes absent. It is material
in about three draws out of four, and in fewer than two out of five when the two
main non-migration actions work at half the assumed level or less. It declines
gradually; there is **no sharp effectiveness threshold**. Replication shows the
rates are stable to a second sample.

**Which inputs matter** (Spearman correlation with the lead; `phase2_global_importance.csv`):

| Input | Correlation | What the best split says |
|---|---|---|
| In-transit share (scale) | +0.36 | Lead holds in 58% of draws at low shares and 80% at high |
| Compensate effectiveness | +0.36 | 66% of draws hold up to 0.9x assumed, 90% above |
| Retention factor | -0.23 | Weaker retention (factor above 0.5) gives less lead |
| Hybridize effectiveness | +0.21 | |
| Compensate and hybridize cost | -0.20 each | Costlier controls give less lead |
| Harvest window (all years) | -0.15 | |
| Vendor-blocked share | +0.12 | More blocked assets raise the lead (migration is closed to them) |
| Arrival shift, budget, delays, complexity | about 0.1 or less | |
| Lifetime scale, weight spread, category mix, signature weight, vendor delay | under 0.03 | Generator structure matters little |

The in-transit share ties with compensate effectiveness as the strongest input.
It is an assumption copied between the planner and the simulator, so it is as
influential as any single action parameter and just as unmeasured.

## 2. Shared gateways

400 draws over gateway price (10 to 400), gateway effectiveness (0.3 to 1.0),
zone size (4 to 20), budget, blocked share and compensate effectiveness. Claim:
a gateway adds a material lead over the best plan that has the full menu but no
shared actions.

Median lead 0.020. Lead >= 0.02 in 50% of draws, >= 0.05 in 36%, below 0.005
in 43%. Correlation with the lead: gateway price -0.71, gateway effectiveness
+0.52, everything else under 0.13. **A shared gateway is a conditional benefit,
and whether it is worthwhile is decided almost entirely by two numbers we do not
have: its price and its effectiveness.**

## 3. Correlated failure of a shared gateway

10 inventories, zones of 10, 25% budget, gateway only. Each bought gateway
fails with probability q (protection lost, exposure returns to doing nothing).
Two failure models: one event per zone, or each covered asset fails
independently. The mean is the same under both; the tail is not.

| q | Plan | Mean exposure | Worst 5% (CVaR95), one event per zone |
|---|---|---|---|
| 0 | Shared optimum / menu without shared / migrate-only | 0.398 / 0.523 / 0.635 | same |
| 0.25 | Shared optimum, ignoring failure | 0.489 | **0.676** |
| 0.25 | Shared optimum, expecting failure | 0.484 | 0.635 |
| 0.25 | Menu without shared actions | 0.523 | 0.523 |
| 0.5 | Shared optimum, ignoring failure | **0.580** | 0.754 |
| 0.5 | Shared optimum, expecting failure | 0.523 | 0.529 |

**Negative results.** At a 25% chance of failure, the mean lead of the shared
plan over no-shared falls from 0.125 to 0.034, and its worst-5% outcome is
**worse** than not buying a gateway (0.676 against 0.523). At 50% the shared
plan ignoring failure is worse than no gateway even on average. A planner that
expects failure retreats to the no-shared plan. With independent per-asset
failures the tail is much milder (0.556 at q = 0.25), so the **correlation**
is what hurts. The failure probabilities are illustrative, not estimated.

## 4. Where the gain comes from

20 inventories, 25% budget, main configuration. Eight combinations of three
factors (action menu, shared actions, exact solving versus a heuristic); Shapley
values split the total gain from the risk-ranking baseline to the shared exact
optimum.

| Menu | Shared | Exact solver | Mean exposure |
|---|---|---|---|
| migrate only | no | no (rank by risk) | 0.645 |
| migrate only | no | yes | 0.627 |
| migrate only | yes | no (rank, gateway rule) | 0.614 |
| migrate only | yes | yes | 0.401 |
| full | no | no (greedy) | 0.519 |
| full | no | yes | 0.518 |
| full | yes | no (group greedy) | 0.397 |
| full | yes | yes | 0.396 |

Shapley split of the total gain of 0.250: **action menu 0.098, shared actions
0.109, exact solving 0.043.**

**Reading.** The exact solver's share is almost entirely an artifact of one weak
comparison: the author-written "migrate-only plus gateway rule" heuristic
(0.614 against 0.401 exact). Wherever a reasonable heuristic exists, exact
solving adds almost nothing: 0.0007 on the full menu and 0.002 with shared
actions. So the honest statement is that the gain comes from the menu and from
shared actions, and exact solving matters only against a heuristic that ignores
the structure.

## Limits

- Parameter ranges are assumed. A different range would change the rates.
- The 0.02 materiality threshold is a convention.
- The sensitivity generator varies structure but is still synthetic and has no
  real inventory behind it.
- Failure probabilities and the all-or-nothing failure form are illustrative.
- Regenerated older tables are still pending (Phase 4 and 5).
