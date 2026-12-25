# large-file-edit — 2026-12-25

**10 of 10 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, 4-PR NFS #1483+#1448+#1467+#1466, layerfs-project#423), not the Linux reference host.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-workspace-one-shot` / `large-file-edit`, spec [layerfs-project#219](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/219) |
| LayerFS | `47cbcf6c4567d7705478aa56e2eeec27cc86f335`; CLI `229729bb007af4109bf3412d1f1f9dc6d0f1271e28e11ac050878aa07815e751`, daemon `158edbbabbbecb440bfd207325751a246645135c364e4e64416a421a7b09eed9`; `release` build; 4-PR NFS evaluation merge of `068bba1d61` + `#1483` (`845fac55f4`) + `#1448` (`4f6902f289`) + `#1467` (`83249e7d71`) + `#1466` (`2198ec9d8b`) ([layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423)) |
| Image | none (native `macos-host` host-process Sandbox; no container image) |
| Machine | native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Store | SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Host load | 1-minute load average 3.49 → 4.14 |
| Free disk | host 94.9 GB → 94.7 GB |
| Wall time | 8.7 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `3b067b9` (`mac/native-runner` native macOS harness); `python3 fs-workspace-one-shot/large-file-edit/src/run.py --env env-nfs4.json` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| E1 | 1 MiB | 45.8 | 20.6 | 12.8 | 15.8 |
| E1 | 100 MiB | 46.9 | 21.8 | 14.1 | 15.4 |
| E2 | 1 MiB | 43.3 | 21.9 | 11.8 | 14.6 |
| E2 | 100 MiB | 43.8 | 20.0 | 13.1 | 15.1 |
| E3 | 1 MiB | 45.3 | 45.0 | 13.9 | 16.1 |
| E3 | 100 MiB | 46.3 | 1880.0 | 154.5 | 42.1 |
| E4 | 1 MiB | 44.0 | 42.2 | 13.8 | 15.4 |
| E4 | 100 MiB | 42.6 | 1819.0 | 147.5 | 41.5 |
| E5 | 1 MiB | 46.4 | 18.5 | 11.7 | 15.1 |
| E5 | 100 MiB | 44.6 | 17.8 | 11.7 | 15.2 |

## Observations

- E1 Commit: 1 MiB 12.8 ms vs 100 MiB 14.1 ms (Exec: 20.6 ms vs 21.8 ms).
- E2 Commit: 1 MiB 11.8 ms vs 100 MiB 13.1 ms (Exec: 21.9 ms vs 20.0 ms).
- E5 Commit: 1 MiB 11.7 ms vs 100 MiB 11.7 ms (Exec: 18.5 ms vs 17.8 ms).
- E3 full-file editor save Exec: 1 MiB 45.0 ms vs 100 MiB 1880.0 ms (Commit: 13.9 ms vs 154.5 ms).
- E4 full-file editor save Exec: 1 MiB 42.2 ms vs 100 MiB 1819.0 ms (Commit: 13.8 ms vs 147.5 ms).

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Machine: native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)); timings are diagnostics with uncontrolled caches (INELIGIBLE).
- One sample per row, executed serially on independent per-row Stores; read-only input folders (`big` + `patch`) reused before `project init`.
- Persistence & comparison context: SQLite `normal` profile (`WAL`, `synchronous=NORMAL`), `Durable: NOT_RUN` (disabled by owner until explicit reauthorization), `n=1` per row; part of the 3-arm macOS native NFS comparison (`upstream` `068bba1d61` vs 4-PR `47cbcf6c45` vs archived 14-PR `00e4ede46e`) summarized in [layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423).

## Cleanup

COMPLETE
