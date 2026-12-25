# large-file-edit — 2026-12-25

**10 of 10 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, archived 14-PR legacy, layerfs-project#423), not the Linux reference host.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-workspace-one-shot` / `large-file-edit`, spec [layerfs-project#219](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/219) |
| LayerFS | `00e4ede46e79730ad19efe4319873e3ef73e8fce`; CLI `a77ed428e7946fe7342bdb495c05e2b3f4334d9d6eadfc637f3f82f2b308d2b6`, daemon `63a010aee1c28f65828d32c916fe8c31da5aaa17d5bdec00d49b39158350d1de`; `release` build; archived 14-PR branch `jiangkoumo/layerfs:mac-nfs-wave1-legacy` ([layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423)) |
| Image | none (native `macos-host` host-process Sandbox; no container image) |
| Machine | native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Store | SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Host load | 1-minute load average 2.50 → 2.49 |
| Free disk | host 91.4 GB → 91.3 GB |
| Wall time | 8.4 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `3b067b9` (`mac/native-runner` native macOS harness); `python3 fs-workspace-one-shot/large-file-edit/src/run.py --env env-legacy.json` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| E1 | 1 MiB | 43.2 | 19.8 | 10.2 | 13.6 |
| E1 | 100 MiB | 44.1 | 17.0 | 11.2 | 13.0 |
| E2 | 1 MiB | 44.8 | 17.1 | 10.0 | 13.1 |
| E2 | 100 MiB | 43.5 | 17.8 | 10.5 | 13.1 |
| E3 | 1 MiB | 42.2 | 42.2 | 11.5 | 14.2 |
| E3 | 100 MiB | 42.6 | 1798.4 | 159.2 | 43.6 |
| E4 | 1 MiB | 46.0 | 40.3 | 11.9 | 14.4 |
| E4 | 100 MiB | 43.9 | 1801.1 | 154.0 | 42.6 |
| E5 | 1 MiB | 45.0 | 17.1 | 9.3 | 12.8 |
| E5 | 100 MiB | 41.8 | 16.9 | 10.5 | 13.1 |

## Observations

- E1 Commit: 1 MiB 10.2 ms vs 100 MiB 11.2 ms (Exec: 19.8 ms vs 17.0 ms).
- E2 Commit: 1 MiB 10.0 ms vs 100 MiB 10.5 ms (Exec: 17.1 ms vs 17.8 ms).
- E5 Commit: 1 MiB 9.3 ms vs 100 MiB 10.5 ms (Exec: 17.1 ms vs 16.9 ms).
- E3 full-file editor save Exec: 1 MiB 42.2 ms vs 100 MiB 1798.4 ms (Commit: 11.5 ms vs 159.2 ms).
- E4 full-file editor save Exec: 1 MiB 40.3 ms vs 100 MiB 1801.1 ms (Commit: 11.9 ms vs 154.0 ms).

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
