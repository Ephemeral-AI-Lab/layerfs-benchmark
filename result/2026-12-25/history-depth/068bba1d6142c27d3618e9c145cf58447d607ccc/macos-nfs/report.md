# history-depth — 2026-12-25

**6 of 6 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, upstream main, layerfs-project#423), not the Linux reference host.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-workspace-lifecycle` / `history-depth`, spec [layerfs-project#220](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/220) |
| LayerFS | `068bba1d6142c27d3618e9c145cf58447d607ccc`; CLI `7f967a00fd08b64c44160d1e19f1d7f8eddca29a1c1b82bf40865014f00860ab`, daemon `ec271a67e0cc2a4ae7625db8948241e4ba1d743b15dc4ed0b5a503fb6bafc63f`; `release` build; `Ephemeral-AI-Lab/layerfs` `main` ([layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423)) |
| Image | none (native `macos-host` host-process Sandbox; no container image) |
| Machine | native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Store | SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Host load | 1-minute load average 3.17 → 2.84 |
| Free disk | host 97.7 GB → 97.7 GB |
| Wall time | 30.2 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `3b067b9` (`mac/native-runner` native macOS harness); `python3 fs-workspace-lifecycle/history-depth/src/run.py --env env-upstream.json` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| H1 | D=10 | 67.1 | 56.9 | 15.8 | 20.9 |
| H1 | D=100 | 59.0 | 58.0 | 16.1 | 20.3 |
| H1 | D=1000 | 62.0 | 69.2 | 16.8 | 20.9 |
| H2 | D=10 | 62.0 | — | — | 23.6 |
| H2 | D=100 | 61.0 | — | — | 26.3 |
| H2 | D=1000 | 58.5 | — | — | 20.1 |

### By size

A time grows with size only when the largest is more than 2× the smallest **and** more than 5 ms slower.

| Case | Phase | D=10 | D=100 | D=1000 | Grows with size? |
| --- | --- | ---: | ---: | ---: | --- |
| H1 | Mount | 67.1 | 59.0 | 62.0 | no |
| H1 | Exec | 56.9 | 58.0 | 69.2 | no |
| H1 | Commit | 15.8 | 16.1 | 16.8 | no |
| H1 | Unmount | 20.9 | 20.3 | 20.9 | no |
| H2 | Mount | 62.0 | 61.0 | 58.5 | no |
| H2 | Unmount | 23.6 | 26.3 | 20.1 | no |

## Observations

- H1 Mount across D=10/100/1000: 67.1 / 59.0 / 62.0 ms (grows: no); Commit: 15.8 / 16.1 / 16.8 ms (grows: no).
- H2 Mount across D=10/100/1000: 62.0 / 61.0 / 58.5 ms (grows: no).
- Preparation times (outside timers): H1 D=10: 0.6s, H1 D=100: 1.7s, H1 D=1000: 12.1s, H2 D=10: 0.6s, H2 D=100: 1.6s, H2 D=1000: 11.9s.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Machine: native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)); timings are diagnostics with uncontrolled caches (INELIGIBLE).
- D=1000 rows declare up to 300 s Store preparation budget.
- Persistence & comparison context: SQLite `normal` profile (`WAL`, `synchronous=NORMAL`), `Durable: NOT_RUN` (disabled by owner until explicit reauthorization), `n=1` per row; part of the 3-arm macOS native NFS comparison (`upstream` `068bba1d61` vs 4-PR `47cbcf6c45` vs archived 14-PR `00e4ede46e`) summarized in [layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423).

## Cleanup

COMPLETE
