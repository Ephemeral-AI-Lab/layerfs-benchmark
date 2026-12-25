# fio — 2026-12-25

**4 of 4 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, archived 14-PR legacy, layerfs-project#423), not the Linux reference host.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-basic` / `fio`, spec [layerfs-project#223](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/223) |
| LayerFS | `00e4ede46e79730ad19efe4319873e3ef73e8fce`; CLI `a77ed428e7946fe7342bdb495c05e2b3f4334d9d6eadfc637f3f82f2b308d2b6`, daemon `63a010aee1c28f65828d32c916fe8c31da5aaa17d5bdec00d49b39158350d1de`; `release` build; archived 14-PR branch `jiangkoumo/layerfs:mac-nfs-wave1-legacy` ([layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423)) |
| Image | none (native `macos-host` host-process Sandbox; no container image) |
| Machine | native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Store | SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Host load | 1-minute load average 2.16 → 2.16 |
| Free disk | host 89.2 GB → 89.1 GB |
| Wall time | 3.3 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `3b067b9` (`mac/native-runner` native macOS harness); `python3 fs-basic/fio/src/run.py --env env-legacy.json` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| F01 | 1M write 64M | 52.5 | 353.7 | 343.9 | 47.7 |
| F02 | 1M read 64M | 45.1 | 340.4 | 11.7 | 25.1 |
| F03 | 4k randwrite 8M | 42.7 | 597.1 | 53.9 | 25.5 |
| F04 | 4k randread 8M | 41.8 | 344.7 | 19.4 | 31.5 |

### Tool figures

| Case | Figure | Value |
| --- | --- | ---: |
| F01 | fio write MiB/s | 695.7 MiB/s |
| F01 | fio write IOPS | 695.7 IOPS |
| F02 | fio read MiB/s | 888.9 MiB/s |
| F02 | fio read IOPS | 888.9 IOPS |
| F03 | fio write MiB/s | 43.7 MiB/s |
| F03 | fio write IOPS | 11191.3 IOPS |
| F04 | fio read MiB/s | 235.3 MiB/s |
| F04 | fio read IOPS | 60235.3 IOPS |

## Observations

- F01 (1M write 64M): Exec 353.7 ms, Commit 343.9 ms; fio write MiB/s: 695.7 MiB/s, fio write IOPS: 695.7 IOPS.
- F02 (1M read 64M): Exec 340.4 ms, Commit 11.7 ms; fio read MiB/s: 888.9 MiB/s, fio read IOPS: 888.9 IOPS.
- F03 (4k randwrite 8M): Exec 597.1 ms, Commit 53.9 ms; fio write MiB/s: 43.7 MiB/s, fio write IOPS: 11191.3 IOPS.
- F04 (4k randread 8M): Exec 344.7 ms, Commit 19.4 ms; fio read MiB/s: 235.3 MiB/s, fio read IOPS: 60235.3 IOPS.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Machine: native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)); timings are diagnostics with uncontrolled caches (INELIGIBLE).
- F02 and F04 start from committed 64 MiB / 8 MiB `fio.data` files imported into each row's own fresh Store.
- Persistence & comparison context: SQLite `normal` profile (`WAL`, `synchronous=NORMAL`), `Durable: NOT_RUN` (disabled by owner until explicit reauthorization), `n=1` per row; part of the 3-arm macOS native NFS comparison (`upstream` `068bba1d61` vs 4-PR `47cbcf6c45` vs archived 14-PR `00e4ede46e`) summarized in [layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423).

## Cleanup

COMPLETE
