# layerfs-benchmark

Benchmarks for [LayerFS](https://github.com/Ephemeral-AI-Lab/layerfs) 2.0.
Read [AGENTS.md](AGENTS.md) before running any of them.

**Starting from scratch** (2026-12-02). Everything that existed before is
archived, unchanged, in `.archive/2026-12-02/`. This repository now holds one
image, one empty folder per suite, and the index script. Each suite is written
new from its batch issue; the campaign, its rules and its image are in
[#29](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/29).

Suites are grouped into batches, one folder per batch (`batch-1/` …
`batch-5/`); the contents table below names each batch and links its suites.

Each benchmark belongs to one **group** (`workspace`, `storage` or
`file-calls`) and lists what it **measures**: `correctness` (PASS/FAIL),
`speed` (operation times), `storage` (bytes stored) or `recovery`. Speed
timings are diagnostic unless a report says otherwise.

<!-- index:begin -->
## Contents

| Batch | Name | What it covers | Spec | Suites |
| --- | --- | --- | --- | --- |
| [batch-1](#batch-1--fs-basic) | fs-basic | Standard filesystem tools through a mounted Workspace: POSIX correctness (pjdfstest, fsx, fsstress) and small-file, metadata and I/O speed (smallfile, mdtest, fio). | [#24](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/24) | [fio](batch-1/fio/), [fsstress](batch-1/fsstress/), [fsx](batch-1/fsx/), [mdtest](batch-1/mdtest/), [pjdfstest](batch-1/pjdfstest/), [smallfile](batch-1/smallfile/) |
| [batch-2](#batch-2--workspace-file) | workspace-file | Exec and Commit time for file operations through a Workspace (small edits on large files, many tiny files, renames, deletes), and Mount and Unmount by tree size. | [#24](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/24) | [ws-ops](batch-2/ws-ops/) |
| [batch-3](#batch-3--workspace-scale) | workspace-scale | Mount and Commit as history and Branch count grow, repeated and concurrent Workspaces, and one agent episode. | [#26](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/26) | [ws-agent](batch-3/ws-agent/), [ws-lifecycle](batch-3/ws-lifecycle/), [ws-scale](batch-3/ws-scale/) |
| [batch-4](#batch-4--store-bytes) | store-bytes | Deduplication, compression, history shape and bytes won back by `store compact`. | [#27](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/27) | [fs-storage-history](batch-4/fs-storage-history/), [fs-storage-micro](batch-4/fs-storage-micro/), [store-reclaim](batch-4/store-reclaim/) |
| [batch-5](#batch-5--file-calls) | file-calls | Store calls with no Sandbox or mount (`file`, `commit`, `branch`) as history and Branch count grow. | [#28](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/28) | [file-ops](batch-5/file-ops/) |

## batch-1 — fs-basic

[batch-1/](batch-1/) · spec [#24](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/24)

| Benchmark | Group | Measures | What it checks | Latest run |
| --- | --- | --- | --- | --- |
| [fio](batch-1/fio/) | workspace | speed | sequential and random file I/O | none yet |
| [fsstress](batch-1/fsstress/) | workspace | correctness | random concurrent file operations | none yet |
| [fsx](batch-1/fsx/) | workspace | correctness | random file reads, writes and truncates checked by fsx | none yet |
| [mdtest](batch-1/mdtest/) | workspace | speed | create, stat and remove 512 empty files or directories | none yet |
| [pjdfstest](batch-1/pjdfstest/) | workspace | correctness | POSIX file semantics through a Workspace, non-root subset | none yet |
| [smallfile](batch-1/smallfile/) | workspace | speed | two-worker small-file create, read, stat, rename and delete | none yet |

## batch-2 — workspace-file

[batch-2/](batch-2/) · spec [#24](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/24)

| Benchmark | Group | Measures | What it checks | Latest run |
| --- | --- | --- | --- | --- |
| [ws-ops](batch-2/ws-ops/) | workspace | speed, storage | small edits on large files, many tiny files, renames and deletes | none yet |

## batch-3 — workspace-scale

[batch-3/](batch-3/) · spec [#26](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/26)

| Benchmark | Group | Measures | What it checks | Latest run |
| --- | --- | --- | --- | --- |
| [ws-agent](batch-3/ws-agent/) | workspace | speed | one agent task on a real repository in a Workspace | none yet |
| [ws-lifecycle](batch-3/ws-lifecycle/) | workspace | speed, correctness | repeated and concurrent Workspaces | none yet |
| [ws-scale](batch-3/ws-scale/) | workspace | speed | Mount and Commit as history and Branch count grow | none yet |

## batch-4 — store-bytes

[batch-4/](batch-4/) · spec [#27](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/27)

| Benchmark | Group | Measures | What it checks | Latest run |
| --- | --- | --- | --- | --- |
| [fs-storage-history](batch-4/fs-storage-history/) | storage | storage | Store bytes by history shape on the generated tree | none yet |
| [fs-storage-micro](batch-4/fs-storage-micro/) | storage | storage | Store bytes for one storage technique per case | none yet |
| [store-reclaim](batch-4/store-reclaim/) | storage | storage, speed | bytes won back by store compact | none yet |

## batch-5 — file-calls

[batch-5/](batch-5/) · spec [#28](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/28)

| Benchmark | Group | Measures | What it checks | Latest run |
| --- | --- | --- | --- | --- |
| [file-ops](batch-5/file-ops/) | file-calls | speed | Store calls with no Sandbox or mount, at scale | none yet |
<!-- index:end -->

## Layout

| Path | What it is |
| --- | --- |
| `batch-1/` … `batch-5/` | one folder per batch, holding one folder per suite: README, then `AGENTS.md`, `src/` and `tests/` once written |
| [shared/](shared/) | the runner every suite uses (not written yet) |
| [image/](image/) | the one Sandbox image, `layerfs-bench:v2`; build it from this repository's remote (see its Dockerfile) |
| [tools/](tools/) | the index script and repository checks |
| [result/](result/README.md) | published reports, `result/<date>/<suite>/<full LayerFS commit>/report.md`, and the rules for them |
| `.archive/` | everything before 2026-12-02; frozen, not a starting point |

The index above is generated. After publishing a report, run
`python3 tools/readme_index.py`; `--check` reports stale tables.
