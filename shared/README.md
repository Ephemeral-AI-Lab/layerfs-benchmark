# shared

The single runner every suite in the LayerFS 2.0 benchmark campaign uses
([layerfs-project#218](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/218)).
Written from scratch on the 2.0 public CLI contract with zero retries, strict
owned-resource cleanup auditing, and template-faithful Markdown reporting.

## Modules (`src/`)

- `cli.py`: public `layerfs` CLI wrapper (absolute path, argument arrays, JSON
  parsing, cursor pagination, dual CLI + Exec `exit_code` checks, host load &
  free disk probe).
- `resources.py`: per-row owned resource tracker (`workspaces`, `sandboxes`,
  `stores`) and reverse-order cleanup auditor (`COMPLETE` / `INCOMPLETE`).
- `generators.py`: deterministic (`seed = 1`) dataset and starting-state
  builders (`openssl enc -aes-128-ctr` large files, tiny-file trees, shared
  pseudo-source tree and seeded 5-op edit generator, host-side Store prep).
- `runner.py`: all five execution row shapes (one-shot Workspace speed,
  repeated cycles, concurrent commits, single Store call, untimed Store bytes
  probe).
- `report.py`: `#218` size-growth classifier (`>2×` and `>5 ms`) and report
  renderers for `workspace-speed.md`, `call-speed.md`, and `storage.md`.

## Environment file (`--env <env.json>`)

Every suite accepts `--env <env.json>` with the pinned LayerFS build, bundle,
and `layerfs-bench:v2` image metadata:

```json
{
  "cli_path": "/abs/path/to/layerfs",
  "layerfs_root": "/abs/path/to/private-layerfs-root",
  "bundle_dir": "/abs/path/to/bundle/linux-x86_64",
  "bench_data_dir": "/abs/path/to/exported-bench-data",
  "layerfs_commit": "<40-char LayerFS commit>",
  "cli_sha256": "<64-char sha256>",
  "daemon_sha256": "<64-char sha256>",
  "bundle_sha256": "<64-char bundle hash>",
  "build_profile": "release",
  "image_tag": "layerfs-bench:v2",
  "image_id": "sha256:<image id>",
  "benchmark_commit": "<recipe commit>",
  "runner_commit": "<runner commit>",
  "machine": "docker",
  "machine_spec": "built-in `docker`, 8 CPUs / 8 GB",
  "store_spec": "SQLite, `normal` profile, on the `docker` machine",
  "host_arch": "x86_64"
}
```

## Tests (`tests/`)

Run unit tests with:

```bash
python3 -m unittest discover -s shared/tests -p 'test_*.py' -v
```
