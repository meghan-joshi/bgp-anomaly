"""
model.py — Isolation forest anomaly detection on BGP prefix features.

Trains an unsupervised isolation forest to flag prefixes with
unusual behavior patterns (potential hijacks, flapping, misconfigs).
"""

import os
import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import IsolationForest

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "outputs")
INPUT_FILE = os.path.join(DATA_DIR, "features.csv")
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "flagged.csv")

FEATURE_COLS = [
    "announce_count", "withdraw_count", "churn_ratio",
    "unique_origin_as", "avg_as_path_len", "max_as_path_len", "prefix_len"
]


def train_and_predict(input_path: str, output_path: str) -> pd.DataFrame:
    """
    Train isolation forest on prefix features, flag anomalies.

    Returns DataFrame with anomaly scores and flags.
    """
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    print(f"Loading features from {input_path}...")
    df = pd.read_csv(input_path)
    print(f"Loaded {len(df)} prefixes")

    # Normalize features
    scaler = StandardScaler()
    X = scaler.fit_transform(df[FEATURE_COLS])
    print(f"Scaled {len(FEATURE_COLS)} features")

    # Train isolation forest
    model = IsolationForest(
        contamination=0.05,
        random_state=42,
        n_estimators=100,
        n_jobs=-1
    )
    print("Training IsolationForest (contamination=0.05)...")
    model.fit(X)

    # Score and predict
    df["anomaly_score"] = model.decision_function(X)
    df["is_anomaly"] = model.predict(X) == -1  # -1 = anomaly in sklearn

    # Save all prefixes with scores (flagged ones marked)
    flagged = df[df["is_anomaly"]].sort_values("anomaly_score")
    flagged.to_csv(output_path, index=False)

    print(f"\nResults:")
    print(f"  Total prefixes: {len(df)}")
    print(f"  Flagged anomalous: {df['is_anomaly'].sum()} ({df['is_anomaly'].mean()*100:.1f}%)")
    print(f"  Saved to {output_path}")

    # Show top anomalies
    print(f"\nTop 10 most anomalous prefixes:")
    top = flagged.head(10)[["prefix", "announce_count", "withdraw_count",
                            "churn_ratio", "unique_origin_as", "anomaly_score"]]
    print(top.to_string(index=False))

    return df


def main():
    train_and_predict(INPUT_FILE, OUTPUT_FILE)


if __name__ == "__main__":
    main()
