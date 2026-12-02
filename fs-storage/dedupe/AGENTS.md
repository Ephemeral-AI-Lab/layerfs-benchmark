# dedupe — agent instructions

- **Spec**: [layerfs-project#221](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/221) · campaign rules [layerfs-project#218](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/218).
- **Measures**: Store bytes (nothing timed) for `M02` (`workspace` route: 50,000,000 B tree copied 10× via `cp -r`) and `M09` (`init` route: S1 `node_modules` as 10 projects in 1 Store vs 1 project alone), 3 rows total.
- **Probe**: `store get <s> --with stats` and `commit list <s>/<p> lane --detail`; never use the Store's own `dedupe` field.
- **Execution**:
  ```bash
  python3 fs-storage/dedupe/src/run.py --env <env.json> --date YYYY-MM-DD
  ```
- **Cleanup**: independent Store (and Sandbox for M02) per row.
