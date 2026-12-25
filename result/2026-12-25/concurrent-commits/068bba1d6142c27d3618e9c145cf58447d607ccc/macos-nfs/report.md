# concurrent-commits — 2026-12-25

**3 of 3 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, upstream main, layerfs-project#423), not the Linux reference host.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-workspace-lifecycle` / `concurrent-commits`, spec [layerfs-project#220](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/220) |
| LayerFS | `068bba1d6142c27d3618e9c145cf58447d607ccc`; CLI `7f967a00fd08b64c44160d1e19f1d7f8eddca29a1c1b82bf40865014f00860ab`, daemon `ec271a67e0cc2a4ae7625db8948241e4ba1d743b15dc4ed0b5a503fb6bafc63f`; `release` build; `Ephemeral-AI-Lab/layerfs` `main` ([layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423)) |
| Image | none (native `macos-host` host-process Sandbox; no container image) |
| Machine | native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Store | SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Host load | 1-minute load average 3.43 → 3.80 |
| Free disk | host 97.7 GB → 97.7 GB |
| Wall time | 3.3 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `3b067b9` (`mac/native-runner` native macOS harness); `python3 fs-workspace-lifecycle/concurrent-commits/src/run.py --env env-upstream.json` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| W3 | K=2 | — | — | 19.6 | — |
| W3 | K=4 | — | — | 16.3 | — |
| W3 | K=8 | — | — | 25.0 | — |

### Concurrent Commits

| K | One Commit alone | Fastest | Slowest | Slowest extra wait | Extra wait ÷ one Commit |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 13.4 | 11.6 | 19.6 | 6.2 | 0.47× |
| 4 | 12.3 | 13.3 | 16.3 | 4.0 | 0.32× |
| 8 | 11.9 | 18.4 | 25.0 | 13.1 | 1.10× |

## Observations

- K=2: alone 13.4 ms, fastest 11.6 ms, slowest 19.6 ms, extra wait 6.2 ms (0.47× of one Commit).
- K=4: alone 12.3 ms, fastest 13.3 ms, slowest 16.3 ms, extra wait 4.0 ms (0.32× of one Commit).
- K=8: alone 11.9 ms, fastest 18.4 ms, slowest 25.0 ms, extra wait 13.1 ms (1.10× of one Commit).

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Machine: native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)); timings are diagnostics with uncontrolled caches (INELIGIBLE).
- Each K value runs on its own Store and Sandbox; K commit CLI calls are launched simultaneously behind a thread barrier.
- Persistence & comparison context: SQLite `normal` profile (`WAL`, `synchronous=NORMAL`), `Durable: NOT_RUN` (disabled by owner until explicit reauthorization), `n=1` per row; part of the 3-arm macOS native NFS comparison (`upstream` `068bba1d61` vs 4-PR `47cbcf6c45` vs archived 14-PR `00e4ede46e`) summarized in [layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423).

## Cleanup

COMPLETE
