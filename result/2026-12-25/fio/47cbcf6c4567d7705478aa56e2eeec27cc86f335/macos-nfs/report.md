# fio — 2026-12-25

**4 of 4 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, 4-PR NFS #1483+#1448+#1467+#1466, layerfs-project#423), not the Linux reference host.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-basic` / `fio`, spec [layerfs-project#223](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/223) |
| LayerFS | `47cbcf6c4567d7705478aa56e2eeec27cc86f335`; CLI `229729bb007af4109bf3412d1f1f9dc6d0f1271e28e11ac050878aa07815e751`, daemon `158edbbabbbecb440bfd207325751a246645135c364e4e64416a421a7b09eed9`; `release` build; 4-PR NFS evaluation merge of `068bba1d61` + `#1483` (`845fac55f4`) + `#1448` (`4f6902f289`) + `#1467` (`83249e7d71`) + `#1466` (`2198ec9d8b`) ([layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423)) |
| Image | none (native `macos-host` host-process Sandbox; no container image) |
| Machine | native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Store | SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Host load | 1-minute load average 2.01 → 1.85 |
| Free disk | host 92.6 GB → 92.5 GB |
| Wall time | 3.6 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `3b067b9` (`mac/native-runner` native macOS harness); `python3 fs-basic/fio/src/run.py --env env-nfs4.json` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| F01 | 1M write 64M | 45.1 | 609.3 | 310.6 | 69.5 |
| F02 | 1M read 64M | 46.3 | 340.4 | 11.3 | 24.1 |
| F03 | 4k randwrite 8M | 46.2 | 600.5 | 89.1 | 26.7 |
| F04 | 4k randread 8M | 46.7 | 351.2 | 22.7 | 29.7 |

### Tool figures

| Case | Figure | Value |
| --- | --- | ---: |
| F01 | fio write MiB/s | 453.9 MiB/s |
| F01 | fio write IOPS | 453.9 IOPS |
| F02 | fio read MiB/s | 524.6 MiB/s |
| F02 | fio read IOPS | 524.6 IOPS |
| F03 | fio write MiB/s | 46.8 MiB/s |
| F03 | fio write IOPS | 11976.6 IOPS |
| F04 | fio read MiB/s | 216.2 MiB/s |
| F04 | fio read IOPS | 55351.4 IOPS |

## Observations

- F01 (1M write 64M): Exec 609.3 ms, Commit 310.6 ms; fio write MiB/s: 453.9 MiB/s, fio write IOPS: 453.9 IOPS.
- F02 (1M read 64M): Exec 340.4 ms, Commit 11.3 ms; fio read MiB/s: 524.6 MiB/s, fio read IOPS: 524.6 IOPS.
- F03 (4k randwrite 8M): Exec 600.5 ms, Commit 89.1 ms; fio write MiB/s: 46.8 MiB/s, fio write IOPS: 11976.6 IOPS.
- F04 (4k randread 8M): Exec 351.2 ms, Commit 22.7 ms; fio read MiB/s: 216.2 MiB/s, fio read IOPS: 55351.4 IOPS.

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
