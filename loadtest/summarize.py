"""Builds a Markdown table from Locust's *_stats.csv files (throughput, p50, p95, error rate)."""

import csv
import sys
from pathlib import Path

folder = Path(sys.argv[1] if len(sys.argv) > 1 else "results")
lines = ["| Run | Endpoint | Requests | RPS | Median ms | p95 ms | Error rate |",
         "|---|---|---:|---:|---:|---:|---:|"]
for path in sorted(folder.glob("*_stats.csv")):
    run = path.name.removesuffix("_stats.csv")
    with path.open() as handle:
        for row in csv.DictReader(handle):
            if row["Name"] == "setup":
                continue
            requests = int(row["Request Count"])
            failures = int(row["Failure Count"])
            lines.append(f"| {run} | {row['Name']} | {requests} | {float(row['Requests/s']):.1f} | "
                         f"{row['50%']} | {row['95%']} | {100 * failures / requests if requests else 0:.2f} % |")
table = "\n".join(lines)
(folder / "summary.md").write_text(table + "\n")
print(table)
