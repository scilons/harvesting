#!/usr/bin/env python3
"""Script to visualize token statistics from the following directories:
- resources/token_stats/histogram/token_count
- resources/token_stats/histogram/token_count__chars
- resources/token_stats/summary/token_count
"""

import argparse
import json
import os

import matplotlib.pyplot as plt
import pandas as pd
from tqdm import tqdm


def load_summary_data(directory):
    """Load summary data from JSON files in the specified directory."""
    summary_data = []
    files = sorted([f for f in os.listdir(directory) if f.endswith(".json")])

    for file in tqdm(files, desc="Loading summary data"):
        file_path = os.path.join(directory, file)
        with open(file_path, "r") as f:
            data = json.load(f)
            # Add file index to the data
            file_index = int(file.split(".")[0])
            data["file_index"] = file_index
            summary_data.append(data)

    return summary_data


def load_histogram_data(directory, max_files=None):
    """Load histogram data from JSON files in the specified directory."""
    histogram_data = []
    files = sorted([f for f in os.listdir(directory) if f.endswith(".json")])

    if max_files:
        files = files[:max_files]

    for file in tqdm(
        files, desc=f"Loading histogram data from {os.path.basename(directory)}"
    ):
        file_path = os.path.join(directory, file)
        with open(file_path, "r") as f:
            data = json.load(f)
            # Add file index to the data
            file_index = int(file.split(".")[0])
            histogram_data.append({"file_index": file_index, "data": data})

    return histogram_data


def visualize_summary_data(summary_data, output_dir):
    """Create visualizations for summary data."""
    os.makedirs(output_dir, exist_ok=True)

    # Extract data for plotting
    indices = [d["file_index"] for d in summary_data]
    means = [d["summary"]["mean"] for d in summary_data]
    std_devs = [d["summary"]["std_dev"] for d in summary_data]
    mins = [d["summary"]["min"] for d in summary_data]
    maxs = [d["summary"]["max"] for d in summary_data]
    totals = [d["summary"]["total"] for d in summary_data]

    # Create a DataFrame for easier manipulation
    df = pd.DataFrame(
        {
            "file_index": indices,
            "mean": means,
            "std_dev": std_devs,
            "min": mins,
            "max": maxs,
            "total": totals,
        }
    )

    # Plot mean token counts
    plt.figure(figsize=(12, 6))
    plt.plot(df["file_index"], df["mean"], marker="o")
    plt.fill_between(
        df["file_index"],
        df["mean"] - df["std_dev"],
        df["mean"] + df["std_dev"],
        alpha=0.2,
    )
    plt.title("Mean Token Count per File with Standard Deviation")
    plt.xlabel("File Index")
    plt.ylabel("Mean Token Count")
    plt.grid(True)
    plt.savefig(os.path.join(output_dir, "mean_token_count.png"))
    plt.close()

    # Plot min and max token counts
    plt.figure(figsize=(12, 6))
    plt.plot(df["file_index"], df["min"], marker="o", label="Min")
    plt.plot(df["file_index"], df["max"], marker="o", label="Max")
    plt.title("Min and Max Token Counts per File")
    plt.xlabel("File Index")
    plt.ylabel("Token Count")
    plt.legend()
    plt.grid(True)
    plt.savefig(os.path.join(output_dir, "min_max_token_count.png"))
    plt.close()

    # Plot total token counts
    plt.figure(figsize=(12, 6))
    plt.plot(df["file_index"], df["total"], marker="o")
    plt.title("Total Token Count per File")
    plt.xlabel("File Index")
    plt.ylabel("Total Token Count")
    plt.grid(True)
    plt.savefig(os.path.join(output_dir, "total_token_count.png"))
    plt.close()

    print(f"Summary visualizations saved to {output_dir}")


def analyze_histogram_data(histogram_data, output_dir, prefix):
    """Analyze and visualize histogram data."""
    os.makedirs(output_dir, exist_ok=True)

    # Dictionary to aggregate token counts across all files
    aggregated_token_counts = {}

    for file_data in histogram_data:
        data = file_data["data"]

        # Convert to list of (token_id, total) tuples
        token_counts = [
            (token_id, token_data.get("total", 0))
            for token_id, token_data in data.items()
        ]

        # Aggregate token counts across all files
        for token_id, count in token_counts:
            if token_id in aggregated_token_counts:
                aggregated_token_counts[token_id] += count
            else:
                aggregated_token_counts[token_id] = count

    # Plot top 20 tokens aggregated across all files
    aggregated_counts = [
        (token_id, count) for token_id, count in aggregated_token_counts.items()
    ]
    aggregated_counts.sort(key=lambda x: x[1], reverse=True)
    top_20_aggregated = aggregated_counts[:20]

    token_ids = [str(t[0]) for t in top_20_aggregated]
    counts = [t[1] for t in top_20_aggregated]

    plt.figure(figsize=(14, 8))
    bars = plt.bar(token_ids, counts)

    # Add count labels on top of bars
    for bar in bars:
        height = bar.get_height()
        plt.text(
            bar.get_x() + bar.get_width() / 2.0,
            height,
            f"{int(height):,}",
            ha="center",
            va="bottom",
            rotation=0,
        )

    plt.title("Top 20 Tokens by Frequency - Total Across All Files")
    plt.xlabel("Token ID")
    plt.ylabel("Count")
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, f"{prefix}_top20_tokens_total.png"))
    plt.close()

    print(f"Histogram visualization for {prefix} total saved to {output_dir}")


def main():
    parser = argparse.ArgumentParser(description="Visualize token statistics.")
    parser.add_argument(
        "--token-count-dir",
        type=str,
        default="/Users/lfoppiano/development/projects/scilons/harvesting/resources/token_stats/histogram/token_count",
        help="Directory containing token_count JSON files",
    )
    parser.add_argument(
        "--token-count-chars-dir",
        type=str,
        default="/Users/lfoppiano/development/projects/scilons/harvesting/resources/token_stats/histogram/token_count__chars",
        help="Directory containing token_count__chars JSON files",
    )
    parser.add_argument(
        "--summary-dir",
        type=str,
        default="/Users/lfoppiano/development/projects/scilons/harvesting/resources/token_stats/summary/token_count",
        help="Directory containing summary JSON files",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default="./token_stats_visualizations",
        help="Directory to save visualizations",
    )
    parser.add_argument(
        "--max-files",
        type=int,
        default=50,
        help="Maximum number of histogram files to process (default: 5)",
    )

    args = parser.parse_args()

    # Create output directory
    os.makedirs(args.output_dir, exist_ok=True)

    # Load and visualize summary data
    print("Processing summary data...")
    summary_data = load_summary_data(args.summary_dir)
    visualize_summary_data(summary_data, os.path.join(args.output_dir, "summary"))

    # Load and analyze histogram data (token_count)
    print("Processing token_count histogram data...")
    token_count_data = load_histogram_data(args.token_count_dir, args.max_files)
    analyze_histogram_data(
        token_count_data,
        os.path.join(args.output_dir, "histogram_token_count"),
        "token_count",
    )

    # Load and analyze histogram data (token_count__chars)
    print("Processing token_count__chars histogram data...")
    token_count_chars_data = load_histogram_data(
        args.token_count_chars_dir, args.max_files
    )
    analyze_histogram_data(
        token_count_chars_data,
        os.path.join(args.output_dir, "histogram_token_count_chars"),
        "token_count_chars",
    )

    print(f"All visualizations have been saved to {args.output_dir}")


if __name__ == "__main__":
    main()
