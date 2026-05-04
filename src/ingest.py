"""
ingest.py — Download and parse RouteViews MRT updates into CSV.

Fetches a recent 15-minute BGP updates file from RouteViews,
parses it with pybgpkit_parser, and outputs a structured CSV.
"""

import os
import csv
from datetime import datetime, timezone
from pybgpkit_parser import Parser

# Configuration
ROUTEVIEWS_BASE = "http://archive.routeviews.org/bgpdata"
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "raw")
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "bgp_updates.csv")


def get_recent_updates_url():
    """Construct URL for a recent RouteViews updates file."""
    # Use a known recent file — May 3, 2026 23:00 UTC
    return f"{ROUTEVIEWS_BASE}/2026.05/UPDATES/updates.20260503.2300.bz2"


def parse_mrt_to_csv(url: str, output_path: str) -> int:
    """
    Parse an MRT updates file from URL and write to CSV.

    Returns the number of records written.
    """
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    print(f"Parsing MRT file: {url}")
    parser = Parser(url=url)

    fieldnames = ["timestamp", "prefix", "as_path", "origin_as", "type"]
    count = 0

    with open(output_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()

        for elem in parser:
            elem_type = elem.elem_type
            if elem_type not in ("A", "W"):
                continue

            prefix = elem.prefix
            if not prefix:
                continue

            # Extract origin AS from origin_asns list or end of as_path
            origin_asns = elem.origin_asns or []
            if origin_asns:
                origin_as = origin_asns[0]
            else:
                as_path = elem.as_path or ""
                parts = as_path.strip().split()
                origin_as = int(parts[-1]) if parts else 0

            writer.writerow({
                "timestamp": elem.timestamp,
                "prefix": prefix,
                "as_path": elem.as_path or "",
                "origin_as": origin_as,
                "type": elem_type,
            })
            count += 1

    return count


def main():
    url = get_recent_updates_url()
    print(f"RouteViews URL: {url}")
    print(f"Output: {OUTPUT_FILE}")
    print()

    count = parse_mrt_to_csv(url, OUTPUT_FILE)

    print(f"\nDone! Wrote {count} records to {OUTPUT_FILE}")

    # Quick stats
    unique_prefixes = set()
    announces = 0
    withdrawals = 0
    with open(OUTPUT_FILE, "r") as f:
        reader = csv.DictReader(f)
        for row in reader:
            unique_prefixes.add(row["prefix"])
            if row["type"] == "A":
                announces += 1
            else:
                withdrawals += 1

    print(f"Unique prefixes: {len(unique_prefixes)}")
    print(f"Announcements: {announces}")
    print(f"Withdrawals: {withdrawals}")


if __name__ == "__main__":
    main()
