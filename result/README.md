# Benchmark reports

> Status: Current general guide.

Publish one clear report per result:

```text
result/YYYY-MM-DD/benchmark/full-layerfs-commit/report.md
```

Use the completion date and full LayerFS product SHA. Include the outcome,
configuration, results, main observations, limitations and cleanup status.
Group tables cell by cell, with all machine/database configurations together.
List the baseline machine first.
Keep timing columns clearly named and diagnostic results labeled INELIGIBLE.

Keep logs, receipts, manifests, CSV/JSON exports and source copies local under
the benchmark's ignored working-results directory. Do not commit them here.

## Where runs are listed

The [root README](../README.md) shows each benchmark's latest run, and each
benchmark's README lists all its runs under **Past runs**. Both tables are
generated from the report folders here: after publishing a report, run
`python3 tools/readme_index.py`. A report's first bold sentence is its
outcome in those tables; a report that is superseded says so there.

## Earlier reports

Reports published before 2026-12-02 are archived, unchanged, in
`.archive/2026-12-02/result/`.
