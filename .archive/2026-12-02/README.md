# Everything before the 2026-12-02 restart

Archived on 2026-12-02, unchanged, when the benchmarks were restarted from
scratch for LayerFS 2.0 (#29). Nothing here is maintained, built or run, and
none of it is a starting point for the new suites.

| Folder | Was |
| --- | --- |
| `fio/`, `fsstress/`, `fsx/`, `mdtest/`, `pjdfstest/`, `smallfile/` | third-party tool suites through a Workspace |
| `fs-bench-quick/`, `fs-bench-cloudflare-computer/` | small-workload and Cloudflare fs-bench timings |
| `fs-storage-micro/`, `fs-storage-history/`, `fs-storage-quick/`, `fs-storage-dsh/`, `fs-storage-spec.md` | Store-bytes suites |
| `shared/` | the runner, measurement, report and storage helpers those suites shared |
| `backup-verify/`, `store-transfer/` | backup and Store-transfer checks |
| `doctor-integration/`, `doctor-postgresql/`, `doctor-runtime/`, `sdk-branch-file/` | Doctor and API route qualification |
| `comparision/` | comparisons with other systems (ovnfs) |
| `fs-bench-pro/` | frozen and broken since 2026-10-18 |
| `result/` | every report published before 2026-12-02 |

Older material, from before 2026-11-06, is in the other folders of `.archive/`.
