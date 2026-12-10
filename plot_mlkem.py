
import csv
import statistics
import matplotlib.pyplot as plt
from pathlib import Path

input_file = Path("data/processed/mlkem_benchmark.csv")

algorithms = [
    "ML-KEM-512",
    "ML-KEM-768",
    "ML-KEM-1024"
]

operations = {
    "keygen_us": "Key Generation",
    "encaps_us": "Encapsulation",
    "decaps_us": "Decapsulation"
}

data = {algorithm: {} for algorithm in algorithms}

with open(input_file, newline="") as file:
    reader = csv.DictReader(file)

    for row in reader:
        algorithm = row["algorithm"]

        for operation in operations:
            data[algorithm].setdefault(operation, [])
            data[algorithm][operation].append(
                float(row[operation])
            )

fig, axes = plt.subplots(1, 3, figsize=(15, 5))

for ax, (operation, title) in zip(axes, operations.items()):

    means = [
        statistics.mean(data[algorithm][operation])
        for algorithm in algorithms
    ]

    ax.bar(algorithms, means)

    ax.set_title(title)
    ax.set_ylabel("Time (microseconds)")
    ax.tick_params(axis="x", rotation=20)
    ax.grid(axis="y", alpha=0.3)

fig.suptitle("ML-KEM Performance Comparison")
plt.tight_layout()

output_file = Path("data/processed/mlkem_comparison.png")
plt.savefig(output_file, dpi=300, bbox_inches="tight")

print("Graph saved:", output_file)

plt.show()
