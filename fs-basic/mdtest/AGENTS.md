# mdtest — agent instructions

- **Spec**: [layerfs-project#223](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/223) · campaign rules [layerfs-project#218](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/218).
- **Measures**: Workspace speed (`Mount`, `Exec`, `Commit`, `Unmount` in ms) plus mdtest creation/stat/removal `ops/s` for `M01` (512 files, `-F`) and `M02` (512 directories, `-D`), 2 rows total.
- **Tool**: unmodified `mdtest` (`hpc/ior` `8e109900e24d45f1cd1184f108458f5fa9b4692c`) under `/opt/layerfs-bench/bin/mdtest` inside `layerfs-bench:v2`.
- **Execution**:
  ```bash
  python3 fs-basic/mdtest/src/run.py --env <env.json> --date YYYY-MM-DD
  ```
- **Cleanup**: independent Store, Sandbox, and Workspace per row.
