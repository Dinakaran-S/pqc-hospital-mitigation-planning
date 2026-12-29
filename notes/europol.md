# Europol scoring notes (baseline `europol_scored`)

Source: Europol / Quantum Safe Financial Forum, *Prioritising post-quantum cryptography migration activities in financial services* (Publications Office of the EU, 2026, ISBN 978-92-9414-091-3, DOI 10.2813/9782176, CC BY 4.0). PDF supplied by the project author; checked again on 27 Dec 2026 when the worked examples were added.

## Scores (as written in the paper)

**Quantum Risk Score = round(sum of three factors / 3)**, each factor 1 to 3, higher is worse:

| Factor | 1 | 2 | 3 |
|---|---|---|---|
| Shelf life of protected data (Mosca's X) | under 2 years | 2 to 5 years | over 5 years |
| Exposure | data accessed over owned infrastructure only | access limited to specific third parties | publicly accessible or easily leaked |
| Severity | minimal impact (reputational at most) | relevant business impact | severe disruption |

**Migration Time Score (Mosca's Y) = round(sum of three factors / 3)**, each 1 to 3, higher means more complex:

| Factor | 1 | 2 | 3 |
|---|---|---|---|
| Solution availability | available now or under 1 year | expected in 1 to 3 years | uncertain or over 3 years |
| Execution cost and time | minor reconfiguration as business as usual | moderate architectural change | major, uncertain or costly upgrade |
| External dependencies | minimal or already widely adopted | third parties with known 1 to 3 year roadmaps | third parties with uncertain or over 3 year roadmaps |

**Priority** comes from a risk-by-time matrix (a figure). The text lists six classes: (1) high-risk with readily available solutions, "low-hanging fruit"; (2) high-risk requiring preparation; (3) high and medium risk with long dependencies; (4) medium risk with short migration paths, fold into business-as-usual upgrades; (5) medium risk requiring planning; (6) low risk, handled opportunistically. High priority = classes 1 to 3, medium = 4 and 5, low = 6.

## Worked examples (reproduced in `tests/test_planners.py`)

| Use case | Risk factors (shelf, exposure, severity) | Risk score | Migration factors (availability, cost and time, dependencies) | Migration score | Paper's priority |
|---|---|---|---|---|---|
| Points of Sale (offline card authentication) | 3, 3, 1 | 2 Medium | 3, 3, 3 | 3 High | High (medium risk with long dependencies) |
| Public websites (TLS confidentiality) | 3, 2, 2 | 2 Medium | 1, 1, 1 | 1 Low | (no separate class stated in the extracted text) |

The paper itself says the most valuable outcome is the insight gained from the process, not the scores, and encourages adapting the framework.

## What the repository does

`europol_scored` (in `hospmit/planners.py`) uses `europol_score` for both scores, orders assets by risk (high first) then migration time (low first), then complexity, and migrates in that order. Not reproduced: the matrix figure's exact cell colours.

**Mapping caveat:** the paper's *exposure* factor is about who can reach the data (owned infrastructure, third parties, public). Our synthetic assets have no such field, so `europol_scored` uses 3 for key-exchange assets and 2 for signature assets. That is our assumption and probably the weakest part of this baseline; real inventories should rate exposure by network position.
