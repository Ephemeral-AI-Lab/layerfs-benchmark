# compact — agent instructions

- **Spec**: [layerfs-project#221](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/221) · campaign rules [layerfs-project#218](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/218).
- **Measures**: Store bytes reclaimed by `store compact <s> --detail` after removing Branches (`R1`: 20 Branches × 5 Commits, remove 15; `R2`: 100 Branches × 5 Commits, remove 90), host `file` route, 2 rows total.
- **Execution**:
  ```bash
  python3 fs-storage/compact/src/run.py --env <env.json> --date YYYY-MM-DD
  ```
- **Cleanup**: independent Store per row.
