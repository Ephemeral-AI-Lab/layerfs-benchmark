# concurrent-commits — agent instructions

- **Spec**: [layerfs-project#220](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/220) · campaign rules [layerfs-project#218](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/218).
- **Measures**: Commit time when `K` Workspaces on `K` Branches commit simultaneously (`W3 × K = 2, 4, 8`), plus `One Commit alone` baseline (3 rows).
- **Budgets**: 15 s per row; 60 s Store preparation budget.
- **Execution**:
  ```bash
  python3 fs-workspace-lifecycle/concurrent-commits/src/run.py --env <env.json> --date YYYY-MM-DD
  ```
- **Cleanup**: independent Store and Sandbox per row; all `K` Workspaces unmounted and removed cleanly.
