# tiny-files-read — 2026-12-25

**8 of 9 rows ran; 1 failed; all times are diagnostics; macOS native NFS (Apple M2, archived 14-PR legacy, layerfs-project#423), not the Linux reference host.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-workspace-one-shot` / `tiny-files-read`, spec [layerfs-project#219](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/219) |
| LayerFS | `00e4ede46e79730ad19efe4319873e3ef73e8fce`; CLI `a77ed428e7946fe7342bdb495c05e2b3f4334d9d6eadfc637f3f82f2b308d2b6`, daemon `63a010aee1c28f65828d32c916fe8c31da5aaa17d5bdec00d49b39158350d1de`; `release` build; archived 14-PR branch `jiangkoumo/layerfs:mac-nfs-wave1-legacy` ([layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423)) |
| Image | none (native `macos-host` host-process Sandbox; no container image) |
| Machine | native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Store | SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Host load | 1-minute load average 2.30 → 2.94 |
| Free disk | host 91.3 GB → 90.8 GB |
| Wall time | 87.0 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `3b067b9` (`mac/native-runner` native macOS harness); `python3 fs-workspace-one-shot/tiny-files-read/src/run.py --env env-legacy.json` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| T1 | 1k | 43.3 | 1090.5 | 8.4 | 18.7 |
| T1 | 10k | 46.1 | 10651.1 | 9.8 | 39.4 |
| T1 | 100k | failed | — | — | — |
| T2 | 1k | 43.1 | 166.4 | 8.2 | 21.1 |
| T2 | 10k | 44.8 | 1372.6 | 9.7 | 85.8 |
| T2 | 100k | 45.5 | 14521.5 | 22.0 | 724.5 |
| T3 | 1k | 42.0 | 29.2 | 7.9 | 14.9 |
| T3 | 10k | 44.1 | 132.2 | 9.8 | 32.3 |
| T3 | 100k | 45.8 | 1967.1 | 21.7 | 203.3 |

### By size

A time grows with size only when the largest is more than 2× the smallest **and** more than 5 ms slower.

| Case | Phase | 1k | 10k | 100k | Grows with size? |
| --- | --- | ---: | ---: | ---: | --- |
| T1 | Mount | 43.3 | 46.1 | — | no |
| T1 | Exec | 1090.5 | 10651.1 | — | yes |
| T1 | Commit | 8.4 | 9.8 | — | no |
| T1 | Unmount | 18.7 | 39.4 | — | yes |
| T2 | Mount | 43.1 | 44.8 | 45.5 | no |
| T2 | Exec | 166.4 | 1372.6 | 14521.5 | yes |
| T2 | Commit | 8.2 | 9.7 | 22.0 | yes |
| T2 | Unmount | 21.1 | 85.8 | 724.5 | yes |
| T3 | Mount | 42.0 | 44.1 | 45.8 | no |
| T3 | Exec | 29.2 | 132.2 | 1967.1 | yes |
| T3 | Commit | 7.9 | 9.8 | 21.7 | yes |
| T3 | Unmount | 14.9 | 32.3 | 203.3 | yes |

## Observations

- T1 Mount across 1k/10k/100k: 43.3 / 46.1 / — ms (grows with size: no); Exec: 1090.5 / 10651.1 / — ms.
- T2 Mount across 1k/10k/100k: 43.1 / 44.8 / 45.5 ms (grows with size: no); Exec: 166.4 / 1372.6 / 14521.5 ms.
- T3 Mount across 1k/10k/100k: 42.0 / 44.1 / 45.8 ms (grows with size: no); Exec: 29.2 / 132.2 / 1967.1 ms.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| T1 | 100k | failed: exit -1 | workspace exec: timeout after 25s |

## Limitations

- Machine: native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)); timings are diagnostics with uncontrolled caches (INELIGIBLE).
- 100k rows declare up to 300 s Store preparation budget and 25 s row execution budget; read-only host input trees reused across independent per-row Stores.
- Persistence & comparison context: SQLite `normal` profile (`WAL`, `synchronous=NORMAL`), `Durable: NOT_RUN` (disabled by owner until explicit reauthorization), `n=1` per row; part of the 3-arm macOS native NFS comparison (`upstream` `068bba1d61` vs 4-PR `47cbcf6c45` vs archived 14-PR `00e4ede46e`) summarized in [layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423).

## Cleanup

COMPLETE
