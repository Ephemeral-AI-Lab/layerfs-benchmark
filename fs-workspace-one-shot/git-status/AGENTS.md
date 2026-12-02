# git-status — agent instructions

- **Spec**: [layerfs-project#219](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/219) · campaign rules [layerfs-project#218](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/218).
- **Measures**: Workspace speed (`Mount`, `Exec`, `Commit`, `Unmount` in ms) for `T7` (`git status --porcelain`) on committed Git checkouts of the 1k, 10k, and 100k tiny-file trees (3 rows).
- **Budgets**: 15 s for 1k/10k; 25 s (declared) for 100k; 100k Store preparation declares up to 300 s.
- **Execution**:
  ```bash
  python3 fs-workspace-one-shot/git-status/src/run.py --env <env.json> --date YYYY-MM-DD
  ```
- **Cleanup**: independent Store, Sandbox, and Workspace per row.
