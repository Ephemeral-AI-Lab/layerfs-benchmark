# file-writes — agent instructions

- **Spec**: [layerfs-project#222](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/222) · campaign rules [layerfs-project#218](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/218).
- **Measures**: single Store CLI write call time (no Sandbox/mount, Store on `docker` machine, writing on `lane`) for `FW1–FW10` on the 10k tree + 100 MiB `big.txt` + 1,000-file `bulk/` folder (10 rows).
- **Budgets**: 15 s per call; up to 120 s host Store preparation budget before `store move s docker`.
- **Execution**:
  ```bash
  python3 fs-store-calls/file-writes/src/run.py --env <env.json> --date YYYY-MM-DD
  ```
- **Cleanup**: independent Store per row.
