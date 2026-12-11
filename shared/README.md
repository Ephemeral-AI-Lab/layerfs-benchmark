# shared

The single runner every suite in the LayerFS 2.0 benchmark campaign uses
([layerfs-project#218](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/218),
[layerfs-project#228](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/228)).
Written from scratch on the 2.0 public CLI contract with zero retries, strict
owned-resource cleanup auditing, pluggable SQLite/PostgreSQL Store backends,
and template-faithful Markdown reporting.

## Modules (`src/`)

- `cli.py`: public `layerfs` CLI wrapper (absolute path, argument arrays, JSON
  parsing, cursor pagination, dual CLI + Exec `exit_code` checks, host load &
  free disk probe).
- `store.py`: unified Store backend interface (`StoreBackend`) with
  `SqliteStoreBackend` (default) and `PostgresStoreBackend` (`#228`: per-row
  `CREATE DATABASE` / `store connect --user --password-stdin --synchronous-commit local`
  / `store attach --machine` / `store disconnect` + `DROP DATABASE` /
  `pg_database_size`), plus the shared `--store sqlite|postgresql` CLI helper.
- `resources.py`: per-row owned resource tracker (`workspaces`, `sandboxes`,
  `stores`, `databases`) and reverse-order cleanup auditor (`COMPLETE` /
  `INCOMPLETE`).
- `generators.py`: deterministic (`seed = 1`) dataset and starting-state
  builders (`openssl enc -aes-128-ctr` large files, tiny-file trees, shared
  pseudo-source tree and seeded 5-op edit generator, host-side Store prep).
- `runner.py`: all five execution row shapes (one-shot Workspace speed,
  repeated cycles, concurrent commits, single Store call, untimed Store bytes
  probe).
- `report.py`: `#218` size-growth classifier (`>2×` and `>5 ms`) and report
  renderers for `workspace-speed.md`, `call-speed.md`, and `storage.md`
  (writing SQLite reports to `result/<date>/<suite>/<sha>/report.md` and
  PostgreSQL reports to `result/<date>/<suite>/<sha>/postgresql/report.md`).

## Store backend (`--store`)

Every suite accepts `--store sqlite|postgresql` (default: `sqlite`).
- `--store sqlite` (or omitted): creates local SQLite Stores (`normal` profile),
  moves them onto the `docker` machine when needed, and ignores any `postgresql`
  block in `env.json`.
- `--store postgresql`: creates one database per row in the pinned `postgres:17`
  Docker container, connects it with `synchronous_commit=local` over
  `postgresql://127.0.0.1:<port>/<db>`, attaches it to the `docker` machine,
  measures `fs-storage` Store bytes via `pg_database_size`, and disconnects +
  drops the database on cleanup.

## Environment file (`--env <env.json>`)

Every suite accepts `--env <env.json>` with the pinned LayerFS build and
`layerfs-bench:v2` image metadata. `cli_path` is the `bin/layerfs` of a LayerFS
build folder: the CLI runs that folder's daemon and its sealed bundle
`bundle/linux-<arch>/`, so nothing else names them. `caller` is every call's
`LAYERFS_CALLER` (LayerFS refuses a call without one; when it is left out, the
environment's own `LAYERFS_CALLER` is used). For `--store postgresql`, include the
optional `postgresql` block (ignored during SQLite runs):

```json
{
  "cli_path": "/abs/path/to/build/bin/layerfs",
  "caller": "<who runs it, e.g. claude_code_<session id>>",
  "layerfs_root": "/abs/path/to/private-layerfs-root",
  "bench_data_dir": "/abs/path/to/exported-bench-data",
  "layerfs_commit": "<40-char LayerFS commit>",
  "cli_sha256": "<64-char sha256>",
  "daemon_sha256": "<64-char sha256>",
  "bundle_sha256": "<bundle hash from build/bundle/linux-<arch>/bundle.json>",
  "build_profile": "release",
  "image_tag": "layerfs-bench:v2",
  "image_id": "sha256:<image id>",
  "benchmark_commit": "<recipe commit>",
  "runner_commit": "<runner commit>",
  "machine": "docker",
  "machine_spec": "built-in `docker`, 8 CPUs / 8 GB",
  "store_spec": "SQLite, `normal` profile, on the `docker` machine",
  "host_arch": "x86_64",
  "postgresql": {
    "container": "layerfs-bench-pg",
    "host": "127.0.0.1",
    "port": 54329,
    "user": "layerfs_bench",
    "admin_user": "postgres",
    "password_file": "/abs/path/to/pg-password",
    "image_tag": "postgres:17.x",
    "image_digest": "sha256:<image digest>",
    "server_version": "17.x",
    "cpus": "4",
    "memory": "4g",
    "synchronous_commit": "local"
  }
}
```

The PostgreSQL role password is read from `postgresql.password_file` and passed
only to `layerfs store connect --password-stdin`; it is never printed or written
into reports or local evidence files.

## Tests (`tests/`)

Run unit tests with:

```bash
python3 -m unittest discover -s shared/tests -p 'test_*.py' -v
```
