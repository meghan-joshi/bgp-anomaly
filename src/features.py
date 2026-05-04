"""
features.py — Feature engineering per prefix from raw BGP updates.

Aggregates raw announcement/withdrawal data into per-prefix features
suitable for anomaly detection.
"""

import os
import pandas as pd
import numpy as np

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
INPUT_FILE = os.path.join(DATA_DIR, "raw", "bgp_updates.csv")
OUTPUT_FILE = os.path.join(DATA_DIR, "features.csv")


def extract_prefix_len(prefix: str) -> int:
    """Extract subnet mask length from CIDR notation."""
    try:
        return int(prefix.split("/")[1])
    except (IndexError, ValueError):
        return 0


def compute_as_path_length(as_path: str) -> int:
    """Count hops in an AS path string."""
    if pd.isna(as_path) or as_path == "":
        return 0
    return len(as_path.strip().split())


def engineer_features(input_path: str, output_path: str) -> pd.DataFrame:
    """
    Compute per-prefix features from raw BGP updates CSV.

    Features:
    - announce_count: total announcements
    - withdraw_count: total withdrawals
    - churn_ratio: withdrawals / (announcements + withdrawals)
    - unique_origin_as: distinct origin ASes seen
    - avg_as_path_len: mean AS path length
    - max_as_path_len: max AS path length
    - prefix_len: subnet mask length
    """
    print(f"Loading {input_path}...")
    df = pd.read_csv(input_path)
    print(f"Loaded {len(df)} records for {df['prefix'].nunique()} unique prefixes")

    # Compute AS path lengths
    df["as_path_len"] = df["as_path"].apply(compute_as_path_length)

    # Split by type
    announces = df[df["type"] == "A"]
    withdrawals = df[df["type"] == "W"]

    # Announce counts per prefix
    announce_counts = announces.groupby("prefix").size().reset_index(name="announce_count")

    # Withdrawal counts per prefix
    withdraw_counts = withdrawals.groupby("prefix").size().reset_index(name="withdraw_count")

    # Unique origin ASes per prefix (from announcements only — withdrawals lack origin)
    unique_origins = announces.groupby("prefix")["origin_as"].nunique().reset_index(
        name="unique_origin_as"
    )

    # AS path length stats (from announcements)
    path_stats = announces.groupby("prefix")["as_path_len"].agg(
        avg_as_path_len="mean",
        max_as_path_len="max"
    ).reset_index()

    # Get all unique prefixes
    all_prefixes = pd.DataFrame({"prefix": df["prefix"].unique()})

    # Merge all features
    features = all_prefixes.merge(announce_counts, on="prefix", how="left")
    features = features.merge(withdraw_counts, on="prefix", how="left")
    features = features.merge(unique_origins, on="prefix", how="left")
    features = features.merge(path_stats, on="prefix", how="left")

    # Fill NaN (prefixes with only withdrawals won't have announce stats)
    features["announce_count"] = features["announce_count"].fillna(0).astype(int)
    features["withdraw_count"] = features["withdraw_count"].fillna(0).astype(int)
    features["unique_origin_as"] = features["unique_origin_as"].fillna(0).astype(int)
    features["avg_as_path_len"] = features["avg_as_path_len"].fillna(0)
    features["max_as_path_len"] = features["max_as_path_len"].fillna(0).astype(int)

    # Compute derived features
    total = features["announce_count"] + features["withdraw_count"]
    features["churn_ratio"] = np.where(total > 0, features["withdraw_count"] / total, 0)
    features["prefix_len"] = features["prefix"].apply(extract_prefix_len)

    # Reorder columns
    features = features[[
        "prefix", "announce_count", "withdraw_count", "churn_ratio",
        "unique_origin_as", "avg_as_path_len", "max_as_path_len", "prefix_len"
    ]]

    features.to_csv(output_path, index=False)
    print(f"\nSaved {len(features)} prefix features to {output_path}")

    # Summary stats
    print(f"\nFeature summary:")
    print(f"  Prefixes with withdrawals: {(features['withdraw_count'] > 0).sum()}")
    print(f"  Mean churn ratio: {features['churn_ratio'].mean():.4f}")
    print(f"  Prefixes with multiple origins: {(features['unique_origin_as'] > 1).sum()}")

    return features


def main():
    engineer_features(INPUT_FILE, OUTPUT_FILE)


if __name__ == "__main__":
    main()
