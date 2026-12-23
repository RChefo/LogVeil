"""Summarize medians over separate process runs. Do not pool observed latencies."""

import csv
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean, median, stdev, variance

base = Path("benchmarks/phase2")
summary = []
for name in ("diagnostic", "throughput"):
    groups = defaultdict(list)
    with (base / (name + ".csv")).open(newline="") as fp:
        for row in csv.DictReader(fp):
            groups[
                tuple(row[k] for k in ("version", "case", "workers", "warm", "pinned"))
            ].append(row)
    for ident, rows in groups.items():
        values = [int(row["records_s"]) for row in rows]
        stats = dict(zip(("version", "case", "workers", "warm", "pinned"), ident))
        stats.update(
            n=len(rows),
            median=median(values),
            low=min(values),
            high=max(values),
            mean=round(mean(values), 1),
            sample_variance=round(variance(values), 1),
            cv=round(100 * stdev(values) / mean(values), 2),
        )
        for key in [
            "MB_s",
            "cpu_pct",
            "rss_B",
            "mean_ns",
            "p50_ns",
            "p95_ns",
            "p99_ns",
        ]:
            stats[key] = median(float(r[key]) for r in rows)
        summary.append(stats)
with (base / "summary.csv").open("w", newline="") as fp:
    writer = csv.DictWriter(fp, fieldnames=list(summary[0]))
    writer.writeheader()
    writer.writerows(summary)
samples = [
    json.loads(line) for line in (base / "stability.jsonl").read_text().splitlines()
]
rss = [entry["rss_B"] for entry in samples]
print("First, low, high, final RSS (bytes)", rss[0], min(rss), max(rss), rss[-1])
