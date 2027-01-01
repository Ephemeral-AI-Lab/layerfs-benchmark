# layerfs-benchmark

Benchmarks for [LayerFS](https://github.com/Ephemeral-AI-Lab/layerfs) 2.0.
Read [AGENTS.md](AGENTS.md) before running any of them.

**Starting from scratch** (2026-12-02). Everything that existed before is
archived, unchanged, in `.archive/2026-12-02/`. This repository now holds one
image, one empty folder per suite, and the index script. Each suite is written
new from its batch issue; the campaign, its rules and its image are in
[layerfs-project#218](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/218).

Suites are grouped into batches, one folder per batch, named for the batch
(`fs-workspace-one-shot/`, …, `fs-basic/`). The contents table below lists the
batches in run order and links their suites.

Each benchmark belongs to one **group** (`workspace`, `storage` or
`file-calls`) and **measures** either `speed` (operation times) or `storage`
(bytes stored); there are no correctness checks. Speed timings are diagnostic
unless a report says otherwise.

<!-- index:begin -->
## Contents

| Order | Batch | What it covers | Spec | Suites |
| --- | --- | --- | --- | --- |
| 1 | [fs-workspace-one-shot](#fs-workspace-one-shot) | Speed with one Workspace per row (mount, Exec, Commit, unmount) on starting states that are cheap to build: edits on large files, trees of tiny files, Git, directory operations. | [layerfs-project#219](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/219) | [directory-ops](fs-workspace-one-shot/directory-ops/), [git-status](fs-workspace-one-shot/git-status/), [large-file-edit](fs-workspace-one-shot/large-file-edit/), [tiny-files-read](fs-workspace-one-shot/tiny-files-read/), [tiny-files-write](fs-workspace-one-shot/tiny-files-write/) |
| 2 | [fs-storage](#fs-storage) | Store bytes: deduplication, deltas, compression, history growth and bytes won back by `store compact`. | [layerfs-project#221](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/221) | [compact](fs-storage/compact/), [compression](fs-storage/compression/), [dedupe](fs-storage/dedupe/), [deltas](fs-storage/deltas/), [history-growth](fs-storage/history-growth/) |
| 2 | [fs-workspace-lifecycle](#fs-workspace-lifecycle) | Speed of Workspaces over time: Mount and Commit as history and Branch count grow, repeated cycles, and Workspaces committing at once. | [layerfs-project#220](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/220) | [branch-count](fs-workspace-lifecycle/branch-count/), [concurrent-commits](fs-workspace-lifecycle/concurrent-commits/), [history-depth](fs-workspace-lifecycle/history-depth/), [repeat-cycles](fs-workspace-lifecycle/repeat-cycles/) |
| 3 | [fs-store-calls](#fs-store-calls) | Speed of calls on a project with no Sandbox or mount: `commit`, `branch` and `file` reads and writes, as history, Branch count and tree size grow. | [layerfs-project#222](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/222) | [branch-calls](fs-store-calls/branch-calls/), [file-reads](fs-store-calls/file-reads/), [file-writes](fs-store-calls/file-writes/), [history-reads](fs-store-calls/history-reads/), [inherited-export](fs-store-calls/inherited-export/) |
| 4 | [fs-basic](#fs-basic) | Speed of standard filesystem benchmark tools through a mounted Workspace: small files (smallfile), metadata (mdtest) and file I/O (fio). | [layerfs-project#223](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/223) | [fio](fs-basic/fio/), [mdtest](fs-basic/mdtest/), [smallfile](fs-basic/smallfile/) |
| 5 | [comparision](#comparision) | LayerFS against other agent filesystem tools on one machine, with the same inputs and arms side by side. | — | [deltabox](comparision/deltabox/) |
| 6 | [baseline](#baseline) | External system baselines and bare-metal paper evaluation suites comparing LayerFS against DeltaBox Lite, DeepSeek DSec (OpenDsec), Btrfs send/receive, NFSv4.2, warm rsync, full tar/TCP, Git, and native ext4 across readiness, builds, storage, concurrency, warm-build merge semantics, and crash/power-loss recovery. | [layerfs-project#365](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/365) | [crosshost](baseline/crosshost/), [deltabox-lite](baseline/deltabox-lite/), [fault-recovery](baseline/fault-recovery/), [opendsec](baseline/opendsec/), [storage-ablation](baseline/storage-ablation/), [warm-merge](baseline/warm-merge/) |

## fs-workspace-one-shot

[fs-workspace-one-shot/](fs-workspace-one-shot/) · spec [layerfs-project#219](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/219)

| Benchmark | Group | Measures | What it measures | Latest run |
| --- | --- | --- | --- | --- |
| [directory-ops](fs-workspace-one-shot/directory-ops/) | workspace | speed | time to rename and delete a large directory and build a deep path | 2026-12-25 · `47cbcf6c` (macos-nfs) · 3 of 3 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, 4-PR NFS #1483+#1448+#1467+#1466, layerfs-project#423), not the Linux reference host · [report](result/2026-12-25/directory-ops/47cbcf6c4567d7705478aa56e2eeec27cc86f335/macos-nfs/report.md) |
| [git-status](fs-workspace-one-shot/git-status/) | workspace | speed | git status time on a Git checkout of the tiny-file tree | 2026-12-25 · `47cbcf6c` (macos-nfs) · 3 of 3 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, 4-PR NFS #1483+#1448+#1467+#1466, layerfs-project#423), not the Linux reference host · [report](result/2026-12-25/git-status/47cbcf6c4567d7705478aa56e2eeec27cc86f335/macos-nfs/report.md) |
| [large-file-edit](fs-workspace-one-shot/large-file-edit/) | workspace | speed | Exec and Commit time for a 4 KiB edit on a 1 MiB and a 100 MiB file | 2026-12-25 · `47cbcf6c` (macos-nfs) · 10 of 10 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, 4-PR NFS #1483+#1448+#1467+#1466, layerfs-project#423), not the Linux reference host · [report](result/2026-12-25/large-file-edit/47cbcf6c4567d7705478aa56e2eeec27cc86f335/macos-nfs/report.md) |
| [tiny-files-read](fs-workspace-one-shot/tiny-files-read/) | workspace | speed | stat, read and walk time on trees of tiny files, and Mount time by tree size | 2026-12-25 · `47cbcf6c` (macos-nfs) · 8 of 9 rows ran; 1 failed; all times are diagnostics; macOS native NFS (Apple M2, 4-PR NFS #1483+#1448+#1467+#1466, layerfs-project#423), not the Linux reference host · [report](result/2026-12-25/tiny-files-read/47cbcf6c4567d7705478aa56e2eeec27cc86f335/macos-nfs/report.md) |
| [tiny-files-write](fs-workspace-one-shot/tiny-files-write/) | workspace | speed | change, create and delete time on trees of tiny files, with Commit and Unmount time | 2026-12-25 · `47cbcf6c` (macos-nfs) · 8 of 8 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, 4-PR NFS #1483+#1448+#1467+#1466, layerfs-project#423), not the Linux reference host · [report](result/2026-12-25/tiny-files-write/47cbcf6c4567d7705478aa56e2eeec27cc86f335/macos-nfs/report.md) |

## fs-storage

[fs-storage/](fs-storage/) · spec [layerfs-project#221](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/221)

| Benchmark | Group | Measures | What it measures | Latest run |
| --- | --- | --- | --- | --- |
| [compact](fs-storage/compact/) | storage | storage | Store bytes won back by store compact after Branches are removed | 2026-12-25 · `47cbcf6c` (macos-nfs) · 2 of 2 rows ran; none failed; macOS native NFS (Apple M2, 4-PR NFS #1483+#1448+#1467+#1466, layerfs-project#423) · [report](result/2026-12-25/compact/47cbcf6c4567d7705478aa56e2eeec27cc86f335/macos-nfs/report.md) |
| [compression](fs-storage/compression/) | storage | storage | Store bytes by data type, and per small file | 2026-12-25 · `47cbcf6c` (macos-nfs) · 3 of 3 rows ran; none failed; macOS native NFS (Apple M2, 4-PR NFS #1483+#1448+#1467+#1466, layerfs-project#423) · [report](result/2026-12-25/compression/47cbcf6c4567d7705478aa56e2eeec27cc86f335/macos-nfs/report.md) |
| [dedupe](fs-storage/dedupe/) | storage | storage | Store bytes for copies and shared dependencies | 2026-12-25 · `47cbcf6c` (macos-nfs) · 3 of 3 rows ran; none failed; macOS native NFS (Apple M2, 4-PR NFS #1483+#1448+#1467+#1466, layerfs-project#423) · [report](result/2026-12-25/dedupe/47cbcf6c4567d7705478aa56e2eeec27cc86f335/macos-nfs/report.md) |
| [deltas](fs-storage/deltas/) | storage | storage | Store bytes for edits, by how the file is saved | 2026-12-25 · `47cbcf6c` (macos-nfs) · 5 of 5 rows ran; none failed; macOS native NFS (Apple M2, 4-PR NFS #1483+#1448+#1467+#1466, layerfs-project#423) · [report](result/2026-12-25/deltas/47cbcf6c4567d7705478aa56e2eeec27cc86f335/macos-nfs/report.md) |
| [history-growth](fs-storage/history-growth/) | storage | storage | Store bytes as edit history and Branches grow | 2026-12-25 · `47cbcf6c` (macos-nfs) · 3 of 3 rows ran; none failed; macOS native NFS (Apple M2, 4-PR NFS #1483+#1448+#1467+#1466, layerfs-project#423) · [report](result/2026-12-25/history-growth/47cbcf6c4567d7705478aa56e2eeec27cc86f335/macos-nfs/report.md) |

## fs-workspace-lifecycle

[fs-workspace-lifecycle/](fs-workspace-lifecycle/) · spec [layerfs-project#220](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/220)

| Benchmark | Group | Measures | What it measures | Latest run |
| --- | --- | --- | --- | --- |
| [branch-count](fs-workspace-lifecycle/branch-count/) | workspace | speed | Mount and Commit time as the number of Branches grows | 2026-12-25 · `47cbcf6c` (macos-nfs) · 6 of 6 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, 4-PR NFS #1483+#1448+#1467+#1466, layerfs-project#423), not the Linux reference host · [report](result/2026-12-25/branch-count/47cbcf6c4567d7705478aa56e2eeec27cc86f335/macos-nfs/report.md) |
| [concurrent-commits](fs-workspace-lifecycle/concurrent-commits/) | workspace | speed | Commit time when K Workspaces on K Branches commit at once | 2026-12-25 · `47cbcf6c` (macos-nfs) · 3 of 3 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, 4-PR NFS #1483+#1448+#1467+#1466, layerfs-project#423), not the Linux reference host · [report](result/2026-12-25/concurrent-commits/47cbcf6c4567d7705478aa56e2eeec27cc86f335/macos-nfs/report.md) |
| [history-depth](fs-workspace-lifecycle/history-depth/) | workspace | speed | Mount and Commit time as a Branch's history grows | 2026-12-25 · `47cbcf6c` (macos-nfs) · 6 of 6 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, 4-PR NFS #1483+#1448+#1467+#1466, layerfs-project#423), not the Linux reference host · [report](result/2026-12-25/history-depth/47cbcf6c4567d7705478aa56e2eeec27cc86f335/macos-nfs/report.md) |
| [repeat-cycles](fs-workspace-lifecycle/repeat-cycles/) | workspace | speed | per-cycle time over 20 cycles, one Workspace per call against one kept open | 2026-12-25 · `47cbcf6c` (macos-nfs) · 2 of 2 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, 4-PR NFS #1483+#1448+#1467+#1466, layerfs-project#423), not the Linux reference host · [report](result/2026-12-25/repeat-cycles/47cbcf6c4567d7705478aa56e2eeec27cc86f335/macos-nfs/report.md) |

## fs-store-calls

[fs-store-calls/](fs-store-calls/) · spec [layerfs-project#222](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/222)

| Benchmark | Group | Measures | What it measures | Latest run |
| --- | --- | --- | --- | --- |
| [branch-calls](fs-store-calls/branch-calls/) | file-calls | speed | branch fork, get, publish, list and remove time as the number of Branches grows | 2026-12-25 · `47cbcf6c` (macos-nfs) · 15 of 15 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, 4-PR NFS #1483+#1448+#1467+#1466, layerfs-project#423), not the Linux reference host · [report](result/2026-12-25/branch-calls/47cbcf6c4567d7705478aa56e2eeec27cc86f335/macos-nfs/report.md) |
| [file-reads](fs-store-calls/file-reads/) | file-calls | speed | file read, stat, list, glob and grep time without a Workspace | 2026-12-25 · `47cbcf6c` (macos-nfs) · 10 of 10 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, 4-PR NFS #1483+#1448+#1467+#1466, layerfs-project#423), not the Linux reference host · [report](result/2026-12-25/file-reads/47cbcf6c4567d7705478aa56e2eeec27cc86f335/macos-nfs/report.md) |
| [file-writes](fs-store-calls/file-writes/) | file-calls | speed | file write, edit, rm, mkdir, mv, cp and apply time, one Commit each | 2026-12-25 · `47cbcf6c` (macos-nfs) · 10 of 10 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, 4-PR NFS #1483+#1448+#1467+#1466, layerfs-project#423), not the Linux reference host · [report](result/2026-12-25/file-writes/47cbcf6c4567d7705478aa56e2eeec27cc86f335/macos-nfs/report.md) |
| [inherited-export](fs-store-calls/inherited-export/) | file-calls | speed | branch-qualified single-file export of an inherited commit as child depth grows | 2027-01-01 · `59a99a48` · 8 of 8 rows ran (80 of 80 exports byte-identical, SHA-256 `f6ac9b89…`); negative control rejected exit 125 without creating destination; depth 1,000 `child` is 2.62× slower (48.9 ms vs 18.7 ms median wall, 24.1 ms vs 8.7 ms CPU); all times are diagnostics · [report](result/2027-01-01/inherited-export/59a99a4863b28532e55f22c8417f93497b3cec94/report.md) |
| [history-reads](fs-store-calls/history-reads/) | file-calls | speed | commit list, get and diff, file history, read --at and blame time as history grows | 2026-12-25 · `47cbcf6c` (macos-nfs) · 18 of 18 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, 4-PR NFS #1483+#1448+#1467+#1466, layerfs-project#423), not the Linux reference host · [report](result/2026-12-25/history-reads/47cbcf6c4567d7705478aa56e2eeec27cc86f335/macos-nfs/report.md) |

## fs-basic

[fs-basic/](fs-basic/) · spec [layerfs-project#223](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/223)

| Benchmark | Group | Measures | What it measures | Latest run |
| --- | --- | --- | --- | --- |
| [fio](fs-basic/fio/) | workspace | speed | sequential and random file I/O time | 2026-12-25 · `47cbcf6c` (macos-nfs) · 4 of 4 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, 4-PR NFS #1483+#1448+#1467+#1466, layerfs-project#423), not the Linux reference host · [report](result/2026-12-25/fio/47cbcf6c4567d7705478aa56e2eeec27cc86f335/macos-nfs/report.md) |
| [mdtest](fs-basic/mdtest/) | workspace | speed | create, stat and remove time for 512 empty files or directories | 2026-12-25 · `47cbcf6c` (macos-nfs) · 2 of 2 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, 4-PR NFS #1483+#1448+#1467+#1466, layerfs-project#423), not the Linux reference host · [report](result/2026-12-25/mdtest/47cbcf6c4567d7705478aa56e2eeec27cc86f335/macos-nfs/report.md) |
| [smallfile](fs-basic/smallfile/) | workspace | speed | two-worker small-file create, read, stat, rename and delete time | 2026-12-25 · `47cbcf6c` (macos-nfs) · 5 of 5 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, 4-PR NFS #1483+#1448+#1467+#1466, layerfs-project#423), not the Linux reference host · [report](result/2026-12-25/smallfile/47cbcf6c4567d7705478aa56e2eeec27cc86f335/macos-nfs/report.md) |

## comparision

[comparision/](comparision/) · spec —

| Benchmark | Group | Measures | What it measures | Latest run |
| --- | --- | --- | --- | --- |
| [deltabox](comparision/deltabox/) | workspace | storage, speed | LayerFS against deltabox-lite: bytes kept and per-call speed for agent-sized changes | 2026-12-07 · `27dcb85d` (speed) · 22 of 24 rows ran; 2 failed; all times are diagnostics · [report](result/2026-12-07/deltabox/27dcb85dc6fa45cb3c65396d2e6957bfa6ed4109/speed/report.md) |

## baseline

[baseline/](baseline/) · spec [layerfs-project#365](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/365)

| Benchmark | Group | Measures | What it measures | Latest run |
| --- | --- | --- | --- | --- |
| [crosshost](baseline/crosshost/) | workspace | speed | Cross-host continuation 2D win/loss boundary (LayerFS-PG vs Btrfs send/receive, NFSv4.2, warm rsync, full tar/TCP) | none yet |
| [deltabox-lite](baseline/deltabox-lite/) | workspace | speed, storage | LayerFS vs deltabox-lite v0.5.0 on bare-metal Linux (readiness, builds, storage, concurrency, RSS, rollback, warm-build semantics) | none yet |
| [fault-recovery](baseline/fault-recovery/) | workspace | speed | Commit-boundary fault injection (F1-F4) and kernel dm-flakey power-loss recovery (F5) | none yet |
| [opendsec](baseline/opendsec/) | workspace | speed, storage | LayerFS vs DeepSeek DSec (Kernflux/opendsec EROFS + OverlayFS + pack_diff) on bare-metal Linux (readiness, builds, storage, concurrency, rollback, warm-build semantics, EROFS-over-NFSv4.2) | none yet |
| [storage-ablation](baseline/storage-ablation/) | storage | storage, speed | 5x100-commit storage breakdown and same-encoder delta ablation vs Btrfs and Git | none yet |
| [warm-merge](baseline/warm-merge/) | workspace | speed | Warm-build correctness and incremental rebuild overhead after branch merge and cross-host handoff | none yet |
<!-- index:end -->

## Layout

| Path | What it is |
| --- | --- |
| `fs-workspace-one-shot/` … `fs-basic/` | one folder per batch, holding one folder per suite: README, then `AGENTS.md`, `src/` and `tests/` once written |
| [shared/](shared/) | the runner every suite uses |
| [image/](image/) | the one Sandbox image, `layerfs-bench:v2`; build it from this repository's remote (see its Dockerfile) |
| [tools/](tools/) | the index script and repository checks |
| [result/](result/README.md) | published reports, `result/<date>/<suite>/<full LayerFS commit>/report.md`, and the rules for them |
| `.archive/` | everything before 2026-12-02; frozen, not a starting point |

The index above is generated. After publishing a report, run
`python3 tools/readme_index.py`; `--check` reports stale tables.
