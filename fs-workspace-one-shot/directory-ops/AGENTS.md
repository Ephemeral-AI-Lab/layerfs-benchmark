# directory-ops — agent instructions

- **Spec**: [layerfs-project#219](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/219) · campaign rules [layerfs-project#218](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/218).
- **Measures**: Workspace speed (`Mount`, `Exec`, `Commit`, `Unmount` in ms) for `N1` (`mv tree tree2`), `N2` (`rm -rf tree` on committed 10,000-file `tree`), and `N3` (`mkdir -p` 50 levels + 4 KiB leaf file in empty Workspace), 3 rows total.
- **Budgets**: 15 s per row; 60 s Store preparation budget for N1/N2 10k `tree`.
- **Execution**:
  ```bash
  python3 fs-workspace-one-shot/directory-ops/src/run.py --env <env.json> --date YYYY-MM-DD
  ```
- **Cleanup**: independent Store, Sandbox, and Workspace per row.
