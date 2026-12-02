# smallfile — agent instructions

- **Spec**: [layerfs-project#223](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/223) · campaign rules [layerfs-project#218](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/218).
- **Measures**: Workspace speed (`Mount`, `Exec`, `Commit`, `Unmount` in ms) plus smallfile `files/s` for `L01` (`create`), `L02` (`read`), `L03` (`stat`), `L04` (`rename`), `L05` (`delete`), 5 rows total.
- **Tool**: unmodified `smallfile` (`aa2519de5bf0b3b383db2c31eacbf8ac4328e19c`) under `/opt/layerfs-bench/smallfile/smallfile_cli.py` inside `layerfs-bench:v2`.
- **Execution**:
  ```bash
  python3 fs-basic/smallfile/src/run.py --env <env.json> --date YYYY-MM-DD
  ```
- **Cleanup**: independent Store, Sandbox, and Workspace per row.
