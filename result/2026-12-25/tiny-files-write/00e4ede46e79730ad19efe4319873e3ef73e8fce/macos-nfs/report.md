# tiny-files-write — 2026-12-25

**8 of 8 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, archived 14-PR legacy, layerfs-project#423), not the Linux reference host.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-workspace-one-shot` / `tiny-files-write`, spec [layerfs-project#219](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/219) |
| LayerFS | `00e4ede46e79730ad19efe4319873e3ef73e8fce`; CLI `a77ed428e7946fe7342bdb495c05e2b3f4334d9d6eadfc637f3f82f2b308d2b6`, daemon `63a010aee1c28f65828d32c916fe8c31da5aaa17d5bdec00d49b39158350d1de`; `release` build; archived 14-PR branch `jiangkoumo/layerfs:mac-nfs-wave1-legacy` ([layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423)) |
| Image | none (native `macos-host` host-process Sandbox; no container image) |
| Machine | native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Store | SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Host load | 1-minute load average 2.86 → 3.07 |
| Free disk | host 90.8 GB → 90.8 GB |
| Wall time | 54.6 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `3b067b9` (`mac/native-runner` native macOS harness); `python3 fs-workspace-one-shot/tiny-files-write/src/run.py --env env-legacy.json` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| T4 | 1k | 42.6 | 25.1 | 11.5 | 13.0 |
| T4 | 10k | 42.6 | 22.1 | 11.3 | 13.0 |
| T4 | 100k | 48.0 | 25.3 | 13.5 | 14.1 |
| T5 | 1k | 45.1 | 607.1 | 100.7 | 29.0 |
| T5 | 10k | 42.7 | 5867.6 | 751.5 | 159.4 |
| T6 | 1k | 45.8 | 272.1 | 46.6 | 14.1 |
| T6 | 10k | 43.1 | 2525.6 | 344.4 | 18.6 |
| T6 | 100k | 55.5 | 24886.1 | 3627.5 | 34.9 |

### By size

A time grows with size only when the largest is more than 2× the smallest **and** more than 5 ms slower.

| Case | Phase | 1k | 10k | 100k | Grows with size? |
| --- | --- | ---: | ---: | ---: | --- |
| T4 | Mount | 42.6 | 42.6 | 48.0 | no |
| T4 | Exec | 25.1 | 22.1 | 25.3 | no |
| T4 | Commit | 11.5 | 11.3 | 13.5 | no |
| T4 | Unmount | 13.0 | 13.0 | 14.1 | no |
| T5 | Mount | 45.1 | 42.7 | — | no |
| T5 | Exec | 607.1 | 5867.6 | — | yes |
| T5 | Commit | 100.7 | 751.5 | — | yes |
| T5 | Unmount | 29.0 | 159.4 | — | yes |
| T6 | Mount | 45.8 | 43.1 | 55.5 | no |
| T6 | Exec | 272.1 | 2525.6 | 24886.1 | yes |
| T6 | Commit | 46.6 | 344.4 | 3627.5 | yes |
| T6 | Unmount | 14.1 | 18.6 | 34.9 | yes |

## Observations

- T4 Commit across 1k/10k/100k: 11.5 / 11.3 / 13.5 ms (grows with size: no); Mount: 42.6 / 42.6 / 48.0 ms.
- T5 (1k created in empty Workspace): Exec 607.1 ms, Commit 100.7 ms, Unmount 29.0 ms.
- T5 (10k created in empty Workspace): Exec 5867.6 ms, Commit 751.5 ms, Unmount 159.4 ms.
- T6 (delete all files) Commit across 1k/10k/100k: 46.6 / 344.4 / 3627.5 ms; Unmount: 14.1 / 18.6 / 34.9 ms.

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
