
import csv
import numpy as np
from collections import defaultdict

# Five-round Release benchmark dataset
PATH = "data/processed/mlkem_benchmark_interleaved.csv"

ALGORITHMS = [
    "ML-KEM-512",
    "ML-KEM-768",
    "ML-KEM-1024"
]

METRICS = [
    "keygen_us",
    "encaps_us",
    "decaps_us"
]

EXPECTED_ROWS_PER_ALGORITHM = 500

groups = defaultdict(list)
sizes = {}
total_rows = 0

# --------------------------------------------------
# 1. LOAD BENCHMARK DATA
# --------------------------------------------------

with open(PATH, newline="") as file:
    reader = csv.DictReader(file)

    for row in reader:
        algorithm = row["algorithm"]

        if algorithm not in ALGORITHMS:
            raise ValueError(f"Unexpected algorithm: {algorithm}")

        total_rows += 1

        for metric in METRICS:
            groups[(algorithm, metric)].append(
                float(row[metric])
            )

        # Store cryptographic sizes once per algorithm
        if algorithm not in sizes:
            sizes[algorithm] = {
                "public_key": int(row["public_key_bytes"]),
                "ciphertext": int(row["ciphertext_bytes"]),
                "shared_secret": int(row["shared_secret_bytes"])
            }

# --------------------------------------------------
# 2. VALIDATE DATASET
# --------------------------------------------------

print("ML-KEM RELEASE BENCHMARK STATISTICS")
print("=" * 90)

print(f"Dataset: {PATH}")
print(f"Total observations: {total_rows}")
print("Build configuration: Release")
print("Rounds: 5")
print()

for algorithm in ALGORITHMS:
    count = len(groups[(algorithm, "keygen_us")])

    if count != EXPECTED_ROWS_PER_ALGORITHM:
        raise ValueError(
            f"{algorithm}: expected "
            f"{EXPECTED_ROWS_PER_ALGORITHM} observations, "
            f"found {count}"
        )

    print(f"{algorithm}: {count} observations")

# --------------------------------------------------
# 3. CALCULATE STATISTICS
# --------------------------------------------------

print("\nPERFORMANCE STATISTICS")
print("=" * 90)

for algorithm in ALGORITHMS:
    print(f"\n{algorithm}")
    print("-" * 90)

    for metric in METRICS:
        values = np.array(
            groups[(algorithm, metric)],
            dtype=float
        )

        mean = np.mean(values)
        median = np.median(values)
        std = np.std(values, ddof=1)

        p5 = np.percentile(values, 5)
        p95 = np.percentile(values, 95)

        q1 = np.percentile(values, 25)
        q3 = np.percentile(values, 75)
        iqr = q3 - q1

        print(
            f"{metric:12} "
            f"n={len(values):3} "
            f"mean={mean:8.2f} "
            f"median={median:8.2f} "
            f"std={std:8.2f} "
            f"p5={p5:8.2f} "
            f"p95={p95:8.2f} "
            f"IQR={iqr:8.2f}"
        )

# --------------------------------------------------
# 4. CRYPTOGRAPHIC SIZES
# --------------------------------------------------

print("\nCRYPTOGRAPHIC SIZES")
print("=" * 90)

for algorithm in ALGORITHMS:
    data = sizes[algorithm]

    print(
        f"{algorithm:15} | "
        f"Public key: {data['public_key']:4} bytes | "
        f"Ciphertext: {data['ciphertext']:4} bytes | "
        f"Shared secret: {data['shared_secret']:2} bytes"
    )

# --------------------------------------------------
# 5. FINAL VALIDATION
# --------------------------------------------------

expected_total = (
    len(ALGORITHMS) * EXPECTED_ROWS_PER_ALGORITHM
)

print("\nDATASET VALIDATION")
print("=" * 90)

print(f"Expected rows: {expected_total}")
print(f"Actual rows:   {total_rows}")

if total_rows != expected_total:
    raise ValueError("Dataset row count does not match expectation.")

print("All validation checks passed.")
