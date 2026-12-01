# layerfs-benchmark

Benchmarks for [LayerFS](https://github.com/Ephemeral-AI-Lab/layerfs) 2.0.
Read [AGENTS.md](AGENTS.md) before running any of them.

**Starting from scratch** (2026-12-02). Everything that existed before is
archived, unchanged, in `.archive/2026-12-02/`. This repository now holds one
image, one empty folder per suite, and the index script. Each suite is written
new from its batch issue; the campaign, its rules and its image are in
[#29](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/29).

Suites are grouped by batch, one folder per batch (below).

Each benchmark belongs to one **group** (`workspace`, `storage` or
`file-calls`) and lists what it **measures**: `correctness` (PASS/FAIL),
`speed` (operation times), `storage` (bytes stored) or `recovery`. Speed
timings are diagnostic unless a report says otherwise.

<!-- index:begin -->
## Batch 2 — Workspace correctness and operations

Spec: [#24](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/24). The tools' own PASS/FAIL through a mounted Workspace, Exec and Commit time for file operations, and Mount and Unmount by tree size. Runs first: it also writes the runner in `shared/` and builds the image.

| Benchmark | Group | Measures | What it checks | Latest run |
| --- | --- | --- | --- | --- |
| [fio](batch-2-workspace-ops/fio/) | workspace | speed | sequential and random file I/O | none yet |
| [fsstress](batch-2-workspace-ops/fsstress/) | workspace | correctness | random concurrent file operations | none yet |
| [fsx](batch-2-workspace-ops/fsx/) | workspace | correctness | random file reads, writes and truncates checked by fsx | none yet |
| [mdtest](batch-2-workspace-ops/mdtest/) | workspace | speed | create, stat and remove 512 empty files or directories | none yet |
| [pjdfstest](batch-2-workspace-ops/pjdfstest/) | workspace | correctness | POSIX file semantics through a Workspace, non-root subset | none yet |
| [smallfile](batch-2-workspace-ops/smallfile/) | workspace | speed | two-worker small-file create, read, stat, rename and delete | none yet |
| [ws-ops](batch-2-workspace-ops/ws-ops/) | workspace | speed, storage | small edits on large files, many tiny files, renames and deletes | none yet |

## Batch 3 — Workspace scale and lifecycle

Spec: [#26](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/26). Mount and Commit as history and Branch count grow, repeated and concurrent Workspaces, and one agent episode.

| Benchmark | Group | Measures | What it checks | Latest run |
| --- | --- | --- | --- | --- |
| [ws-agent](batch-3-workspace-scale/ws-agent/) | workspace | speed | one agent task on a real repository in a Workspace | none yet |
| [ws-lifecycle](batch-3-workspace-scale/ws-lifecycle/) | workspace | speed, correctness | repeated and concurrent Workspaces | none yet |
| [ws-scale](batch-3-workspace-scale/ws-scale/) | workspace | speed | Mount and Commit as history and Branch count grow | none yet |

## Batch 4 — Store bytes

Spec: [#27](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/27). Deduplication, compression, history shape and bytes won back by `store compact`. Can run alongside batch 3.

| Benchmark | Group | Measures | What it checks | Latest run |
| --- | --- | --- | --- | --- |
| [fs-storage-history](batch-4-store-bytes/fs-storage-history/) | storage | storage | Store bytes by history shape on the generated tree | none yet |
| [fs-storage-micro](batch-4-store-bytes/fs-storage-micro/) | storage | storage | Store bytes for one storage technique per case | none yet |
| [store-reclaim](batch-4-store-bytes/store-reclaim/) | storage | storage, speed | bytes won back by store compact | none yet |

## Batch 5 — File calls

Spec: [#28](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/28). Store calls with no Sandbox or mount (`file`, `commit`, `branch`) as history and Branch count grow. Runs after batches 2–4.

| Benchmark | Group | Measures | What it checks | Latest run |
| --- | --- | --- | --- | --- |
| [file-ops](batch-5-file-calls/file-ops/) | file-calls | speed | Store calls with no Sandbox or mount, at scale | none yet |
<!-- index:end -->

## Layout

| Path | What it is |
| --- | --- |
| `batch-2-workspace-ops/` … `batch-5-file-calls/` | one folder per batch, holding one folder per suite: README, then `AGENTS.md`, `src/` and `tests/` once written |
| [shared/](shared/) | the runner every suite uses (not written yet) |
| [image/](image/) | the one Sandbox image, `layerfs-bench:v2`; build it from this repository's remote (see its Dockerfile) |
| [tools/](tools/) | the index script and repository checks |
| [result/](result/README.md) | published reports, `result/<date>/<suite>/<full LayerFS commit>/report.md`, and the rules for them |
| `.archive/` | everything before 2026-12-02; frozen, not a starting point |

The index above is generated. After publishing a report, run
`python3 tools/readme_index.py`; `--check` reports stale tables.
