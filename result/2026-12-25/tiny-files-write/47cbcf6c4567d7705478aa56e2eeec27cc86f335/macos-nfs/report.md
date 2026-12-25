# tiny-files-write — 2026-12-25

**8 of 8 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, 4-PR NFS #1483+#1448+#1467+#1466, layerfs-project#423), not the Linux reference host.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-workspace-one-shot` / `tiny-files-write`, spec [layerfs-project#219](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/219) |
| LayerFS | `47cbcf6c4567d7705478aa56e2eeec27cc86f335`; CLI `229729bb007af4109bf3412d1f1f9dc6d0f1271e28e11ac050878aa07815e751`, daemon `158edbbabbbecb440bfd207325751a246645135c364e4e64416a421a7b09eed9`; `release` build; 4-PR NFS evaluation merge of `068bba1d61` + `#1483` (`845fac55f4`) + `#1448` (`4f6902f289`) + `#1467` (`83249e7d71`) + `#1466` (`2198ec9d8b`) ([layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423)) |
| Image | none (native `macos-host` host-process Sandbox; no container image) |
| Machine | native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Store | SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Host load | 1-minute load average 3.87 → 7.10 |
| Free disk | host 94.2 GB → 94.2 GB |
| Wall time | 48.4 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `3b067b9` (`mac/native-runner` native macOS harness); `python3 fs-workspace-one-shot/tiny-files-write/src/run.py --env env-nfs4.json` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| T4 | 1k | 45.6 | 25.6 | 14.1 | 15.4 |
| T4 | 10k | 45.8 | 24.3 | 13.1 | 14.9 |
| T4 | 100k | 49.3 | 23.3 | 13.8 | 15.2 |
| T5 | 1k | 47.6 | 581.0 | 75.8 | 31.7 |
| T5 | 10k | 44.9 | 5367.2 | 516.0 | 168.0 |
| T6 | 1k | 47.2 | 229.6 | 31.5 | 15.5 |
| T6 | 10k | 45.6 | 2418.5 | 205.9 | 20.2 |
| T6 | 100k | 50.1 | 20780.6 | 1829.9 | 34.3 |

### By size

A time grows with size only when the largest is more than 2× the smallest **and** more than 5 ms slower.

| Case | Phase | 1k | 10k | 100k | Grows with size? |
| --- | --- | ---: | ---: | ---: | --- |
| T4 | Mount | 45.6 | 45.8 | 49.3 | no |
| T4 | Exec | 25.6 | 24.3 | 23.3 | no |
| T4 | Commit | 14.1 | 13.1 | 13.8 | no |
| T4 | Unmount | 15.4 | 14.9 | 15.2 | no |
| T5 | Mount | 47.6 | 44.9 | — | no |
| T5 | Exec | 581.0 | 5367.2 | — | yes |
| T5 | Commit | 75.8 | 516.0 | — | yes |
| T5 | Unmount | 31.7 | 168.0 | — | yes |
| T6 | Mount | 47.2 | 45.6 | 50.1 | no |
| T6 | Exec | 229.6 | 2418.5 | 20780.6 | yes |
| T6 | Commit | 31.5 | 205.9 | 1829.9 | yes |
| T6 | Unmount | 15.5 | 20.2 | 34.3 | yes |

## Observations

- T4 Commit across 1k/10k/100k: 14.1 / 13.1 / 13.8 ms (grows with size: no); Mount: 45.6 / 45.8 / 49.3 ms.
- T5 (1k created in empty Workspace): Exec 581.0 ms, Commit 75.8 ms, Unmount 31.7 ms.
- T5 (10k created in empty Workspace): Exec 5367.2 ms, Commit 516.0 ms, Unmount 168.0 ms.
- T6 (delete all files) Commit across 1k/10k/100k: 31.5 / 205.9 / 1829.9 ms; Unmount: 15.5 / 20.2 / 34.3 ms.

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
