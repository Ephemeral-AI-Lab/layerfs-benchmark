# tiny-files-write — 2026-12-25

**8 of 8 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, upstream main, layerfs-project#423), not the Linux reference host.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-workspace-one-shot` / `tiny-files-write`, spec [layerfs-project#219](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/219) |
| LayerFS | `068bba1d6142c27d3618e9c145cf58447d607ccc`; CLI `7f967a00fd08b64c44160d1e19f1d7f8eddca29a1c1b82bf40865014f00860ab`, daemon `ec271a67e0cc2a4ae7625db8948241e4ba1d743b15dc4ed0b5a503fb6bafc63f`; `release` build; `Ephemeral-AI-Lab/layerfs` `main` ([layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423)) |
| Image | none (native `macos-host` host-process Sandbox; no container image) |
| Machine | native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Store | SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Host load | 1-minute load average 4.80 → 4.28 |
| Free disk | host 97.7 GB → 97.8 GB |
| Wall time | 47.1 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `3b067b9` (`mac/native-runner` native macOS harness); `python3 fs-workspace-one-shot/tiny-files-write/src/run.py --env env-upstream.json` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| T4 | 1k | 55.1 | 25.3 | 16.0 | 21.1 |
| T4 | 10k | 67.0 | 21.2 | 15.1 | 20.0 |
| T4 | 100k | 65.4 | 23.0 | 14.0 | 20.4 |
| T5 | 1k | 60.5 | 568.8 | 73.4 | 43.6 |
| T5 | 10k | 69.7 | 5503.2 | 530.2 | 163.1 |
| T6 | 1k | 61.2 | 215.1 | 29.5 | 19.0 |
| T6 | 10k | 57.0 | 2046.2 | 171.5 | 22.3 |
| T6 | 100k | 67.4 | 20779.8 | 1936.1 | 40.8 |

### By size

A time grows with size only when the largest is more than 2× the smallest **and** more than 5 ms slower.

| Case | Phase | 1k | 10k | 100k | Grows with size? |
| --- | --- | ---: | ---: | ---: | --- |
| T4 | Mount | 55.1 | 67.0 | 65.4 | no |
| T4 | Exec | 25.3 | 21.2 | 23.0 | no |
| T4 | Commit | 16.0 | 15.1 | 14.0 | no |
| T4 | Unmount | 21.1 | 20.0 | 20.4 | no |
| T5 | Mount | 60.5 | 69.7 | — | no |
| T5 | Exec | 568.8 | 5503.2 | — | yes |
| T5 | Commit | 73.4 | 530.2 | — | yes |
| T5 | Unmount | 43.6 | 163.1 | — | yes |
| T6 | Mount | 61.2 | 57.0 | 67.4 | no |
| T6 | Exec | 215.1 | 2046.2 | 20779.8 | yes |
| T6 | Commit | 29.5 | 171.5 | 1936.1 | yes |
| T6 | Unmount | 19.0 | 22.3 | 40.8 | yes |

## Observations

- T4 Commit across 1k/10k/100k: 16.0 / 15.1 / 14.0 ms (grows with size: no); Mount: 55.1 / 67.0 / 65.4 ms.
- T5 (1k created in empty Workspace): Exec 568.8 ms, Commit 73.4 ms, Unmount 43.6 ms.
- T5 (10k created in empty Workspace): Exec 5503.2 ms, Commit 530.2 ms, Unmount 163.1 ms.
- T6 (delete all files) Commit across 1k/10k/100k: 29.5 / 171.5 / 1936.1 ms; Unmount: 19.0 / 22.3 / 40.8 ms.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Machine: native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)); timings are diagnostics with uncontrolled caches (INELIGIBLE).
- T5 10k and all 100k rows declare a 25 s row budget; 100k rows declare up to 300 s Store preparation budget.
- Persistence & comparison context: SQLite `normal` profile (`WAL`, `synchronous=NORMAL`), `Durable: NOT_RUN` (disabled by owner until explicit reauthorization), `n=1` per row; part of the 3-arm macOS native NFS comparison (`upstream` `068bba1d61` vs 4-PR `47cbcf6c45` vs archived 14-PR `00e4ede46e`) summarized in [layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423).

## Cleanup

COMPLETE
