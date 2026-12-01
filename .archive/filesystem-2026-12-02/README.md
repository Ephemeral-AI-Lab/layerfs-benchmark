# Filesystem suites before the LayerFS 2.0 rebuild

Archived on 2026-12-02. These are the filesystem benchmarks and the shared
runner they used, last run against pre-release 2.0 builds (2026-11-06 to
2026-11-09). They call the 1.x command forms and are not maintained.

| Folder | Was |
| --- | --- |
| `fio/`, `fsstress/`, `fsx/`, `mdtest/`, `pjdfstest/`, `smallfile/` | third-party tool suites through a Workspace |
| `fs-bench-quick/`, `fs-bench-cloudflare-computer/` | small-workload and Cloudflare fs-bench timings |
| `fs-storage-micro/`, `fs-storage-history/`, `fs-storage-quick/`, `fs-storage-dsh/`, `fs-storage-spec.md` | Store-bytes suites |
| `shared/` | the runner, measurement, report and storage helpers they shared |

Their published reports stay in `result/`. The replacements are written from
scratch from the batch issues under
[#29](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/29); this
folder is frozen and is not a starting point.
