# tiny-files-write — agent instructions

- **Spec**: [layerfs-project#219](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/219) · campaign rules [layerfs-project#218](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/218).
- **Measures**: Workspace speed (`Mount`, `Exec`, `Commit`, `Unmount` in ms) for T4 (change 10 files × 1k/10k/100k), T5 (create tree file by file in empty Workspace × 1k/10k), T6 (delete all files × 1k/10k/100k), 8 rows total.
- **Budgets**: 15 s default; 25 s (declared) for T5 10k and all 100k rows; 100k Store preparation declares up to 300 s.
- **Execution**:
  ```bash
  python3 fs-workspace-one-shot/tiny-files-write/src/run.py --env <env.json> --date YYYY-MM-DD
  ```
- **Cleanup**: independent Store, Sandbox, and Workspace per row.
