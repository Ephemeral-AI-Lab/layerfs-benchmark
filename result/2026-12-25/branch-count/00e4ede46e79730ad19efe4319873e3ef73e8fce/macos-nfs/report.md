# branch-count — 2026-12-25

**6 of 6 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, archived 14-PR legacy, layerfs-project#423), not the Linux reference host.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-workspace-lifecycle` / `branch-count`, spec [layerfs-project#220](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/220) |
| LayerFS | `00e4ede46e79730ad19efe4319873e3ef73e8fce`; CLI `a77ed428e7946fe7342bdb495c05e2b3f4334d9d6eadfc637f3f82f2b308d2b6`, daemon `63a010aee1c28f65828d32c916fe8c31da5aaa17d5bdec00d49b39158350d1de`; `release` build; archived 14-PR branch `jiangkoumo/layerfs:mac-nfs-wave1-legacy` ([layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423)) |
| Image | none (native `macos-host` host-process Sandbox; no container image) |
| Machine | native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Store | SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Host load | 1-minute load average 2.69 → 2.50 |
| Free disk | host 90.7 GB → 90.7 GB |
| Wall time | 58.7 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `3b067b9` (`mac/native-runner` native macOS harness); `python3 fs-workspace-lifecycle/branch-count/src/run.py --env env-legacy.json` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| B2 | N=1 | 46.8 | 56.8 | 22.2 | 14.4 |
| B2 | N=100 | 43.7 | 54.6 | 21.9 | 14.7 |
| B2 | N=1000 | 45.0 | 56.7 | 31.2 | 14.4 |
| B4 | N=1 | 42.7 | — | — | 14.6 |
| B4 | N=100 | 44.1 | — | — | 14.3 |
| B4 | N=1000 | 44.8 | — | — | 15.2 |

### By size

A time grows with size only when the largest is more than 2× the smallest **and** more than 5 ms slower.

| Case | Phase | N=1 | N=100 | N=1000 | Grows with size? |
| --- | --- | ---: | ---: | ---: | --- |
| B2 | Mount | 46.8 | 43.7 | 45.0 | no |
| B2 | Exec | 56.8 | 54.6 | 56.7 | no |
| B2 | Commit | 22.2 | 21.9 | 31.2 | no |
| B2 | Unmount | 14.4 | 14.7 | 14.4 | no |
| B4 | Mount | 42.7 | 44.1 | 44.8 | no |
| B4 | Unmount | 14.6 | 14.3 | 15.2 | no |

## Observations

- B2 Mount across N=1/100/1000: 46.8 / 43.7 / 45.0 ms (grows: no); Commit: 22.2 / 21.9 / 31.2 ms (grows: no).
- B4 Mount across N=1/100/1000: 42.7 / 44.1 / 44.8 ms (grows: no).
- Preparation times (outside timers): B2 N=1: 0.6s, B2 N=100: 2.5s, B2 N=1000: 19.9s, B4 N=1: 0.6s, B4 N=100: 2.5s, B4 N=1000: 19.8s.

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
