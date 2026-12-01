# layerfs-benchmark

Benchmarks for [LayerFS](https://github.com/Ephemeral-AI-Lab/layerfs) 2.0.
Read [AGENTS.md](AGENTS.md) before running any of them.

**Starting from scratch** (2026-12-02). Everything that existed before is
archived, unchanged, in `.archive/2026-12-02/`. This repository now holds one
image, one empty folder per suite, and the index script. Each suite is written
new from its batch issue; the campaign, its rules and its image are in
[#29](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/29).

| Batch | Issue | Suites |
| --- | --- | --- |
| 2: Workspace correctness and operations | [#24](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/24) | pjdfstest, fsx, fsstress, smallfile, mdtest, fio, ws-ops |
| 3: Workspace scale and lifecycle | [#26](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/26) | ws-scale, ws-lifecycle, ws-agent |
| 4: Store bytes | [#27](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/27) | fs-storage-micro, fs-storage-history, store-reclaim |
| later: file calls | [#28](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/28) | file-ops |

Each benchmark belongs to one **group** (`workspace`, `storage` or
`file-calls`) and lists what it **measures**: `correctness` (PASS/FAIL),
`speed` (operation times), `storage` (bytes stored) or `recovery`. Speed
timings are diagnostic unless a report says otherwise.

<!-- index:begin -->
## Workspace

A mounted Workspace: correctness, file operations, Mount, Exec and Commit.

| Benchmark | Measures | What it checks | Latest run |
| --- | --- | --- | --- |
| [fio](fio/) | speed | sequential and random file I/O | none yet |
| [fsstress](fsstress/) | correctness | random concurrent file operations | none yet |
| [fsx](fsx/) | correctness | random file reads, writes and truncates checked by fsx | none yet |
| [mdtest](mdtest/) | speed | create, stat and remove 512 empty files or directories | none yet |
| [pjdfstest](pjdfstest/) | correctness | POSIX file semantics through a Workspace, non-root subset | none yet |
| [smallfile](smallfile/) | speed | two-worker small-file create, read, stat, rename and delete | none yet |
| [ws-agent](ws-agent/) | speed | one agent task on a real repository in a Workspace | none yet |
| [ws-lifecycle](ws-lifecycle/) | speed, correctness | repeated and concurrent Workspaces | none yet |
| [ws-ops](ws-ops/) | speed, storage | small edits on large files, many tiny files, renames and deletes | none yet |
| [ws-scale](ws-scale/) | speed | Mount and Commit as history and Branch count grow | none yet |

## Storage

Store bytes: deduplication, compression, history shape and reclamation.

| Benchmark | Measures | What it checks | Latest run |
| --- | --- | --- | --- |
| [fs-storage-history](fs-storage-history/) | storage | Store bytes by history shape on the generated tree | none yet |
| [fs-storage-micro](fs-storage-micro/) | storage | Store bytes for one storage technique per case | none yet |
| [store-reclaim](store-reclaim/) | storage, speed | bytes won back by store compact | none yet |

## File calls

Store calls with no Sandbox or mount: file, commit and branch.

| Benchmark | Measures | What it checks | Latest run |
| --- | --- | --- | --- |
| [file-ops](file-ops/) | speed | Store calls with no Sandbox or mount, at scale | none yet |
<!-- index:end -->

## Layout

| Path | What it is |
| --- | --- |
| `<suite>/` | one suite: README, then `AGENTS.md`, `src/` and `tests/` once written |
| [shared/](shared/) | the runner every suite uses (not written yet) |
| [image/](image/) | the one Sandbox image, `layerfs-bench:v2`; build it from this repository's remote (see its Dockerfile) |
| [tools/](tools/) | the index script and repository checks |
| [result/](result/README.md) | published reports, `result/<date>/<suite>/<full LayerFS commit>/report.md`, and the rules for them |
| `.archive/` | everything before 2026-12-02; frozen, not a starting point |

The index above is generated. After publishing a report, run
`python3 tools/readme_index.py`; `--check` reports stale tables.
