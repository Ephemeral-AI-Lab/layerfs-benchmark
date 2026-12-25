# repeat-cycles — 2026-12-25

**2 of 2 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, archived 14-PR legacy, layerfs-project#423), not the Linux reference host.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-workspace-lifecycle` / `repeat-cycles`, spec [layerfs-project#220](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/220) |
| LayerFS | `00e4ede46e79730ad19efe4319873e3ef73e8fce`; CLI `a77ed428e7946fe7342bdb495c05e2b3f4334d9d6eadfc637f3f82f2b308d2b6`, daemon `63a010aee1c28f65828d32c916fe8c31da5aaa17d5bdec00d49b39158350d1de`; `release` build; archived 14-PR branch `jiangkoumo/layerfs:mac-nfs-wave1-legacy` ([layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423)) |
| Image | none (native `macos-host` host-process Sandbox; no container image) |
| Machine | native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Store | SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Host load | 1-minute load average 2.77 → 3.27 |
| Free disk | host 90.7 GB → 90.7 GB |
| Wall time | 3.1 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `3b067b9` (`mac/native-runner` native macOS harness); `python3 fs-workspace-lifecycle/repeat-cycles/src/run.py --env env-legacy.json` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| W1 | 20 cycles, total | 493.6 | 274.2 | 204.9 | 268.2 |
| W2 | 20 cycles, total | 43.6 | 258.5 | 209.7 | 14.0 |

Each time above is the sum over all cycles, not one call; the Cycles tables give each call.

### Cycles

#### W1

| Cycle | Mount | Exec | Commit | Unmount |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 51.7 | 15.8 | 11.3 | 13.8 |
| 2 | 22.4 | 13.5 | 10.0 | 13.4 |
| 3 | 23.5 | 13.2 | 9.7 | 13.4 |
| 4 | 22.8 | 13.6 | 11.1 | 13.4 |
| 5 | 23.8 | 13.5 | 10.6 | 13.9 |
| 6 | 23.3 | 13.5 | 9.7 | 12.9 |
| 7 | 22.5 | 13.6 | 9.8 | 13.2 |
| 8 | 24.2 | 13.7 | 10.3 | 13.1 |
| 9 | 21.9 | 13.8 | 9.9 | 13.2 |
| 10 | 22.1 | 13.3 | 9.7 | 14.0 |
| 11 | 24.4 | 14.0 | 10.1 | 13.5 |
| 12 | 22.7 | 13.2 | 9.6 | 13.0 |
| 13 | 23.6 | 14.0 | 9.5 | 13.1 |
| 14 | 23.6 | 14.0 | 9.8 | 13.1 |
| 15 | 23.9 | 13.9 | 10.1 | 13.0 |
| 16 | 22.5 | 13.6 | 10.0 | 12.9 |
| 17 | 23.3 | 13.6 | 10.0 | 13.2 |
| 18 | 24.3 | 13.5 | 9.5 | 13.2 |
| 19 | 23.7 | 13.2 | 9.8 | 13.6 |
| 20 | 23.6 | 13.8 | 14.4 | 15.6 |

Cycle 20 against cycle 2: Mount: 23.6 ms vs 22.4 ms; Exec: 13.8 ms vs 13.5 ms; Commit: 14.4 ms vs 10.0 ms; Unmount: 15.6 ms vs 13.4 ms.

#### W2

| Cycle | Mount | Exec | Commit | Unmount |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 43.6 | 16.0 | 10.3 | — |
| 2 | — | 11.7 | 9.5 | — |
| 3 | — | 12.7 | 9.8 | — |
| 4 | — | 12.0 | 10.1 | — |
| 5 | — | 12.5 | 10.8 | — |
| 6 | — | 13.2 | 12.2 | — |
| 7 | — | 13.7 | 11.2 | — |
| 8 | — | 15.7 | 11.8 | — |
| 9 | — | 17.4 | 12.8 | — |
| 10 | — | 12.3 | 9.7 | — |
| 11 | — | 12.1 | 10.2 | — |
| 12 | — | 12.6 | 9.9 | — |
| 13 | — | 11.9 | 10.3 | — |
| 14 | — | 12.1 | 10.3 | — |
| 15 | — | 12.2 | 10.2 | — |
| 16 | — | 12.4 | 10.5 | — |
| 17 | — | 12.1 | 10.7 | — |
| 18 | — | 12.0 | 9.9 | — |
| 19 | — | 12.0 | 9.7 | — |
| 20 | — | 12.0 | 9.7 | 14.0 |

Cycle 20 against cycle 2: Exec: 12.0 ms vs 11.7 ms; Commit: 9.7 ms vs 9.5 ms; Unmount: 14.0 ms vs — ms.

## Observations

- W1 cycle 20 vs cycle 2: Exec 13.8 vs 13.5 ms, Commit 14.4 vs 10.0 ms, Mount 23.6 vs 22.4 ms, Unmount 15.6 vs 13.4 ms.
- W2 cycle 20 vs cycle 2: Exec 12.0 vs 11.7 ms, Commit 9.7 vs 9.5 ms.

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
