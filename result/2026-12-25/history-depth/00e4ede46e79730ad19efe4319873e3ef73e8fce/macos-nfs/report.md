# history-depth — 2026-12-25

**6 of 6 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, archived 14-PR legacy, layerfs-project#423), not the Linux reference host.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-workspace-lifecycle` / `history-depth`, spec [layerfs-project#220](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/220) |
| LayerFS | `00e4ede46e79730ad19efe4319873e3ef73e8fce`; CLI `a77ed428e7946fe7342bdb495c05e2b3f4334d9d6eadfc637f3f82f2b308d2b6`, daemon `63a010aee1c28f65828d32c916fe8c31da5aaa17d5bdec00d49b39158350d1de`; `release` build; archived 14-PR branch `jiangkoumo/layerfs:mac-nfs-wave1-legacy` ([layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423)) |
| Image | none (native `macos-host` host-process Sandbox; no container image) |
| Machine | native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Store | SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Host load | 1-minute load average 2.67 → 2.77 |
| Free disk | host 90.7 GB → 90.7 GB |
| Wall time | 38.4 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `3b067b9` (`mac/native-runner` native macOS harness); `python3 fs-workspace-lifecycle/history-depth/src/run.py --env env-legacy.json` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| H1 | D=10 | 64.4 | 71.6 | 15.5 | 16.3 |
| H1 | D=100 | 44.6 | 56.5 | 16.4 | 14.4 |
| H1 | D=1000 | 51.5 | 70.0 | 17.3 | 15.6 |
| H2 | D=10 | 45.3 | — | — | 15.5 |
| H2 | D=100 | 44.4 | — | — | 15.1 |
| H2 | D=1000 | 54.9 | — | — | 15.5 |

### By size

A time grows with size only when the largest is more than 2× the smallest **and** more than 5 ms slower.

| Case | Phase | D=10 | D=100 | D=1000 | Grows with size? |
| --- | --- | ---: | ---: | ---: | --- |
| H1 | Mount | 64.4 | 44.6 | 51.5 | no |
| H1 | Exec | 71.6 | 56.5 | 70.0 | no |
| H1 | Commit | 15.5 | 16.4 | 17.3 | no |
| H1 | Unmount | 16.3 | 14.4 | 15.6 | no |
| H2 | Mount | 45.3 | 44.4 | 54.9 | no |
| H2 | Unmount | 15.5 | 15.1 | 15.5 | no |

## Observations

- H1 Mount across D=10/100/1000: 64.4 / 44.6 / 51.5 ms (grows: no); Commit: 15.5 / 16.4 / 17.3 ms (grows: no).
- H2 Mount across D=10/100/1000: 45.3 / 44.4 / 54.9 ms (grows: no).
- Preparation times (outside timers): H1 D=10: 0.7s, H1 D=100: 2.1s, H1 D=1000: 15.5s, H2 D=10: 0.7s, H2 D=100: 2.0s, H2 D=1000: 15.9s.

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
