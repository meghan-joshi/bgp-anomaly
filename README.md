# BGP Route Instability Predictor

An unsupervised anomaly detection system that ingests real BGP routing data, engineers behavioral features per prefix, and flags unstable routes using an isolation forest, with optional LLM-powered explanations for each flagged anomaly.

## Why I Built This

BGP is the backbone of Internet routing, yet most monitoring stops at "is the session up." I wanted to go deeper: take raw routing data and surface the prefixes that are actually behaving abnormally. The techniques here (feature engineering on route updates, unsupervised anomaly detection) translate directly to detecting instability in any production network fabric.

## What Is BGP and Why Does Instability Matter?

BGP (Border Gateway Protocol) is how autonomous systems on the Internet agree on how to reach IP prefixes. When a prefix is "unstable" (rapidly announced and withdrawn, advertised from multiple unexpected origins, or routed through unusually long paths) it can indicate a route hijack, a misconfiguration, or a failing link. Detecting this early prevents traffic blackholing and data exfiltration.

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Set Anthropic API key (needed for explain.py only)
export ANTHROPIC_API_KEY="your-key-here"

# Run end-to-end pipeline
python src/ingest.py       # Download & parse RouteViews MRT data
python src/features.py     # Engineer per-prefix features
python src/model.py        # Train isolation forest, flag anomalies
python src/explain.py      # Generate LLM explanations (requires API key)
python src/visualize.py    # Generate plots
```

## Pipeline

| Step | Script | Input | Output |
|------|--------|-------|--------|
| 1 | `ingest.py` | RouteViews MRT file (HTTP) | `data/raw/bgp_updates.csv` |
| 2 | `features.py` | Raw CSV | `data/features.csv` |
| 3 | `model.py` | Features CSV | `outputs/flagged.csv` |
| 4 | `explain.py` | Flagged CSV | `outputs/flagged_with_explanations.csv` |
| 5 | `visualize.py` | Features + Flagged | `outputs/*.png` |

## Features Engineered

| Feature | Description |
|---------|-------------|
| `announce_count` | Total announcements in window |
| `withdraw_count` | Total withdrawals in window |
| `churn_ratio` | withdrawals / (announcements + withdrawals) |
| `unique_origin_as` | Distinct origin ASes seen |
| `avg_as_path_len` | Mean AS path length |
| `max_as_path_len` | Max AS path length |
| `prefix_len` | Subnet mask length (/8 vs /24) |

## Sample Output

From a 15-minute RouteViews updates file:
- **115,831** BGP update records parsed
- **4,928** unique prefixes observed
- **247** prefixes flagged as anomalous (5%)

Top anomalies show high churn ratios (>15% of updates are withdrawals) and extremely elevated announcement counts, classic indicators of route flapping.

### Anomaly Scatter Plot
![Scatter plot of churn ratio vs origin AS diversity](outputs/scatter_anomalies.png)

### Top 20 Anomalous Prefixes
![Bar chart of top 20 most anomalous prefixes](outputs/top20_anomalies.png)

## What I'd Do Next

1. **Supervised model with labeled hijack data**: RIPE RIS has historical confirmed hijack events; train a classifier on those labels for precision
2. **RPKI validation integration**: cross-reference flagged prefixes against ROA (Route Origin Authorization) data to confirm unauthorized origins
3. **Streaming via Kafka**: replace batch MRT parsing with a real-time BGP feed (e.g., OpenBMP to Kafka to feature pipeline) for continuous monitoring
4. **Multi-window trend analysis**: compare a prefix's behavior across 1hr/6hr/24hr windows to distinguish transient flaps from persistent instability
5. **Alert integration**: pipe flagged prefixes into PagerDuty/Teams with the LLM explanation as context

## Data Source

[RouteViews Archive](http://archive.routeviews.org/bgpdata/): publicly available MRT dumps of BGP routing tables and updates from multiple vantage points. No authentication required.
