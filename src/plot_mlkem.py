
import csv
import statistics
import matplotlib.pyplot as plt
from pathlib import Path

# Use the new five-round Release benchmark
input_file = Path("data/processed/mlkem_benchmark_interleaved.csv")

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

# Read benchmark data
with open(input_file, newline="") as file:
    reader = csv.DictReader(file)

    for row in reader:
        algorithm = row["algorithm"]

        for operation in operations:
            data[algorithm].setdefault(operation, [])
            data[algorithm][operation].append(
                float(row[operation])
            )

# Check that all expected observations exist
for algorithm in algorithms:
    for operation in operations:
        count = len(data[algorithm].get(operation, []))

        if count != 500:
            raise ValueError(
                f"{algorithm}, {operation}: expected 500 observations, got {count}"
            )

# Create three comparison panels
fig, axes = plt.subplots(1, 3, figsize=(17, 5))

for ax, (operation, title) in zip(axes, operations.items()):

    means = [
        statistics.mean(data[algorithm][operation])
        for algorithm in algorithms
    ]

    std_devs = [
        statistics.stdev(data[algorithm][operation])
        for algorithm in algorithms
    ]

    bars = ax.bar(
        algorithms,
        means,
        yerr=std_devs,
        capsize=5,
        edgecolor="black",
        linewidth=0.7
    )

    ax.set_title(title, fontsize=12, fontweight="bold")
    ax.set_ylabel("Execution Time (microseconds)")
    ax.set_xlabel("ML-KEM Parameter Set")
    ax.tick_params(axis="x", rotation=20)
    ax.grid(axis="y", alpha=0.3)
    ax.set_axisbelow(True)

    for bar, mean, std in zip(bars, means, std_devs):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            mean + std + max(means) * 0.02,
            f"{mean:.2f}",
            ha="center",
            va="bottom",
            fontsize=9
        )

    ax.set_ylim(
        0,
        max(m + s for m, s in zip(means, std_devs)) * 1.18
    )

fig.suptitle(
    "ML-KEM Performance Comparison (Release Build, 5 Rounds, n=500 per Algorithm)",
    fontsize=13,
    fontweight="bold"
)

plt.tight_layout()

# Save separately; preserve the original graph
output_file = Path("data/processed/mlkem_comparison_release.png")
output_file.parent.mkdir(parents=True, exist_ok=True)

plt.savefig(output_file, dpi=300, bbox_inches="tight")

print("Graph saved:", output_file)
print("Input observations per algorithm: 500")
print("Build configuration: Release")

plt.show()
