# Benchmark reports

> Status: Current general guide.

Publish one clear report per result:

```text
result/YYYY-MM-DD/benchmark/full-layerfs-commit/report.md
```

Use the completion date and full LayerFS product SHA. Start from the template
for the suite's kind and keep its sections and columns:

| Template | Suites |
| --- | --- |
| [workspace-speed.md](templates/workspace-speed.md) | fs-workspace-one-shot, fs-workspace-lifecycle, fs-basic: Mount, Exec, Commit and Unmount in ms |
| [call-speed.md](templates/call-speed.md) | fs-store-calls: one CLI call's time |
| [storage.md](templates/storage.md) | fs-storage: Store bytes, nothing timed |

Every report opens with a bold outcome sentence (the index shows it), then the
run identity, results, observations, failed and unrun rows, limitations and
cleanup. Speed reports state once that every time is a diagnostic with caches
not controlled (INELIGIBLE); there are no per-row cache or eligibility columns.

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
