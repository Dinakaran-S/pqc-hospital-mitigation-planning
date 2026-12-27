# QARS notes (baseline `qars`)

Checked against the papers on 27 Dec 2026 (PDFs supplied by the project author).

## QARS 2025: formulas as written

Grigaliunas and Bruzgiene, "Towards a Unified Quantum Risk Assessment", *Electronics* 2025, 14, 3338, https://doi.org/10.3390/electronics14173338 (CC BY 4.0).

* Mosca (Eq. 1): X + Y > Z. X = years the data must stay confidential, Y = years to migrate, Z = years until a cryptographically relevant quantum computer (CRQC).
* **QARS(a) = wT T(a) + wS S(a) + wE E(a)** (Eq. 2), weights non-negative and summing to 1.
* Timeline: r(a) = (X + Y) / Z (Eq. 3); T = 1 / (1 + exp(-alpha (r - 1))) (Eq. 4, logistic, alpha > 0); a linear surrogate T = min(1, r) "may be used in low-uncertainty settings". The paper's Table 2 numbers follow the linear surrogate.
* Sensitivity: S = f_sens(g(D)), D in {Low, Moderate, High, Critical}, e.g. g(Low) = 0.25, g(Critical) = 1 (Eq. 5). Only the end points are given.
* Exposure: v = 1 if RSA/ECC/DH is in use, 0 if PQC or non-public-key (Eq. 6); q in [0, 1] network/cloud/supply-chain harvestability (Eq. 7); **E = v q** (Eq. 8). The paper gives no values for q.
* Baseline calibration: equal weights 1/3. Example sector profiles: finance (0.4, 0.4, 0.2), IoT/embedded (0.5, 0.2, 0.3), cloud-native (0.3, 0.2, 0.5). Policy-alignment example: X > 10 and Z = 8 should give QARS > 0.70.
* Bands: low < 0.30, medium 0.30 to 0.60, high > 0.60, critical > 0.85.

## Worked example (Table 2), equal weights, linear T

| Asset | X | Y | Z | T | S | E | QARS |
|---|---:|---:|---:|---:|---:|---:|---:|
| A: confidential archive | 15 | 5 | 12 | 1.00 | 0.90 | 0.30 | 0.733 |
| B: public web service | 1 | 2 | 12 | 0.25 | 0.10 | 0.80 | 0.383 |

With Z = 8 the paper gives T_B = 0.37 (3/8). A finance profile would move asset A to about 0.82. `tests/test_planners.py::test_qars_matches_paper_table2_formula` reproduces these numbers.

**Inconsistency in the paper:** the text of Table 2 gives 0.73 and 0.38, but the prototype screenshots (Fig. 2) show 0.692 and 0.617 for the same two assets. Treat Table 2 and the equations as authoritative and mention the discrepancy if you compare against the tool.

**Not modelled by QARS 2025 (its own statement):** integrity risks such as software signing; the paper lists them as future work. It reports a pilot at a financial institution and an illustrative Streamlit tool; no statistical validation.

## QARS 2026 (layer-specific)

Krusniauskas, Grigaliunas, Bruzgiene and Cayir, "A Quantum-Adjusted Risk Model for Enterprise Infrastructure Across Data In Transit, In Use, and At Rest", *Electronics* 2026, 15, 2546, https://doi.org/10.3390/electronics15122546.

* Layer score: Q_l = clip[0,1](w1 r1 + w2 r2 + w3 S + w4 E + w5 C), r1 = min(T_conf / T_Q, 2), r2 = min(T_mig / T_B, 2). Profile weights (0.25, 0.20, 0.20, 0.20, 0.15); T_Q = 12 years, T_B = 3 years, compliance penalty C = 0.20.
* Attenuation: when the dominant protection is symmetric (not Shor-vulnerable), time factors are multiplied by alpha = 0.15 and sensitivity and exposure by beta = 0.30; otherwise (1, 1). The paper says the values come from the Shor versus Grover ordering, not from experiment.
* A proxy-mediation indicator lowers exposure (term 0.10 (1 - Z_proxy) in the exposure formula) and raises migration time (T = 1.5 + 0.5 Z_proxy in the lab example). Evidence: two lab hosts and a Redis service, no statistical validation.
* Relevance for this project: it supports channel/layer-aware exposure and treats proxy wrapping as a modifier, but it does not select actions or optimize under a budget.

## What the repository does

`qars` (in `pqcplan/planners.py`) implements the 2025 score with the linear T and equal weights, then migrates in score order. The formulas are the paper's; the **mapping of our asset fields is ours**: X = data lifetime, Y = migration delay (plus vendor delay), Z = mean arrival over our scenarios, sensitivity label = quartile of asset weight (middle labels 0.50 and 0.75 assumed), v = 1, q = 0.8 for key exchange and 0.2 for signatures (assumed). On the benchmark it leaves 0.594 of the do-nothing exposure (rank by risk: 0.580; optimizer: 0.322). `rank_mosca` stays as a separate simple Mosca-margin baseline.
