# repeat-cycles — agent instructions

- **Spec**: [layerfs-project#220](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/220) · campaign rules [layerfs-project#218](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/218).
- **Measures**: per-cycle phase times over 20 cycles for `W1` (one Workspace per call: mount, edit, commit, unmount; 25 s declared budget) and `W2` (one Workspace kept open: 20× exec + commit; 15 s budget), 2 rows total.
- **Execution**:
  ```bash
  python3 fs-workspace-lifecycle/repeat-cycles/src/run.py --env <env.json> --date YYYY-MM-DD
  ```
- **Cleanup**: independent Store and Sandbox per row.
