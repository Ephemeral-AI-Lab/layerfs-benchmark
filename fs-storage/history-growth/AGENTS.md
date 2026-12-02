# history-growth — agent instructions

- **Spec**: [layerfs-project#221](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/221) · campaign rules [layerfs-project#218](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/218).
- **Measures**: Store bytes (nothing timed, host `file` route) on the `#221` 10,000-file pseudo-source tree for `H01` (100 Commits on `lane`), `H02` (20 Branches × 5 Commits), and `H03` (20 Branches × 1 identical Commit), 3 rows total.
- **Execution**:
  ```bash
  python3 fs-storage/history-growth/src/run.py --env <env.json> --date YYYY-MM-DD
  ```
- **Cleanup**: independent Store per row.
