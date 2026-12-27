# Europol scoring notes (baseline `europol_scored`)

Source: Europol / Quantum Safe Financial Forum, *Prioritising post-quantum cryptography migration activities in financial services* (Publications Office of the EU, 2026, DOI 10.2813/9782176, CC BY 4.0). The PDF was supplied by the project author and read when `europol_scored` was written. See `docs/baselines.md` and the docstring of `europol_scored` in `pqcplan/planners.py`.

## Scores as implemented

* **Quantum Risk Score** = round(mean(shelf life, exposure, severity)); each factor 1 to 3.
* **Migration Time Score** = round(mean(solution availability, execution cost and time, external dependencies)); each factor 1 to 3.
* Shelf-life bands from the paper: under 2 years, 2 to 5 years, over 5 years.
* Ordering used here: risk high first, then migration time low first.

## What is NOT reproduced

* The paper's High/Medium/Low priority matrix is a figure; it was not extracted. The ordering above is our reading of it.
* The mapping from our synthetic asset fields to the 1 to 3 factors is our assumption (see the docstring).
* Not yet done: the paper's own worked example as a unit-test fixture (task W1-14 in the master record). To do it, open the PDF, copy the example inputs and outputs here exactly, then add a test.
