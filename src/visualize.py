"""
visualize.py — Visualization of BGP anomaly detection results.

Generates two plots:
1. Scatter: churn_ratio vs unique_origin_as, colored by anomaly flag
2. Bar: top 20 most anomalous prefixes by score
"""

import os
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use("Agg")  # Non-interactive backend

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "outputs")
FEATURES_FILE = os.path.join(DATA_DIR, "features.csv")
FLAGGED_FILE = os.path.join(OUTPUT_DIR, "flagged.csv")


def load_data():
    """Load features and merge anomaly flags."""
    features = pd.read_csv(FEATURES_FILE)
    flagged = pd.read_csv(FLAGGED_FILE)

    # Merge anomaly info into full feature set
    flagged_prefixes = set(flagged["prefix"])
    features["is_anomaly"] = features["prefix"].isin(flagged_prefixes)
    features["anomaly_score"] = features["prefix"].map(
        flagged.set_index("prefix")["anomaly_score"]
    ).fillna(0)

    return features, flagged


def plot_scatter(features: pd.DataFrame, output_dir: str):
    """Scatter plot: churn_ratio vs unique_origin_as, colored by anomaly."""
    fig, ax = plt.subplots(figsize=(10, 7))

    normal = features[~features["is_anomaly"]]
    anomalous = features[features["is_anomaly"]]

    ax.scatter(
        normal["churn_ratio"], normal["unique_origin_as"],
        c="#2196F3", alpha=0.4, s=20, label=f"Normal ({len(normal)})"
    )
    ax.scatter(
        anomalous["churn_ratio"], anomalous["unique_origin_as"],
        c="#F44336", alpha=0.8, s=50, marker="x", label=f"Anomalous ({len(anomalous)})"
    )

    ax.set_xlabel("Churn Ratio (withdrawals / total updates)", fontsize=12)
    ax.set_ylabel("Unique Origin ASes", fontsize=12)
    ax.set_title("BGP Prefix Anomaly Detection\nChurn Ratio vs Origin AS Diversity", fontsize=14)
    ax.legend(fontsize=11)
    ax.grid(True, alpha=0.3)

    path = os.path.join(output_dir, "scatter_anomalies.png")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    print(f"  Saved scatter plot: {path}")


def plot_top_anomalies(flagged: pd.DataFrame, output_dir: str):
    """Bar chart: top 20 most anomalous prefixes by score."""
    top20 = flagged.sort_values("anomaly_score").head(20)

    fig, ax = plt.subplots(figsize=(12, 7))

    colors = plt.cm.Reds(
        (top20["anomaly_score"].max() - top20["anomaly_score"])
        / (top20["anomaly_score"].max() - top20["anomaly_score"].min() + 1e-9)
    )

    bars = ax.barh(range(len(top20)), -top20["anomaly_score"].values, color=colors)
    ax.set_yticks(range(len(top20)))
    ax.set_yticklabels(top20["prefix"].values, fontsize=9)
    ax.set_xlabel("Anomaly Score (lower = more anomalous)", fontsize=12)
    ax.set_title("Top 20 Most Anomalous BGP Prefixes", fontsize=14)
    ax.invert_yaxis()
    ax.grid(True, axis="x", alpha=0.3)

    path = os.path.join(output_dir, "top20_anomalies.png")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    print(f"  Saved bar chart: {path}")


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    print("Loading data...")
    features, flagged = load_data()

    print("Generating plots...")
    plot_scatter(features, OUTPUT_DIR)
    plot_top_anomalies(flagged, OUTPUT_DIR)

    print("\nDone! Plots saved to outputs/")


if __name__ == "__main__":
    main()
