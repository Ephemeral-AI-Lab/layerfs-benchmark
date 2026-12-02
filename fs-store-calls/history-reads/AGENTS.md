# history-reads — agent instructions

- **Spec**: [layerfs-project#222](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/222) · campaign rules [layerfs-project#218](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/218).
- **Measures**: single Store CLI call time (no Sandbox/mount, Store on `docker` machine) for `H3–H8 × D = 10, 100, 1,000` (18 rows), summing all pages for cursor-paged calls (`H3`, `H4`, `H5`).
- **Budgets**: 15 s per measured call; `D = 1,000` declares up to 300 s preparation budget.
- **Execution**:
  ```bash
  python3 fs-store-calls/history-reads/src/run.py --env <env.json> --date YYYY-MM-DD
  ```
- **Cleanup**: independent Store per row.
