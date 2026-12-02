# large-file-edit — agent instructions

- **Spec**: [layerfs-project#219](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/219) · campaign rules [layerfs-project#218](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/218).
- **Measures**: Workspace speed (`Mount`, `Exec`, `Commit`, `Unmount` in ms) for E1–E5 across `1 MiB` (1,048,576 B) and `100 MiB` (104,857,600 B) random files (`big` + 4 KiB `patch`), 10 rows total.
- **No correctness checks**: any nonzero CLI exit or Exec `exit_code` marks the row failed with no times.
- **Budgets**: 15 s per row; 25 s default preparation budget per Store (100 MiB `project init` + `store move` declares up to 120 s if needed).
- **Execution**:
  ```bash
  python3 fs-workspace-one-shot/large-file-edit/src/run.py --env <env.json> --date YYYY-MM-DD
  ```
- **Cleanup**: every row creates and removes its own Store, Sandbox, and Workspace; report must end with `COMPLETE` or enumerate leftovers under `INCOMPLETE`.
