# tiny-files-read — 2026-12-25

**8 of 9 rows ran; 1 failed; all times are diagnostics; macOS native NFS (Apple M2, upstream main, layerfs-project#423), not the Linux reference host.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-workspace-one-shot` / `tiny-files-read`, spec [layerfs-project#219](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/219) |
| LayerFS | `068bba1d6142c27d3618e9c145cf58447d607ccc`; CLI `7f967a00fd08b64c44160d1e19f1d7f8eddca29a1c1b82bf40865014f00860ab`, daemon `ec271a67e0cc2a4ae7625db8948241e4ba1d743b15dc4ed0b5a503fb6bafc63f`; `release` build; `Ephemeral-AI-Lab/layerfs` `main` ([layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423)) |
| Image | none (native `macos-host` host-process Sandbox; no container image) |
| Machine | native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Store | SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Host load | 1-minute load average 7.76 → 4.95 |
| Free disk | host 98.2 GB → 97.7 GB |
| Wall time | 84.6 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `3b067b9` (`mac/native-runner` native macOS harness); `python3 fs-workspace-one-shot/tiny-files-read/src/run.py --env env-upstream.json` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| T1 | 1k | 59.6 | 1096.5 | 10.6 | 24.1 |
| T1 | 10k | 60.7 | 10701.2 | 12.4 | 42.5 |
| T1 | 100k | failed | — | — | — |
| T2 | 1k | 59.9 | 160.1 | 10.9 | 28.0 |
| T2 | 10k | 59.7 | 1369.9 | 12.4 | 95.4 |
| T2 | 100k | 62.3 | 14670.1 | 24.8 | 717.7 |
| T3 | 1k | 61.0 | 28.1 | 10.0 | 20.2 |
| T3 | 10k | 59.0 | 118.4 | 11.7 | 36.6 |
| T3 | 100k | 59.4 | 1909.0 | 23.6 | 199.0 |

### By size

A time grows with size only when the largest is more than 2× the smallest **and** more than 5 ms slower.

| Case | Phase | 1k | 10k | 100k | Grows with size? |
| --- | --- | ---: | ---: | ---: | --- |
| T1 | Mount | 59.6 | 60.7 | — | no |
| T1 | Exec | 1096.5 | 10701.2 | — | yes |
| T1 | Commit | 10.6 | 12.4 | — | no |
| T1 | Unmount | 24.1 | 42.5 | — | no |
| T2 | Mount | 59.9 | 59.7 | 62.3 | no |
| T2 | Exec | 160.1 | 1369.9 | 14670.1 | yes |
| T2 | Commit | 10.9 | 12.4 | 24.8 | yes |
| T2 | Unmount | 28.0 | 95.4 | 717.7 | yes |
| T3 | Mount | 61.0 | 59.0 | 59.4 | no |
| T3 | Exec | 28.1 | 118.4 | 1909.0 | yes |
| T3 | Commit | 10.0 | 11.7 | 23.6 | yes |
| T3 | Unmount | 20.2 | 36.6 | 199.0 | yes |

## Observations

- T1 Mount across 1k/10k/100k: 59.6 / 60.7 / — ms (grows with size: no); Exec: 1096.5 / 10701.2 / — ms.
- T2 Mount across 1k/10k/100k: 59.9 / 59.7 / 62.3 ms (grows with size: no); Exec: 160.1 / 1369.9 / 14670.1 ms.
- T3 Mount across 1k/10k/100k: 61.0 / 59.0 / 59.4 ms (grows with size: no); Exec: 28.1 / 118.4 / 1909.0 ms.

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
