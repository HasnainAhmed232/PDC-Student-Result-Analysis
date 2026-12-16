"""Summarize measured benchmark runs and create the four required graphs."""
import csv
import statistics
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
GRAPHS = RESULTS / "graphs"
TIMINGS = RESULTS / "timings.csv"
DATASET_SIZES = {"small.csv": 100_000, "medium.csv": 1_000_000, "large.csv": 10_000_000}


def read_runs():
    groups = defaultdict(list)
    with TIMINGS.open(newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            key = (row["dataset"], row["version"], int(row["processes"]), int(row["threads"]))
            groups[key].append({
                "read": float(row["read_seconds"]),
                "analysis": float(row["analysis_seconds"]),
                "communication": float(row["communication_seconds"]),
                "total": float(row["total_seconds"]),
            })
    incomplete = [key for key, runs in groups.items() if len(runs) != 5]
    if incomplete:
        raise SystemExit(f"Every configuration needs exactly five runs; incomplete: {incomplete}")
    return groups


def main():
    if not TIMINGS.exists():
        raise SystemExit("Run bash benchmark.sh first; results/timings.csv is missing.")
    GRAPHS.mkdir(parents=True, exist_ok=True)

    groups = read_runs()
    medians = {}
    for key, runs in groups.items():
        medians[key] = {
            name: statistics.median(run[name] for run in runs)
            for name in ("read", "analysis", "communication", "total")
        }

    baseline = {
        dataset: medians[(dataset, "sequential", 1, 1)]["analysis"]
        for dataset in DATASET_SIZES
    }
    summary_path = RESULTS / "summary.csv"
    with summary_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow([
            "dataset", "version", "processes", "threads", "workers", "median_read_seconds",
            "median_analysis_seconds", "median_communication_seconds", "median_total_seconds",
            "speedup", "efficiency_percent",
            "estimated_serial_fraction", "runs_in_median",
        ])
        for key in sorted(medians):
            dataset, version, processes, threads = key
            workers = processes * threads
            values = medians[key]
            speedup = baseline[dataset] / values["analysis"]
            efficiency = 100.0 * speedup / workers
            serial_fraction = "" if workers == 1 or speedup <= 1.0 else (
                f"{(1.0 / speedup - 1.0 / workers) / (1.0 - 1.0 / workers):.4f}"
            )
            writer.writerow([
                dataset, version, processes, threads, workers,
                f"{values['read']:.6f}", f"{values['analysis']:.6f}",
                f"{values['communication']:.6f}", f"{values['total']:.6f}",
                f"{speedup:.4f}", f"{efficiency:.2f}",
                serial_fraction, len(groups[key]),
            ])

    with (RESULTS / "summary.md").open("w", encoding="utf-8") as file:
        file.write("# Measured timing summary\n\n")
        file.write("Values are medians of the raw runs. Speedup and efficiency use analysis time.\n\n")
        file.write("| Dataset | Version | Configuration | Read (s) | Analysis (s) | Communication (s) | Total (s) | Speedup | Efficiency |\n")
        file.write("|---|---|---:|---:|---:|---:|---:|---:|---:|\n")
        for dataset in DATASET_SIZES:
            for version in ("sequential", "openmp", "mpi", "hybrid"):
                candidates = [key for key in medians if key[0] == dataset and key[1] == version]
                best = min(candidates, key=lambda key: medians[key]["analysis"])
                _, _, processes, threads = best
                workers = processes * threads
                values = medians[best]
                speedup = baseline[dataset] / values["analysis"]
                efficiency = 100.0 * speedup / workers
                configuration = "1" if version == "sequential" else (
                    f"{threads} threads" if version == "openmp" else
                    f"{processes} processes" if version == "mpi" else
                    f"{processes} x {threads}"
                )
                file.write(
                    f"| {dataset} | {version} | {configuration} | {values['read']:.6f} | "
                    f"{values['analysis']:.6f} | {values['communication']:.6f} | "
                    f"{values['total']:.6f} | "
                    f"{speedup:.3f} | {efficiency:.2f}% |\n"
                )

    large_baseline = baseline["large.csv"]
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    for version, marker in (("openmp", "o"), ("mpi", "s")):
        points = sorted(
            (key[2] * key[3], large_baseline / medians[key]["analysis"], key)
            for key in medians if key[0] == "large.csv" and key[1] == version
        )
        axes[0].plot([item[0] for item in points], [item[1] for item in points],
                     marker=marker, label=version)
        axes[1].plot([item[0] for item in points],
                     [100.0 * item[1] / item[0] for item in points],
                     marker=marker, label=version)
    hybrid_markers = ["^", "v", "D", "P"]
    hybrid_keys = sorted(key for key in medians if key[0] == "large.csv" and key[1] == "hybrid")
    for marker, key in zip(hybrid_markers, hybrid_keys):
        workers = key[2] * key[3]
        speedup = large_baseline / medians[key]["analysis"]
        label = f"hybrid {key[2]}x{key[3]}"
        axes[0].scatter([workers], [speedup], marker=marker, label=label, s=50)
        axes[1].scatter([workers], [100.0 * speedup / workers], marker=marker, label=label, s=50)
    axes[0].plot([1, 2, 4, 8], [1, 2, 4, 8], "k--", label="ideal")
    axes[0].set(title="Large dataset speedup", xlabel="Workers (p)", ylabel="Speedup")
    axes[1].set(title="Large dataset efficiency", xlabel="Workers (p)", ylabel="Efficiency (%)")
    for axis in axes:
        axis.set_xticks([1, 2, 4, 8])
        axis.grid(True, alpha=0.3)
        axis.legend()
    fig.tight_layout()
    axes[0].figure.set_size_inches(7, 5)
    axes[0].figure.delaxes(axes[1])
    axes[0].figure.tight_layout()
    axes[0].figure.savefig(GRAPHS / "speedup_large.png", dpi=160)
    plt.close(fig)

    fig, axis = plt.subplots(figsize=(7, 5))
    for version, marker in (("openmp", "o"), ("mpi", "s")):
        points = sorted(
            (key[2] * key[3], large_baseline / medians[key]["analysis"], key)
            for key in medians if key[0] == "large.csv" and key[1] == version
        )
        axis.plot([item[0] for item in points],
                  [100.0 * item[1] / item[0] for item in points],
                  marker=marker, label=version)
    for marker, key in zip(hybrid_markers, hybrid_keys):
        workers = key[2] * key[3]
        speedup = large_baseline / medians[key]["analysis"]
        axis.scatter([workers], [100.0 * speedup / workers], marker=marker,
                     label=f"hybrid {key[2]}x{key[3]}", s=50)
    axis.set_xticks([1, 2, 4, 8])
    axis.set(title="Large dataset efficiency", xlabel="Workers (p)", ylabel="Efficiency (%)")
    axis.grid(True, alpha=0.3)
    axis.legend()
    fig.tight_layout()
    fig.savefig(GRAPHS / "efficiency_large.png", dpi=160)
    plt.close(fig)

    fig, axis = plt.subplots(figsize=(8, 5))
    for version in ("sequential", "openmp", "mpi", "hybrid"):
        sizes = []
        times = []
        for dataset, count in DATASET_SIZES.items():
            candidates = [key for key in medians if key[0] == dataset and key[1] == version]
            best = min(candidates, key=lambda key: medians[key]["analysis"])
            sizes.append(count)
            times.append(medians[best]["analysis"])
        axis.plot(sizes, times, marker="o", label=version)
    axis.set_xscale("log")
    axis.set(title="Best measured analysis time by dataset size",
             xlabel="Students", ylabel="Median analysis time (seconds)")
    axis.grid(True, alpha=0.3)
    axis.legend()
    fig.tight_layout()
    fig.savefig(GRAPHS / "analysis_time_by_size.png", dpi=160)
    plt.close(fig)

    labels = []
    read_values = []
    analysis_values = []
    for dataset in DATASET_SIZES:
        for version in ("sequential", "openmp", "mpi", "hybrid"):
            candidates = [key for key in medians if key[0] == dataset and key[1] == version]
            best = min(candidates, key=lambda key: medians[key]["analysis"])
            labels.append(f"{dataset.split('.')[0]}\n{version}")
            read_values.append(medians[best]["read"])
            analysis_values.append(medians[best]["analysis"])
    fig, axis = plt.subplots(figsize=(14, 6))
    positions = list(range(len(labels)))
    axis.bar(positions, read_values, label="Read")
    axis.bar(positions, analysis_values, bottom=read_values, label="Analysis")
    axis.set_xticks(positions, labels, rotation=45, ha="right")
    axis.set_ylabel("Median time (seconds)")
    axis.set_title("Read and analysis times for each version's fastest configuration")
    axis.legend()
    fig.tight_layout()
    fig.savefig(GRAPHS / "read_analysis_stacked.png", dpi=160)
    plt.close(fig)

    print(f"Created {summary_path.name}, summary.md, and four PNG graphs in {GRAPHS}")


if __name__ == "__main__":
    main()
