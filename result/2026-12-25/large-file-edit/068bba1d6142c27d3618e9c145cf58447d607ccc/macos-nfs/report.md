# large-file-edit — 2026-12-25

**10 of 10 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, upstream main, layerfs-project#423), not the Linux reference host.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-workspace-one-shot` / `large-file-edit`, spec [layerfs-project#219](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/219) |
| LayerFS | `068bba1d6142c27d3618e9c145cf58447d607ccc`; CLI `7f967a00fd08b64c44160d1e19f1d7f8eddca29a1c1b82bf40865014f00860ab`, daemon `ec271a67e0cc2a4ae7625db8948241e4ba1d743b15dc4ed0b5a503fb6bafc63f`; `release` build; `Ephemeral-AI-Lab/layerfs` `main` ([layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423)) |
| Image | none (native `macos-host` host-process Sandbox; no container image) |
| Machine | native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Store | SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Host load | 1-minute load average 11.05 → 10.32 |
| Free disk | host 98.3 GB → 98.2 GB |
| Wall time | 9.2 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `3b067b9` (`mac/native-runner` native macOS harness); `python3 fs-workspace-one-shot/large-file-edit/src/run.py --env env-upstream.json` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| E1 | 1 MiB | 61.8 | 20.8 | 12.2 | 20.1 |
| E1 | 100 MiB | 53.2 | 21.0 | 14.1 | 21.3 |
| E2 | 1 MiB | 61.7 | 18.6 | 12.3 | 19.6 |
| E2 | 100 MiB | 57.3 | 17.4 | 11.8 | 18.7 |
| E3 | 1 MiB | 60.0 | 44.3 | 14.0 | 18.8 |
| E3 | 100 MiB | 57.1 | 1827.6 | 148.2 | 52.0 |
| E4 | 1 MiB | 60.8 | 41.5 | 14.3 | 19.0 |
| E4 | 100 MiB | 60.2 | 1948.8 | 157.6 | 52.6 |
| E5 | 1 MiB | 62.5 | 18.4 | 12.1 | 17.4 |
| E5 | 100 MiB | 60.1 | 16.9 | 12.0 | 19.6 |

## Observations

- E1 Commit: 1 MiB 12.2 ms vs 100 MiB 14.1 ms (Exec: 20.8 ms vs 21.0 ms).
- E2 Commit: 1 MiB 12.3 ms vs 100 MiB 11.8 ms (Exec: 18.6 ms vs 17.4 ms).
- E5 Commit: 1 MiB 12.1 ms vs 100 MiB 12.0 ms (Exec: 18.4 ms vs 16.9 ms).
- E3 full-file editor save Exec: 1 MiB 44.3 ms vs 100 MiB 1827.6 ms (Commit: 14.0 ms vs 148.2 ms).
- E4 full-file editor save Exec: 1 MiB 41.5 ms vs 100 MiB 1948.8 ms (Commit: 14.3 ms vs 157.6 ms).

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
