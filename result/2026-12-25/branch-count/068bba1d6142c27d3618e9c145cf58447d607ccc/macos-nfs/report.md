# branch-count — 2026-12-25

**6 of 6 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, upstream main, layerfs-project#423), not the Linux reference host.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-workspace-lifecycle` / `branch-count`, spec [layerfs-project#220](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/220) |
| LayerFS | `068bba1d6142c27d3618e9c145cf58447d607ccc`; CLI `7f967a00fd08b64c44160d1e19f1d7f8eddca29a1c1b82bf40865014f00860ab`, daemon `ec271a67e0cc2a4ae7625db8948241e4ba1d743b15dc4ed0b5a503fb6bafc63f`; `release` build; `Ephemeral-AI-Lab/layerfs` `main` ([layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423)) |
| Image | none (native `macos-host` host-process Sandbox; no container image) |
| Machine | native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Store | SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Host load | 1-minute load average 3.40 → 3.36 |
| Free disk | host 97.7 GB → 97.7 GB |
| Wall time | 53.9 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `3b067b9` (`mac/native-runner` native macOS harness); `python3 fs-workspace-lifecycle/branch-count/src/run.py --env env-upstream.json` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| B2 | N=1 | 58.6 | 61.5 | 23.3 | 20.5 |
| B2 | N=100 | 56.6 | 57.0 | 27.0 | 24.9 |
| B2 | N=1000 | 68.0 | 56.6 | 22.7 | 20.5 |
| B4 | N=1 | 60.1 | — | — | 18.2 |
| B4 | N=100 | 61.7 | — | — | 20.3 |
| B4 | N=1000 | 61.8 | — | — | 18.2 |

### By size

A time grows with size only when the largest is more than 2× the smallest **and** more than 5 ms slower.

| Case | Phase | N=1 | N=100 | N=1000 | Grows with size? |
| --- | --- | ---: | ---: | ---: | --- |
| B2 | Mount | 58.6 | 56.6 | 68.0 | no |
| B2 | Exec | 61.5 | 57.0 | 56.6 | no |
| B2 | Commit | 23.3 | 27.0 | 22.7 | no |
| B2 | Unmount | 20.5 | 24.9 | 20.5 | no |
| B4 | Mount | 60.1 | 61.7 | 61.8 | no |
| B4 | Unmount | 18.2 | 20.3 | 18.2 | no |

## Observations

- B2 Mount across N=1/100/1000: 58.6 / 56.6 / 68.0 ms (grows: no); Commit: 23.3 / 27.0 / 22.7 ms (grows: no).
- B4 Mount across N=1/100/1000: 60.1 / 61.7 / 61.8 ms (grows: no).
- Preparation times (outside timers): B2 N=1: 0.5s, B2 N=100: 2.2s, B2 N=1000: 17.6s, B4 N=1: 0.5s, B4 N=100: 2.2s, B4 N=1000: 17.9s.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Machine: native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)); timings are diagnostics with uncontrolled caches (INELIGIBLE).
- N=1000 rows declare up to 300 s Store preparation budget.
- Persistence & comparison context: SQLite `normal` profile (`WAL`, `synchronous=NORMAL`), `Durable: NOT_RUN` (disabled by owner until explicit reauthorization), `n=1` per row; part of the 3-arm macOS native NFS comparison (`upstream` `068bba1d61` vs 4-PR `47cbcf6c45` vs archived 14-PR `00e4ede46e`) summarized in [layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423).

## Cleanup

COMPLETE
