# repeat-cycles — 2026-12-25

**2 of 2 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, 4-PR NFS #1483+#1448+#1467+#1466, layerfs-project#423), not the Linux reference host.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-workspace-lifecycle` / `repeat-cycles`, spec [layerfs-project#220](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/220) |
| LayerFS | `47cbcf6c4567d7705478aa56e2eeec27cc86f335`; CLI `229729bb007af4109bf3412d1f1f9dc6d0f1271e28e11ac050878aa07815e751`, daemon `158edbbabbbecb440bfd207325751a246645135c364e4e64416a421a7b09eed9`; `release` build; 4-PR NFS evaluation merge of `068bba1d61` + `#1483` (`845fac55f4`) + `#1448` (`4f6902f289`) + `#1467` (`83249e7d71`) + `#1466` (`2198ec9d8b`) ([layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423)) |
| Image | none (native `macos-host` host-process Sandbox; no container image) |
| Machine | native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Store | SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Host load | 1-minute load average 4.62 → 4.49 |
| Free disk | host 94.1 GB → 94.1 GB |
| Wall time | 3.1 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `3b067b9` (`mac/native-runner` native macOS harness); `python3 fs-workspace-lifecycle/repeat-cycles/src/run.py --env env-nfs4.json` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| W1 | 20 cycles, total | 529.7 | 315.2 | 224.0 | 303.9 |
| W2 | 20 cycles, total | 46.7 | 287.4 | 230.1 | 15.6 |

Each time above is the sum over all cycles, not one call; the Cycles tables give each call.

### Cycles

#### W1

| Cycle | Mount | Exec | Commit | Unmount |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 55.9 | 17.7 | 13.0 | 15.4 |
| 2 | 24.1 | 14.7 | 10.9 | 14.9 |
| 3 | 25.0 | 15.3 | 10.7 | 14.9 |
| 4 | 27.2 | 15.0 | 12.6 | 15.0 |
| 5 | 24.7 | 15.4 | 10.6 | 14.9 |
| 6 | 24.3 | 15.2 | 10.8 | 15.5 |
| 7 | 24.4 | 16.0 | 11.0 | 15.0 |
| 8 | 24.8 | 14.9 | 10.7 | 14.7 |
| 9 | 24.6 | 15.2 | 10.7 | 15.1 |
| 10 | 24.9 | 15.3 | 11.1 | 15.3 |
| 11 | 25.0 | 15.3 | 10.4 | 14.8 |
| 12 | 23.0 | 14.9 | 10.6 | 14.6 |
| 13 | 24.4 | 15.5 | 10.7 | 14.9 |
| 14 | 24.9 | 15.1 | 10.8 | 14.9 |
| 15 | 24.7 | 15.6 | 11.7 | 15.2 |
| 16 | 23.8 | 15.1 | 11.7 | 15.6 |
| 17 | 30.8 | 21.2 | 11.9 | 16.4 |
| 18 | 25.5 | 15.6 | 11.4 | 15.6 |
| 19 | 24.5 | 16.6 | 11.6 | 15.3 |
| 20 | 23.2 | 15.6 | 10.9 | 15.9 |

Cycle 20 against cycle 2: Mount: 23.2 ms vs 24.1 ms; Exec: 15.6 ms vs 14.7 ms; Commit: 10.9 ms vs 10.9 ms; Unmount: 15.9 ms vs 14.9 ms.

#### W2

| Cycle | Mount | Exec | Commit | Unmount |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 46.7 | 17.0 | 12.2 | — |
| 2 | — | 14.2 | 10.8 | — |
| 3 | — | 14.4 | 10.9 | — |
| 4 | — | 13.9 | 11.1 | — |
| 5 | — | 14.1 | 11.1 | — |
| 6 | — | 14.2 | 11.0 | — |
| 7 | — | 14.1 | 10.7 | — |
| 8 | — | 14.0 | 16.2 | — |
| 9 | — | 14.6 | 11.1 | — |
| 10 | — | 14.1 | 11.3 | — |
| 11 | — | 14.0 | 11.3 | — |
| 12 | — | 14.9 | 11.9 | — |
| 13 | — | 14.3 | 11.4 | — |
| 14 | — | 14.2 | 11.8 | — |
| 15 | — | 14.0 | 11.2 | — |
| 16 | — | 14.2 | 11.3 | — |
| 17 | — | 14.6 | 11.4 | — |
| 18 | — | 14.0 | 11.2 | — |
| 19 | — | 14.1 | 11.1 | — |
| 20 | — | 14.4 | 11.0 | 15.6 |

Cycle 20 against cycle 2: Exec: 14.4 ms vs 14.2 ms; Commit: 11.0 ms vs 10.8 ms; Unmount: 15.6 ms vs — ms.

## Observations

- W1 cycle 20 vs cycle 2: Exec 15.6 vs 14.7 ms, Commit 10.9 vs 10.9 ms, Mount 23.2 vs 24.1 ms, Unmount 15.9 vs 14.9 ms.
- W2 cycle 20 vs cycle 2: Exec 14.4 vs 14.2 ms, Commit 11.0 vs 10.8 ms.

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
