# branch-count — agent instructions

- **Spec**: [layerfs-project#220](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/220) · campaign rules [layerfs-project#218](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/218).
- **Measures**: Workspace speed (`Mount`, `Exec`, `Commit`, `Unmount` in ms) for `B2` (Commit on `b1`) and `B4` (Mount `b1`) across `N = 1, 100, 1,000` Branches forked from `main`, one Commit each (6 rows).
- **Budgets**: 15 s per measured row; `N = 1,000` declares up to 300 s Store preparation budget.
- **Execution**:
  ```bash
  python3 fs-workspace-lifecycle/branch-count/src/run.py --env <env.json> --date YYYY-MM-DD
  ```
- **Cleanup**: independent Store, Sandbox, and Workspace per row.
