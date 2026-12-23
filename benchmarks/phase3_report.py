"""Summarize the full 2 h logs and paired benchmarks. Reject incomplete measurements."""

import csv
import itertools
import json
from pathlib import Path
from statistics import mean, median, stdev, variance

data = Path("benchmarks/phase3")
summary = {}


def records(file):
    return [json.loads(i) for i in (data / file).read_text().splitlines()]


def table(file):
    with (data / file).open() as f:
        return list(csv.DictReader(f))


def soak(file):
    first, *series, last = records(file)
    assert first["start"] and last["complete"] and last["elapsed"] >= 7200
    assert last["records"] == series[-1]["records"]
    assert last["rejections"] == series[-1]["rejections"]
    assert not any(r["errors"] for r in [*series, last])
    assert all(
        a["records"] < b["records"] and a["elapsed"] < b["elapsed"]
        for a, b in itertools.pairwise(series)
    )
    intervals = [r["interval"] for r in series]
    rss = [first["rss"]] + [r["rss"] for r in series]
    elapsed = last["elapsed"]
    regular = [r for r in series if r["interval"] >= 9]
    return {
        "start": first["utc"],
        "end": last["utc"],
        "seconds": elapsed,
        "records": last["records"],
        "expected_rejections": last["rejections"],
        "unexpected_errors": last["errors"],
        "records_per_s": round(last["records"] / elapsed),
        "cpu_pct": round(
            sum(t * r["cpu_pct"] for t, r in zip(intervals, series)) / sum(intervals), 2
        ),
        "samples": len(series),
        "longest_interval_s": max(intervals),
        "first_minute_rss_median": median(rss[1:7]),
        "last_minute_rss_median": median(rss[-6:]),
        "rss_start": rss[0],
        "rss_low": min(rss),
        "rss_high": max(rss),
        "rss_end": rss[-1],
        "peak_working_set": max(r["peak_bytes"] for r in series),
        "handles": [
            min(r["handles"] for r in series),
            max(r["handles"] for r in series),
        ],
        "threads": [
            min(r["threads"] for r in series),
            max(r["threads"] for r in series),
        ],
        "batch_latency_ns_median_of_percentiles": [
            median(r["batch_ns"][i] for r in regular) for i in range(3)
        ],
        "first_10m_rate": round(sum(r["records_s"] for r in regular[:60]) / 60),
        "last_10m_rate": round(sum(r["records_s"] for r in regular[-60:]) / 60),
    }


def paired(folder):
    entries = table(folder + "throughput.csv")
    results = []
    for case in ["flat", "nested"]:
        for version in ["before", "after"]:
            group = [
                r
                for r in entries
                if r["case"] == case and r["version"] == version and r["pinned"] == "1"
            ]
            assert len(group) == 9
            rates = [int(r["records_s"]) for r in group]
            columns = {
                k: median(float(r[k]) for r in group)
                for k in [
                    "records_s",
                    "MB_s",
                    "cpu_pct",
                    "mean_ns",
                    "p50_ns",
                    "p95_ns",
                    "p99_ns",
                    "rss_B",
                ]
            }
            results.append(
                dict(
                    case=case,
                    version=version,
                    cv_pct=round(100 * stdev(rates) / mean(rates), 2),
                    variance=round(variance(rates)),
                    **columns,
                )
            )
    return results


def cli(file):
    rows = records(file)
    out = {}
    for tag in sorted({row["version"] for row in rows}):
        group = [r for r in rows if r["version"] == tag]
        assert len(group) == 38
        out[tag] = {
            k: median(r[k] for r in group if k in r)
            for k in ["startup_ns", "records_s", "peak_bytes", "cpu_pct"]
        }
    return out


summary["phase2"] = soak("soak.jsonl")
summary["rc2"] = soak("soak-rc2.jsonl")
summary["concurrent"] = paired("")
summary["repeat"] = paired("repeat/")
summary["cli"] = {
    name: cli(name) for name in ["cli.jsonl", "thin.jsonl", "repeat/cli.jsonl"]
}
runtime = table("runtime.csv")
summary["runtime"] = {
    f"{workers}x{size}": round(
        median(
            int(r["records"]) * 1e9 / int(r["elapsed_ns"])
            for r in runtime
            if r["workers"] == str(workers) and r["batch"] == str(size)
        )
    )
    for size in [128, 2048]
    for workers in [1, 2, 4, 8]
}
(data / "summary.json").write_text(
    json.dumps(summary, indent=2) + "\n", encoding="utf8"
)
print(json.dumps(summary, indent=2))
