# tiny-files-read — agent instructions

- **Spec**: [layerfs-project#219](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/219) · campaign rules [layerfs-project#218](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/218).
- **Measures**: Workspace speed (`Mount`, `Exec`, `Commit`, `Unmount` in ms) for T1 (stat all), T2 (read all), T3 (walk tree) across 1k, 10k, 100k tiny files (100 files/dir, file `i` = `(i * 37) mod 4,097` B), 9 rows total.
- **Budgets**: 15 s for 1k and 10k; 25 s (declared) for 100k; 100k Store preparation declares up to 300 s.
- **Execution**:
  ```bash
  python3 fs-workspace-one-shot/tiny-files-read/src/run.py --env <env.json> --date YYYY-MM-DD
  ```
- **Cleanup**: independent Store, Sandbox, and Workspace per row, released after each row.
