# file-reads — agent instructions

- **Spec**: [layerfs-project#222](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/222) · campaign rules [layerfs-project#218](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/218).
- **Measures**: single Store CLI call time (no Sandbox/mount, Store on `docker` machine) for `FR1` (`file read` small), `FR2` (`file read` 100 MiB `big.txt` default window), `FR3` (`file stat`), `FR4` (`file list` 100-file folder, all pages) at 10k, plus `FR5` (`file glob '**/*'`, all pages) and `FR6` (`file grep <word>`, all pages) across 1k, 10k, and 100k trees (10 rows).
- **Budgets**: 15 s per call; 100k tree declares up to 300 s Store preparation budget.
- **Execution**:
  ```bash
  python3 fs-store-calls/file-reads/src/run.py --env <env.json> --date YYYY-MM-DD
  ```
- **Cleanup**: independent Store per row.
