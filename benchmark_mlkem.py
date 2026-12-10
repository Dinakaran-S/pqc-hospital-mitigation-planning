
import oqs
import time
import csv
import statistics
from pathlib import Path

# Algorithms to compare
algorithms = [
    "ML-KEM-512",
    "ML-KEM-768",
    "ML-KEM-1024"
]

# Benchmark settings
WARMUP = 5
ITERATIONS = 100

# Output location
output_dir = Path("data/processed")
output_dir.mkdir(parents=True, exist_ok=True)

output_file = output_dir / "mlkem_benchmark.csv"

results = []

print("ML-KEM BENCHMARK")
print("================")
print("Library version:", oqs.oqs_version())
print("Warmup iterations:", WARMUP)
print("Measured iterations:", ITERATIONS)

for algorithm in algorithms:

    print(f"\nTesting {algorithm}...")

    alice = oqs.KeyEncapsulation(algorithm)
    bob = oqs.KeyEncapsulation(algorithm)

    try:
        for i in range(WARMUP + ITERATIONS):

            # Measure key generation
            start = time.perf_counter_ns()
            public_key = alice.generate_keypair()
            keygen_time = time.perf_counter_ns() - start

            # Measure encapsulation
            start = time.perf_counter_ns()
            ciphertext, bob_secret = bob.encap_secret(public_key)
            encaps_time = time.perf_counter_ns() - start

            # Measure decapsulation
            start = time.perf_counter_ns()
            alice_secret = alice.decap_secret(ciphertext)
            decaps_time = time.perf_counter_ns() - start

            # Verify correctness
            if alice_secret != bob_secret:
                raise RuntimeError(
                    f"Shared secrets do not match for {algorithm}"
                )

            # Ignore warmup measurements
            if i >= WARMUP:
                results.append({
                    "library_version": oqs.oqs_version(),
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

    print(f"{algorithm}: completed successfully")

# Save raw measurements
fieldnames = results[0].keys()

with open(output_file, "w", newline="") as file:
    writer = csv.DictWriter(file, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(results)

# Display summary
print("\n========== BENCHMARK RESULTS ==========")

for algorithm in algorithms:

    algorithm_results = [
        row for row in results
        if row["algorithm"] == algorithm
    ]

    print(f"\n{algorithm}")

    for operation in ["keygen_us", "encaps_us", "decaps_us"]:

        values = [row[operation] for row in algorithm_results]

        print(
            f"{operation}: "
            f"Mean = {statistics.mean(values):.2f} us | "
            f"Median = {statistics.median(values):.2f} us"
        )

print("\nAll shared-secret checks passed.")
print("Benchmark saved to:", output_file)
