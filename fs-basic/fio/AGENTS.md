# fio — agent instructions

- **Spec**: [layerfs-project#223](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/223) · campaign rules [layerfs-project#218](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/218).
- **Measures**: Workspace speed (`Mount`, `Exec`, `Commit`, `Unmount` in ms) plus fio `MiB/s` and `IOPS` for `F01` (`write`, `1M`, `64M`), `F02` (`read`, `1M`, `64M`), `F03` (`randwrite`, `4k`, `8M`), `F04` (`randread`, `4k`, `8M`), 4 rows total.
- **Tool**: unmodified `fio 3.40` (`ff930c4653ae3952d6b09ab3ec89671aeabf2cbe`) under `/opt/layerfs-bench/bin/fio` inside `layerfs-bench:v2`.
- **Execution**:
  ```bash
  python3 fs-basic/fio/src/run.py --env <env.json> --date YYYY-MM-DD
  ```
- **Cleanup**: independent Store, Sandbox, and Workspace per row.
