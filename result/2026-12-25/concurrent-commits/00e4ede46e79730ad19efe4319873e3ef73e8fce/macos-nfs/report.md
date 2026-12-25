# concurrent-commits — 2026-12-25

**3 of 3 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, archived 14-PR legacy, layerfs-project#423), not the Linux reference host.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-workspace-lifecycle` / `concurrent-commits`, spec [layerfs-project#220](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/220) |
| LayerFS | `00e4ede46e79730ad19efe4319873e3ef73e8fce`; CLI `a77ed428e7946fe7342bdb495c05e2b3f4334d9d6eadfc637f3f82f2b308d2b6`, daemon `63a010aee1c28f65828d32c916fe8c31da5aaa17d5bdec00d49b39158350d1de`; `release` build; archived 14-PR branch `jiangkoumo/layerfs:mac-nfs-wave1-legacy` ([layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423)) |
| Image | none (native `macos-host` host-process Sandbox; no container image) |
| Machine | native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Store | SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Host load | 1-minute load average 2.35 → 2.35 |
| Free disk | host 90.7 GB → 90.7 GB |
| Wall time | 3.0 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `3b067b9` (`mac/native-runner` native macOS harness); `python3 fs-workspace-lifecycle/concurrent-commits/src/run.py --env env-legacy.json` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| W3 | K=2 | — | — | 18.4 | — |
| W3 | K=4 | — | — | 24.7 | — |
| W3 | K=8 | — | — | 26.8 | — |

### Concurrent Commits

| K | One Commit alone | Fastest | Slowest | Slowest extra wait | Extra wait ÷ one Commit |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 10.9 | 11.5 | 18.4 | 7.5 | 0.69× |
| 4 | 10.3 | 16.2 | 24.7 | 14.3 | 1.39× |
| 8 | 11.9 | 17.9 | 26.8 | 14.9 | 1.25× |

## Observations

- K=2: alone 10.9 ms, fastest 11.5 ms, slowest 18.4 ms, extra wait 7.5 ms (0.69× of one Commit).
- K=4: alone 10.3 ms, fastest 16.2 ms, slowest 24.7 ms, extra wait 14.3 ms (1.39× of one Commit).
- K=8: alone 11.9 ms, fastest 17.9 ms, slowest 26.8 ms, extra wait 14.9 ms (1.25× of one Commit).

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
