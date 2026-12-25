# fio — 2026-12-25

**4 of 4 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, upstream main, layerfs-project#423), not the Linux reference host.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-basic` / `fio`, spec [layerfs-project#223](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/223) |
| LayerFS | `068bba1d6142c27d3618e9c145cf58447d607ccc`; CLI `7f967a00fd08b64c44160d1e19f1d7f8eddca29a1c1b82bf40865014f00860ab`, daemon `ec271a67e0cc2a4ae7625db8948241e4ba1d743b15dc4ed0b5a503fb6bafc63f`; `release` build; `Ephemeral-AI-Lab/layerfs` `main` ([layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423)) |
| Image | none (native `macos-host` host-process Sandbox; no container image) |
| Machine | native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Store | SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Host load | 1-minute load average 2.91 → 2.91 |
| Free disk | host 96.1 GB → 96.0 GB |
| Wall time | 3.8 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `3b067b9` (`mac/native-runner` native macOS harness); `python3 fs-basic/fio/src/run.py --env env-upstream.json` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| F01 | 1M write 64M | 67.6 | 613.4 | 405.7 | 50.9 |
| F02 | 1M read 64M | 60.7 | 337.0 | 11.4 | 32.3 |
| F03 | 4k randwrite 8M | 60.6 | 602.9 | 77.4 | 28.1 |
| F04 | 4k randread 8M | 53.3 | 343.3 | 21.3 | 35.3 |

### Tool figures

| Case | Figure | Value |
| --- | --- | ---: |
| F01 | fio write MiB/s | 484.8 MiB/s |
| F01 | fio write IOPS | 484.8 IOPS |
| F02 | fio read MiB/s | 520.3 MiB/s |
| F02 | fio read IOPS | 520.3 IOPS |
| F03 | fio write MiB/s | 44.0 MiB/s |
| F03 | fio write IOPS | 11252.7 IOPS |
| F04 | fio read MiB/s | 235.3 MiB/s |
| F04 | fio read IOPS | 60235.3 IOPS |

## Observations

- F01 (1M write 64M): Exec 613.4 ms, Commit 405.7 ms; fio write MiB/s: 484.8 MiB/s, fio write IOPS: 484.8 IOPS.
- F02 (1M read 64M): Exec 337.0 ms, Commit 11.4 ms; fio read MiB/s: 520.3 MiB/s, fio read IOPS: 520.3 IOPS.
- F03 (4k randwrite 8M): Exec 602.9 ms, Commit 77.4 ms; fio write MiB/s: 44.0 MiB/s, fio write IOPS: 11252.7 IOPS.
- F04 (4k randread 8M): Exec 343.3 ms, Commit 21.3 ms; fio read MiB/s: 235.3 MiB/s, fio read IOPS: 60235.3 IOPS.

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
