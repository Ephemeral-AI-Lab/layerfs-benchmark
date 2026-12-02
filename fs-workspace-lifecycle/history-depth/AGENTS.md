# history-depth — agent instructions

- **Spec**: [layerfs-project#220](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/220) · campaign rules [layerfs-project#218](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/218).
- **Measures**: Workspace speed (`Mount`, `Exec`, `Commit`, `Unmount` in ms) for `H1` (next Commit of 5 ops) and `H2` (Mount head) across history depth `D = 10, 100, 1,000` on `lane` (6 rows).
- **Starting state**: `#221` 10,000-file generated pseudo-source tree plus `D` seeded 5-op Commits on host Store before `store move s docker`. `D = 1,000` declares up to 300 s preparation budget.
- **Budgets**: 15 s per measured row.
- **Execution**:
  ```bash
  python3 fs-workspace-lifecycle/history-depth/src/run.py --env <env.json> --date YYYY-MM-DD
  ```
- **Cleanup**: independent Store, Sandbox, and Workspace per row.
