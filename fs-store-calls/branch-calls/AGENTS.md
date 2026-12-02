# branch-calls — agent instructions

- **Spec**: [layerfs-project#222](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/222) · campaign rules [layerfs-project#218](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/218).
- **Measures**: single Store CLI call time (Store on `docker` machine, no Sandbox/mount) for `B1` (`branch fork`), `B3` (`branch publish`), `B5` (`branch list`, all pages), `B6` (`branch remove`), `B7` (`branch get`) across `N = 1, 100, 1,000` Branches (15 rows).
- **Budgets**: 15 s per call; `N = 1,000` declares up to 300 s Store preparation budget.
- **Execution**:
  ```bash
  python3 fs-store-calls/branch-calls/src/run.py --env <env.json> --date YYYY-MM-DD
  ```
- **Cleanup**: independent Store per row.
