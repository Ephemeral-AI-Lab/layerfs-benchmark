# repeat-cycles — 2026-12-25

**2 of 2 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, upstream main, layerfs-project#423), not the Linux reference host.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-workspace-lifecycle` / `repeat-cycles`, spec [layerfs-project#220](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/220) |
| LayerFS | `068bba1d6142c27d3618e9c145cf58447d607ccc`; CLI `7f967a00fd08b64c44160d1e19f1d7f8eddca29a1c1b82bf40865014f00860ab`, daemon `ec271a67e0cc2a4ae7625db8948241e4ba1d743b15dc4ed0b5a503fb6bafc63f`; `release` build; `Ephemeral-AI-Lab/layerfs` `main` ([layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423)) |
| Image | none (native `macos-host` host-process Sandbox; no container image) |
| Machine | native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Store | SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Host load | 1-minute load average 2.63 → 2.66 |
| Free disk | host 97.7 GB → 97.7 GB |
| Wall time | 3.8 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `3b067b9` (`mac/native-runner` native macOS harness); `python3 fs-workspace-lifecycle/repeat-cycles/src/run.py --env env-upstream.json` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| W1 | 20 cycles, total | 824.6 | 326.7 | 288.3 | 440.5 |
| W2 | 20 cycles, total | 61.2 | 303.2 | 242.3 | 20.4 |

Each time above is the sum over all cycles, not one call; the Cycles tables give each call.

### Cycles

#### W1

| Cycle | Mount | Exec | Commit | Unmount |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 71.9 | 16.4 | 13.0 | 18.6 |
| 2 | 41.9 | 14.8 | 11.0 | 20.0 |
| 3 | 38.8 | 17.1 | 14.0 | 25.5 |
| 4 | 34.5 | 15.1 | 11.0 | 23.2 |
| 5 | 41.1 | 14.8 | 11.1 | 22.8 |
| 6 | 37.4 | 14.9 | 10.7 | 19.9 |
| 7 | 34.5 | 14.7 | 11.5 | 19.7 |
| 8 | 40.7 | 14.7 | 10.8 | 20.2 |
| 9 | 39.0 | 14.5 | 10.9 | 18.4 |
| 10 | 33.7 | 14.9 | 10.7 | 17.4 |
| 11 | 37.9 | 16.2 | 11.0 | 23.5 |
| 12 | 39.7 | 15.4 | 12.1 | 20.3 |
| 13 | 39.6 | 21.2 | 36.9 | 28.9 |
| 14 | 47.8 | 18.7 | 13.2 | 21.2 |
| 15 | 40.0 | 20.2 | 35.1 | 38.3 |
| 16 | 40.9 | 17.9 | 15.6 | 22.2 |
| 17 | 41.4 | 15.7 | 13.5 | 19.6 |
| 18 | 42.2 | 16.5 | 12.0 | 19.9 |
| 19 | 42.0 | 16.3 | 12.1 | 20.2 |
| 20 | 39.8 | 16.9 | 12.1 | 20.9 |

Cycle 20 against cycle 2: Mount: 39.8 ms vs 41.9 ms; Exec: 16.9 ms vs 14.8 ms; Commit: 12.1 ms vs 11.0 ms; Unmount: 20.9 ms vs 20.0 ms.

#### W2

| Cycle | Mount | Exec | Commit | Unmount |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 61.2 | 17.1 | 13.3 | — |
| 2 | — | 14.8 | 12.5 | — |
| 3 | — | 15.2 | 11.3 | — |
| 4 | — | 13.8 | 11.2 | — |
| 5 | — | 15.1 | 12.6 | — |
| 6 | — | 15.0 | 11.1 | — |
| 7 | — | 14.3 | 11.4 | — |
| 8 | — | 16.9 | 18.6 | — |
| 9 | — | 18.8 | 12.4 | — |
| 10 | — | 14.6 | 12.0 | — |
| 11 | — | 15.3 | 12.0 | — |
| 12 | — | 14.6 | 11.1 | — |
| 13 | — | 14.8 | 11.3 | — |
| 14 | — | 14.0 | 11.0 | — |
| 15 | — | 14.9 | 11.9 | — |
| 16 | — | 15.2 | 12.7 | — |
| 17 | — | 14.9 | 11.6 | — |
| 18 | — | 14.4 | 11.7 | — |
| 19 | — | 14.9 | 11.2 | — |
| 20 | — | 14.8 | 11.5 | 20.4 |

Cycle 20 against cycle 2: Exec: 14.8 ms vs 14.8 ms; Commit: 11.5 ms vs 12.5 ms; Unmount: 20.4 ms vs — ms.

## Observations

- W1 cycle 20 vs cycle 2: Exec 16.9 vs 14.8 ms, Commit 12.1 vs 11.0 ms, Mount 39.8 vs 41.9 ms, Unmount 20.9 vs 20.0 ms.
- W2 cycle 20 vs cycle 2: Exec 14.8 vs 14.8 ms, Commit 11.5 vs 12.5 ms.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Machine: native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)); timings are diagnostics with uncontrolled caches (INELIGIBLE).
- W1 declares a 25 s total budget for 20 open/edit/commit/close cycles; W2 uses a 15 s budget.
- Persistence & comparison context: SQLite `normal` profile (`WAL`, `synchronous=NORMAL`), `Durable: NOT_RUN` (disabled by owner until explicit reauthorization), `n=1` per row; part of the 3-arm macOS native NFS comparison (`upstream` `068bba1d61` vs 4-PR `47cbcf6c45` vs archived 14-PR `00e4ede46e`) summarized in [layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423).

## Cleanup

COMPLETE
