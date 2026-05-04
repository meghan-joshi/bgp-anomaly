"""
explain.py — LLM-powered explanations for flagged BGP anomalies.

Uses the Anthropic API to generate human-readable explanations
for each prefix flagged as anomalous by the isolation forest.
"""

import os
import time
import pandas as pd
from anthropic import Anthropic

OUTPUT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "outputs")
INPUT_FILE = os.path.join(OUTPUT_DIR, "flagged.csv")
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "flagged_with_explanations.csv")

SYSTEM_PROMPT = """You are a BGP network security analyst. Given feature data about a BGP prefix 
that has been flagged as anomalous by an isolation forest model, explain in 2-3 sentences why 
this prefix looks suspicious and what it might indicate (e.g., route hijack, route flapping, 
misconfiguration, or subprefix hijack). Be specific about which feature values are unusual."""


def build_prefix_prompt(row: pd.Series) -> str:
    """Build a prompt describing one flagged prefix's features."""
    return f"""This BGP prefix was flagged as anomalous. Explain why based on these features:

Prefix: {row['prefix']}
Announcements: {row['announce_count']}
Withdrawals: {row['withdraw_count']}
Churn ratio (withdrawals/total): {row['churn_ratio']:.4f}
Unique origin ASes: {row['unique_origin_as']}
Average AS path length: {row['avg_as_path_len']:.1f}
Max AS path length: {int(row['max_as_path_len'])}
Prefix length: /{int(row['prefix_len'])}
Anomaly score: {row['anomaly_score']:.4f}

Context: In a normal 15-minute window, most prefixes have <10 announcements, 0-1 withdrawals, 
a churn ratio near 0, a single origin AS, and AS path lengths of 3-5 hops."""


def explain_anomalies(input_path: str, output_path: str, batch_size: int = 10) -> pd.DataFrame:
    """
    Generate LLM explanations for flagged prefixes.

    Processes in batches to manage API rate limits.
    """
    client = Anthropic()

    print(f"Loading flagged prefixes from {input_path}...")
    df = pd.read_csv(input_path)
    print(f"Loaded {len(df)} flagged prefixes")

    explanations = []
    total = len(df)

    for i, (_, row) in enumerate(df.iterrows()):
        if (i + 1) % 10 == 0 or i == 0:
            print(f"  Explaining prefix {i+1}/{total}...")

        prompt = build_prefix_prompt(row)

        try:
            response = client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=200,
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": prompt}]
            )
            explanation = response.content[0].text.strip()
        except Exception as e:
            explanation = f"[Error generating explanation: {e}]"

        explanations.append(explanation)

        # Rate limit: small delay between calls
        if (i + 1) % batch_size == 0:
            time.sleep(1)

    df["llm_explanation"] = explanations
    df.to_csv(output_path, index=False)

    print(f"\nSaved {len(df)} explanations to {output_path}")
    print(f"\nSample explanation (top anomaly):")
    print(f"  Prefix: {df.iloc[0]['prefix']}")
    print(f"  {df.iloc[0]['llm_explanation']}")

    return df


def main():
    explain_anomalies(INPUT_FILE, OUTPUT_FILE)


if __name__ == "__main__":
    main()
