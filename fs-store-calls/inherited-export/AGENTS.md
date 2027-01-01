# inherited-export — agent instructions

- **Spec**: [layerfs-project#407](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/407) · parent [layerfs-project#483](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/483).
- **Measures**: public CLI `project export --branch <origin|child> --at <T> --path /timeline` wall time, CPU time, peak RSS, `store.sqlite` byte delta, and byte-identical SHA-256 across child depths `1, 10, 100, 1,000` (10 alternating pairs per depth, 80 exports), plus the `uncle` sibling negative control (must exit 125 `NotFound` without creating the destination path).
- **Public CLI only**: no SDK imports, private worker calls, or direct Store SQL.
- **Execution**:
  ```bash
  python3 fs-store-calls/inherited-export/src/run.py --cli <abs-layerfs> --layerfs-commit <full-sha> --date YYYY-MM-DD
  ```
- **Cleanup**: each depth uses an isolated throwaway `LAYERFS_ROOT` removed at finish.
