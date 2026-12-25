# branch-count — 2026-12-25

**6 of 6 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, 4-PR NFS #1483+#1448+#1467+#1466, layerfs-project#423), not the Linux reference host.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-workspace-lifecycle` / `branch-count`, spec [layerfs-project#220](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/220) |
| LayerFS | `47cbcf6c4567d7705478aa56e2eeec27cc86f335`; CLI `229729bb007af4109bf3412d1f1f9dc6d0f1271e28e11ac050878aa07815e751`, daemon `158edbbabbbecb440bfd207325751a246645135c364e4e64416a421a7b09eed9`; `release` build; 4-PR NFS evaluation merge of `068bba1d61` + `#1483` (`845fac55f4`) + `#1448` (`4f6902f289`) + `#1467` (`83249e7d71`) + `#1466` (`2198ec9d8b`) ([layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423)) |
| Image | none (native `macos-host` host-process Sandbox; no container image) |
| Machine | native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Store | SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Host load | 1-minute load average 6.10 → 9.23 |
| Free disk | host 94.1 GB → 94.1 GB |
| Wall time | 55.8 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `3b067b9` (`mac/native-runner` native macOS harness); `python3 fs-workspace-lifecycle/branch-count/src/run.py --env env-nfs4.json` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| B2 | N=1 | 46.1 | 59.0 | 22.3 | 15.8 |
| B2 | N=100 | 45.2 | 56.3 | 22.6 | 16.0 |
| B2 | N=1000 | 55.4 | 57.4 | 23.1 | 16.3 |
| B4 | N=1 | 46.9 | — | — | 17.3 |
| B4 | N=100 | 43.9 | — | — | 16.4 |
| B4 | N=1000 | 58.2 | — | — | 20.1 |

### By size

A time grows with size only when the largest is more than 2× the smallest **and** more than 5 ms slower.

| Case | Phase | N=1 | N=100 | N=1000 | Grows with size? |
| --- | --- | ---: | ---: | ---: | --- |
| B2 | Mount | 46.1 | 45.2 | 55.4 | no |
| B2 | Exec | 59.0 | 56.3 | 57.4 | no |
| B2 | Commit | 22.3 | 22.6 | 23.1 | no |
| B2 | Unmount | 15.8 | 16.0 | 16.3 | no |
| B4 | Mount | 46.9 | 43.9 | 58.2 | no |
| B4 | Unmount | 17.3 | 16.4 | 20.1 | no |

## Observations

- B2 Mount across N=1/100/1000: 46.1 / 45.2 / 55.4 ms (grows: no); Commit: 22.3 / 22.6 / 23.1 ms (grows: no).
- B4 Mount across N=1/100/1000: 46.9 / 43.9 / 58.2 ms (grows: no).
- Preparation times (outside timers): B2 N=1: 0.5s, B2 N=100: 2.2s, B2 N=1000: 17.9s, B4 N=1: 0.8s, B4 N=100: 2.2s, B4 N=1000: 19.4s.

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
