# compression — agent instructions

- **Spec**: [layerfs-project#221](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/221) · campaign rules [layerfs-project#218](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/218).
- **Measures**: Store bytes (nothing timed, host `file` route) for `M01` (one `apply` writing 10,000 files of 0–4,096 B in 100 dirs), `M07` (3× 64 MiB `file write`: random, zeros, generated text), and `M10` (7× ~32 MiB `file write`: click `.py`, s1 minified JS, s1 JSON, JSONL logs, SQLite DB, zip, random), 3 rows total.
- **Execution**:
  ```bash
  python3 fs-storage/compression/src/run.py --env <env.json> --date YYYY-MM-DD
  ```
- **Cleanup**: independent Store per row.
