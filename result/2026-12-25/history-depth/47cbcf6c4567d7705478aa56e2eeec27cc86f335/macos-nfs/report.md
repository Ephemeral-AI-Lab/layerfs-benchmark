# history-depth — 2026-12-25

**6 of 6 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, 4-PR NFS #1483+#1448+#1467+#1466, layerfs-project#423), not the Linux reference host.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-workspace-lifecycle` / `history-depth`, spec [layerfs-project#220](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/220) |
| LayerFS | `47cbcf6c4567d7705478aa56e2eeec27cc86f335`; CLI `229729bb007af4109bf3412d1f1f9dc6d0f1271e28e11ac050878aa07815e751`, daemon `158edbbabbbecb440bfd207325751a246645135c364e4e64416a421a7b09eed9`; `release` build; 4-PR NFS evaluation merge of `068bba1d61` + `#1483` (`845fac55f4`) + `#1448` (`4f6902f289`) + `#1467` (`83249e7d71`) + `#1466` (`2198ec9d8b`) ([layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423)) |
| Image | none (native `macos-host` host-process Sandbox; no container image) |
| Machine | native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Store | SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Host load | 1-minute load average 5.71 → 4.88 |
| Free disk | host 94.1 GB → 94.1 GB |
| Wall time | 31.0 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `3b067b9` (`mac/native-runner` native macOS harness); `python3 fs-workspace-lifecycle/history-depth/src/run.py --env env-nfs4.json` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| H1 | D=10 | 55.6 | 57.4 | 15.6 | 16.2 |
| H1 | D=100 | 46.4 | 59.6 | 16.3 | 16.4 |
| H1 | D=1000 | 47.8 | 71.8 | 16.7 | 16.1 |
| H2 | D=10 | 46.9 | — | — | 16.7 |
| H2 | D=100 | 47.7 | — | — | 17.4 |
| H2 | D=1000 | 46.7 | — | — | 17.5 |

### By size

A time grows with size only when the largest is more than 2× the smallest **and** more than 5 ms slower.

| Case | Phase | D=10 | D=100 | D=1000 | Grows with size? |
| --- | --- | ---: | ---: | ---: | --- |
| H1 | Mount | 55.6 | 46.4 | 47.8 | no |
| H1 | Exec | 57.4 | 59.6 | 71.8 | no |
| H1 | Commit | 15.6 | 16.3 | 16.7 | no |
| H1 | Unmount | 16.2 | 16.4 | 16.1 | no |
| H2 | Mount | 46.9 | 47.7 | 46.7 | no |
| H2 | Unmount | 16.7 | 17.4 | 17.5 | no |

## Observations

- H1 Mount across D=10/100/1000: 55.6 / 46.4 / 47.8 ms (grows: no); Commit: 15.6 / 16.3 / 16.7 ms (grows: no).
- H2 Mount across D=10/100/1000: 46.9 / 47.7 / 46.7 ms (grows: no).
- Preparation times (outside timers): H1 D=10: 0.8s, H1 D=100: 1.6s, H1 D=1000: 12.6s, H2 D=10: 0.8s, H2 D=100: 1.6s, H2 D=1000: 12.2s.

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
