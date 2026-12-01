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
| [batch-2](#batch-2--fs-workspace-one-shot) | fs-workspace-one-shot | One Workspace per row (mount, Exec, Commit, unmount) on a starting state that is cheap to build: edits on large files, trees of tiny files, Git, directory operations. | [#24](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/24) | [directory-ops](batch-2/directory-ops/), [git-status](batch-2/git-status/), [large-file-edit](batch-2/large-file-edit/), [tiny-files-read](batch-2/tiny-files-read/), [tiny-files-write](batch-2/tiny-files-write/) |
| [batch-3](#batch-3--fs-workspace-lifecycle) | fs-workspace-lifecycle | Workspaces over time: Mount and Commit as history and Branch count grow, repeated cycles, and Workspaces committing at the same time. | [#26](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/26) | [branch-count](batch-3/branch-count/), [concurrent-commits](batch-3/concurrent-commits/), [history-depth](batch-3/history-depth/), [repeat-cycles](batch-3/repeat-cycles/), [same-branch](batch-3/same-branch/) |
| [batch-4](#batch-4--fs-storage) | fs-storage | Store bytes: deduplication, deltas, compression, history growth and bytes won back by `store compact`. | [#27](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/27) | [compact](batch-4/compact/), [compression](batch-4/compression/), [dedupe](batch-4/dedupe/), [deltas](batch-4/deltas/), [history-growth](batch-4/history-growth/) |
| [batch-5](#batch-5--fs-store-calls) | fs-store-calls | Store calls with no Sandbox or mount (`file`, `commit`, `branch`) as history and Branch count grow. | [#28](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/28) | [branch-calls](batch-5/branch-calls/), [file-calls](batch-5/file-calls/), [history-reads](batch-5/history-reads/) |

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

## batch-2 — fs-workspace-one-shot

[batch-2/](batch-2/) · spec [#24](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/24)

| Benchmark | Group | Measures | What it checks | Latest run |
| --- | --- | --- | --- | --- |
| [directory-ops](batch-2/directory-ops/) | workspace | speed, correctness | rename and delete a large directory, build a deep path | none yet |
| [git-status](batch-2/git-status/) | workspace | speed | git status on a Git checkout of the tiny-file tree | none yet |
| [large-file-edit](batch-2/large-file-edit/) | workspace | speed, storage | a small edit on a large file is stored and committed small | none yet |
| [tiny-files-read](batch-2/tiny-files-read/) | workspace | speed | stat, read and walk trees of tiny files; Mount flat with tree size | none yet |
| [tiny-files-write](batch-2/tiny-files-write/) | workspace | speed, storage | change, create and delete tiny files; Commit and Unmount after a large change | none yet |

## batch-3 — fs-workspace-lifecycle

[batch-3/](batch-3/) · spec [#26](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/26)

| Benchmark | Group | Measures | What it checks | Latest run |
| --- | --- | --- | --- | --- |
| [branch-count](batch-3/branch-count/) | workspace | speed | Commit and Mount stay flat as the number of Branches grows | none yet |
| [concurrent-commits](batch-3/concurrent-commits/) | workspace | speed, correctness | K Workspaces on K Branches committing at once | none yet |
| [history-depth](batch-3/history-depth/) | workspace | speed | Commit and Mount stay flat as a Branch's history grows | none yet |
| [repeat-cycles](batch-3/repeat-cycles/) | workspace | speed, correctness | 20 cycles, one Workspace per call against one kept open; no slow buildup | none yet |
| [same-branch](batch-3/same-branch/) | workspace | correctness | two Workspaces on one Branch: merge, conflict and --expected | none yet |

## batch-4 — fs-storage

[batch-4/](batch-4/) · spec [#27](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/27)

| Benchmark | Group | Measures | What it checks | Latest run |
| --- | --- | --- | --- | --- |
| [compact](batch-4/compact/) | storage | storage, speed | bytes won back by store compact after Branches are removed | none yet |
| [compression](batch-4/compression/) | storage | storage | bytes stored by data type, and the overhead per small file | none yet |
| [dedupe](batch-4/dedupe/) | storage | storage | copies and shared dependencies are stored once | none yet |
| [deltas](batch-4/deltas/) | storage | storage | edits are stored as deltas or shared chunks, by how the file is saved | none yet |
| [history-growth](batch-4/history-growth/) | storage | storage | Store bytes as edit history and Branches grow on the generated tree | none yet |

## batch-5 — fs-store-calls

[batch-5/](batch-5/) · spec [#28](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/28)

| Benchmark | Group | Measures | What it checks | Latest run |
| --- | --- | --- | --- | --- |
| [branch-calls](batch-5/branch-calls/) | file-calls | speed | branch fork, publish, list and remove as the number of Branches grows | none yet |
| [file-calls](batch-5/file-calls/) | file-calls | speed | file read, write, edit, grep, glob, list and stat | none yet |
| [history-reads](batch-5/history-reads/) | file-calls | speed | commit list, commit diff, file history and file read --at as history grows | none yet |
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
