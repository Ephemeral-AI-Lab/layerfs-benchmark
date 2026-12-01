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
`file-calls`) and **measures** either `speed` (operation times) or `storage`
(bytes stored); there are no correctness checks. Speed timings are diagnostic
unless a report says otherwise.

<!-- index:begin -->
## Contents

| Batch | Name | What it covers | Spec | Suites |
| --- | --- | --- | --- | --- |
| [batch-1](#batch-1--fs-basic) | fs-basic | Speed of standard filesystem benchmark tools through a mounted Workspace: small files (smallfile), metadata (mdtest) and file I/O (fio). | [#24](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/24) | [fio](batch-1/fio/), [mdtest](batch-1/mdtest/), [smallfile](batch-1/smallfile/) |
| [batch-2](#batch-2--fs-workspace-one-shot) | fs-workspace-one-shot | Speed with one Workspace per row (mount, Exec, Commit, unmount) on starting states that are cheap to build: edits on large files, trees of tiny files, Git, directory operations. | [#24](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/24) | [directory-ops](batch-2/directory-ops/), [git-status](batch-2/git-status/), [large-file-edit](batch-2/large-file-edit/), [tiny-files-read](batch-2/tiny-files-read/), [tiny-files-write](batch-2/tiny-files-write/) |
| [batch-3](#batch-3--fs-workspace-lifecycle) | fs-workspace-lifecycle | Speed of Workspaces over time: Mount and Commit as history and Branch count grow, repeated cycles, and Workspaces committing at once. | [#26](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/26) | [branch-count](batch-3/branch-count/), [concurrent-commits](batch-3/concurrent-commits/), [history-depth](batch-3/history-depth/), [repeat-cycles](batch-3/repeat-cycles/) |
| [batch-4](#batch-4--fs-storage) | fs-storage | Store bytes: deduplication, deltas, compression, history growth and bytes won back by `store compact`. | [#27](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/27) | [compact](batch-4/compact/), [compression](batch-4/compression/), [dedupe](batch-4/dedupe/), [deltas](batch-4/deltas/), [history-growth](batch-4/history-growth/) |
| [batch-5](#batch-5--fs-store-calls) | fs-store-calls | Speed of calls on a project with no Sandbox or mount: `commit`, `branch` and `file` reads and writes, as history, Branch count and tree size grow. | [#28](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/28) | [branch-calls](batch-5/branch-calls/), [file-reads](batch-5/file-reads/), [file-writes](batch-5/file-writes/), [history-reads](batch-5/history-reads/) |

## batch-1 — fs-basic

[batch-1/](batch-1/) · spec [#24](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/24)

| Benchmark | Group | Measures | What it measures | Latest run |
| --- | --- | --- | --- | --- |
| [fio](batch-1/fio/) | workspace | speed | sequential and random file I/O time | none yet |
| [mdtest](batch-1/mdtest/) | workspace | speed | create, stat and remove time for 512 empty files or directories | none yet |
| [smallfile](batch-1/smallfile/) | workspace | speed | two-worker small-file create, read, stat, rename and delete time | none yet |

## batch-2 — fs-workspace-one-shot

[batch-2/](batch-2/) · spec [#24](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/24)

| Benchmark | Group | Measures | What it measures | Latest run |
| --- | --- | --- | --- | --- |
| [directory-ops](batch-2/directory-ops/) | workspace | speed | time to rename and delete a large directory and build a deep path | none yet |
| [git-status](batch-2/git-status/) | workspace | speed | git status time on a Git checkout of the tiny-file tree | none yet |
| [large-file-edit](batch-2/large-file-edit/) | workspace | speed | Exec and Commit time for a 4 KiB edit on a 1 MiB and a 100 MiB file | none yet |
| [tiny-files-read](batch-2/tiny-files-read/) | workspace | speed | stat, read and walk time on trees of tiny files, and Mount time by tree size | none yet |
| [tiny-files-write](batch-2/tiny-files-write/) | workspace | speed | change, create and delete time on trees of tiny files, with Commit and Unmount time | none yet |

## batch-3 — fs-workspace-lifecycle

[batch-3/](batch-3/) · spec [#26](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/26)

| Benchmark | Group | Measures | What it measures | Latest run |
| --- | --- | --- | --- | --- |
| [branch-count](batch-3/branch-count/) | workspace | speed | Mount and Commit time as the number of Branches grows | none yet |
| [concurrent-commits](batch-3/concurrent-commits/) | workspace | speed | Commit time when K Workspaces on K Branches commit at once | none yet |
| [history-depth](batch-3/history-depth/) | workspace | speed | Mount and Commit time as a Branch's history grows | none yet |
| [repeat-cycles](batch-3/repeat-cycles/) | workspace | speed | per-cycle time over 20 cycles, one Workspace per call against one kept open | none yet |

## batch-4 — fs-storage

[batch-4/](batch-4/) · spec [#27](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/27)

| Benchmark | Group | Measures | What it measures | Latest run |
| --- | --- | --- | --- | --- |
| [compact](batch-4/compact/) | storage | storage | Store bytes won back by store compact after Branches are removed | none yet |
| [compression](batch-4/compression/) | storage | storage | Store bytes by data type, and per small file | none yet |
| [dedupe](batch-4/dedupe/) | storage | storage | Store bytes for copies and shared dependencies | none yet |
| [deltas](batch-4/deltas/) | storage | storage | Store bytes for edits, by how the file is saved | none yet |
| [history-growth](batch-4/history-growth/) | storage | storage | Store bytes as edit history and Branches grow | none yet |

## batch-5 — fs-store-calls

[batch-5/](batch-5/) · spec [#28](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/28)

| Benchmark | Group | Measures | What it measures | Latest run |
| --- | --- | --- | --- | --- |
| [branch-calls](batch-5/branch-calls/) | file-calls | speed | branch fork, get, publish, list and remove time as the number of Branches grows | none yet |
| [file-reads](batch-5/file-reads/) | file-calls | speed | file read, stat, list, glob and grep time without a Workspace | none yet |
| [file-writes](batch-5/file-writes/) | file-calls | speed | file write, edit, rm, mkdir, mv, cp and apply time, one Commit each | none yet |
| [history-reads](batch-5/history-reads/) | file-calls | speed | commit list, get and diff, file history, read --at and blame time as history grows | none yet |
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
