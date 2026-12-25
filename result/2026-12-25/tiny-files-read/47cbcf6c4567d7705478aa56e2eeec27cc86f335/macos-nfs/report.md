# tiny-files-read — 2026-12-25

**8 of 9 rows ran; 1 failed; all times are diagnostics; macOS native NFS (Apple M2, 4-PR NFS #1483+#1448+#1467+#1466, layerfs-project#423), not the Linux reference host.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-workspace-one-shot` / `tiny-files-read`, spec [layerfs-project#219](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/219) |
| LayerFS | `47cbcf6c4567d7705478aa56e2eeec27cc86f335`; CLI `229729bb007af4109bf3412d1f1f9dc6d0f1271e28e11ac050878aa07815e751`, daemon `158edbbabbbecb440bfd207325751a246645135c364e4e64416a421a7b09eed9`; `release` build; 4-PR NFS evaluation merge of `068bba1d61` + `#1483` (`845fac55f4`) + `#1448` (`4f6902f289`) + `#1467` (`83249e7d71`) + `#1466` (`2198ec9d8b`) ([layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423)) |
| Image | none (native `macos-host` host-process Sandbox; no container image) |
| Machine | native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Store | SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Host load | 1-minute load average 3.93 → 4.69 |
| Free disk | host 94.7 GB → 94.2 GB |
| Wall time | 83.6 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `3b067b9` (`mac/native-runner` native macOS harness); `python3 fs-workspace-one-shot/tiny-files-read/src/run.py --env env-nfs4.json` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| T1 | 1k | 46.4 | 1097.7 | 10.5 | 21.1 |
| T1 | 10k | 45.5 | 10662.6 | 11.8 | 36.0 |
| T1 | 100k | failed | — | — | — |
| T2 | 1k | 45.8 | 161.9 | 10.7 | 24.2 |
| T2 | 10k | 47.3 | 1282.6 | 12.0 | 89.3 |
| T2 | 100k | 47.6 | 13581.7 | 25.0 | 700.2 |
| T3 | 1k | 46.6 | 31.4 | 10.0 | 15.9 |
| T3 | 10k | 44.4 | 120.1 | 12.1 | 31.9 |
| T3 | 100k | 48.2 | 1940.3 | 23.2 | 187.3 |

### By size

A time grows with size only when the largest is more than 2× the smallest **and** more than 5 ms slower.

| Case | Phase | 1k | 10k | 100k | Grows with size? |
| --- | --- | ---: | ---: | ---: | --- |
| T1 | Mount | 46.4 | 45.5 | — | no |
| T1 | Exec | 1097.7 | 10662.6 | — | yes |
| T1 | Commit | 10.5 | 11.8 | — | no |
| T1 | Unmount | 21.1 | 36.0 | — | no |
| T2 | Mount | 45.8 | 47.3 | 47.6 | no |
| T2 | Exec | 161.9 | 1282.6 | 13581.7 | yes |
| T2 | Commit | 10.7 | 12.0 | 25.0 | yes |
| T2 | Unmount | 24.2 | 89.3 | 700.2 | yes |
| T3 | Mount | 46.6 | 44.4 | 48.2 | no |
| T3 | Exec | 31.4 | 120.1 | 1940.3 | yes |
| T3 | Commit | 10.0 | 12.1 | 23.2 | yes |
| T3 | Unmount | 15.9 | 31.9 | 187.3 | yes |

## Observations

- T1 Mount across 1k/10k/100k: 46.4 / 45.5 / — ms (grows with size: no); Exec: 1097.7 / 10662.6 / — ms.
- T2 Mount across 1k/10k/100k: 45.8 / 47.3 / 47.6 ms (grows with size: no); Exec: 161.9 / 1282.6 / 13581.7 ms.
- T3 Mount across 1k/10k/100k: 46.6 / 44.4 / 48.2 ms (grows with size: no); Exec: 31.4 / 120.1 / 1940.3 ms.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| T1 | 100k | failed: exit -1 | workspace exec: timeout after 25s |

## Limitations

- Machine: native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)); timings are diagnostics with uncontrolled caches (INELIGIBLE).
- 100k rows declare up to 300 s Store preparation budget and 25 s row execution budget; read-only host input trees reused across independent per-row Stores.
- Persistence & comparison context: SQLite `normal` profile (`WAL`, `synchronous=NORMAL`), `Durable: NOT_RUN` (disabled by owner until explicit reauthorization), `n=1` per row; part of the 3-arm macOS native NFS comparison (`upstream` `068bba1d61` vs 4-PR `47cbcf6c45` vs archived 14-PR `00e4ede46e`) summarized in [layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423).

## Cleanup

COMPLETE
