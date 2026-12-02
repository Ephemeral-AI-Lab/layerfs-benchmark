# deltas — agent instructions

- **Spec**: [layerfs-project#221](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/221) · campaign rules [layerfs-project#218](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/218).
- **Measures**: Store bytes (nothing timed) for `M03` (overwrite in place), `M04` (write temp + `mv`), `M05` (write new + `rm` old), `M06` (64 MiB random file in-place edits via Workspace), and `M08` (33,542,144 B SQLite DB 10× 1% updates + `VACUUM` via Workspace), 5 rows total.
- **Pre-check**: runs M03 once via `file` route and once via `workspace` route before the measured rows; if `Σ new_stored_bytes` differs by > 1%, M03–M05 switch to the `workspace` route.
- **Execution**:
  ```bash
  python3 fs-storage/deltas/src/run.py --env <env.json> --date YYYY-MM-DD
  ```
- **Cleanup**: independent Store (and Sandbox for Workspace rows) per row.
