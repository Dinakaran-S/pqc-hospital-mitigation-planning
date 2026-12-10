
import oqs
import time
import csv
import statistics
import random
from pathlib import Path

# Algorithms to compare
ALGORITHMS = [
    "ML-KEM-512",
    "ML-KEM-768",
    "ML-KEM-1024"
]

# Benchmark configuration
WARMUP = 5
ITERATIONS = 100
ROUNDS = 5

# Reproducible randomization of algorithm order
RANDOM_SEED = 42
rng = random.Random(RANDOM_SEED)

# Separate output file for the improved experiment
OUTPUT_DIR = Path("data/processed")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = OUTPUT_DIR / "mlkem_benchmark_interleaved.csv"

results = []

print("ML-KEM INTERLEAVED BENCHMARK")
print("============================")
print("Library version:", oqs.oqs_version())
print("Warmup per algorithm:", WARMUP)
print("Iterations per algorithm per round:", ITERATIONS)
print("Independent rounds:", ROUNDS)
print("Random seed:", RANDOM_SEED)

for round_number in range(1, ROUNDS + 1):

    round_algorithms = ALGORITHMS.copy()
    rng.shuffle(round_algorithms)

    print(f"\nROUND {round_number}")
    print("Algorithm order:", round_algorithms)

    for algorithm in round_algorithms:

        print(f"Testing {algorithm}...")

        alice = oqs.KeyEncapsulation(algorithm)
        bob = oqs.KeyEncapsulation(algorithm)

        try:
            for i in range(WARMUP + ITERATIONS):

                # Key generation
                start = time.perf_counter_ns()
                public_key = alice.generate_keypair()
                keygen_time = time.perf_counter_ns() - start

                # Encapsulation
                start = time.perf_counter_ns()
                ciphertext, bob_secret = bob.encap_secret(public_key)
                encaps_time = time.perf_counter_ns() - start

                # Decapsulation
                start = time.perf_counter_ns()
                alice_secret = alice.decap_secret(ciphertext)
                decaps_time = time.perf_counter_ns() - start

                # Correctness verification
                if alice_secret != bob_secret:
                    raise RuntimeError(
                        f"Shared secrets do not match: {algorithm}"
                    )

                # Skip warmup observations
                if i >= WARMUP:
                    results.append({
                        "library_version": oqs.oqs_version(),
                        "round": round_number,
                        "algorithm": algorithm,
                        "iteration": i - WARMUP + 1,
                        "keygen_us": keygen_time / 1000,
                        "encaps_us": encaps_time / 1000,
                        "decaps_us": decaps_time / 1000,
                        "public_key_bytes": len(public_key),
                        "ciphertext_bytes": len(ciphertext),
                        "shared_secret_bytes": len(alice_secret)
                    })

        finally:
            alice.free()
            bob.free()

        print(f"{algorithm}: completed")

# Save raw observations
fieldnames = list(results[0].keys())

with open(OUTPUT_FILE, "w", newline="") as file:
    writer = csv.DictWriter(file, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(results)

# Display descriptive statistics
print("\n========== BENCHMARK SUMMARY ==========")

for algorithm in ALGORITHMS:

    algorithm_results = [
        row for row in results
        if row["algorithm"] == algorithm
    ]

    print(f"\n{algorithm}")

    for operation in ["keygen_us", "encaps_us", "decaps_us"]:

        values = [
            row[operation] for row in algorithm_results
        ]

        sorted_values = sorted(values)

        q1 = statistics.median(sorted_values[:len(values) // 2])
        q3 = statistics.median(sorted_values[(len(values) + 1) // 2:])

        print(f"\n{operation}")
        print(f"Mean:   {statistics.mean(values):.2f} us")
        print(f"Median: {statistics.median(values):.2f} us")
        print(f"Std:    {statistics.stdev(values):.2f} us")
        print(f"IQR:    {q3 - q1:.2f} us")

print("\nTotal observations:", len(results))
print("All shared-secret checks passed.")
print("Saved to:", OUTPUT_FILE)
