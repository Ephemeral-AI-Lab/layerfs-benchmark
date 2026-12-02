# fio — 2026-12-02

**4 of 4 rows ran; none failed; all times are diagnostics.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-basic` / `fio`, spec [layerfs-project#223](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/223) |
| LayerFS | `c85cef5569001736d6292411f3ecbcb5658c1e12`; CLI `62eac40ac565d84e`; daemon `34e8369c2a7d6922`; bundle `434511dc9bcdead2`; `release` build |
| Image | `layerfs-bench:v2`, Id `sha256:aac5da5477513dc5fcb8ef45d2b364d8e694cc709c541732627f3d83986854e7`, recipe at `8087786` |
| Machine | built-in `docker`, 8 CPUs / 8 GB (x86_64 WSL2) |
| Store | SQLite, `normal` profile, on the `docker` machine |
| Host load | 1-minute load average 0.99 → 0.99 |
| Free disk | host 1010.4 GB → 1010.4 GB; Docker 941.0 GiB → 941.0 GiB |
| Runner | `shared/` at `8087786`; `python3 fs-basic/fio/src/run.py --env /bench/campaign-2026-12-02/env.json` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| F01 | 1M write 64M | 37.5 | 653.5 | 592.4 | 12.2 |
| F02 | 1M read 64M | 35.4 | 647.0 | 3.8 | 9.8 |
| F03 | 4k randwrite 8M | 35.1 | 657.3 | 69.9 | 6.0 |
| F04 | 4k randread 8M | 29.9 | 397.9 | 3.0 | 4.5 |

### Tool figures

| Case | Figure | Value |
| --- | --- | ---: |
| F01 | fio write MiB/s | 421.1 MiB/s |
| F01 | fio write IOPS | 421.1 IOPS |
| F02 | fio read MiB/s | 279.5 MiB/s |
| F02 | fio read IOPS | 279.5 IOPS |
| F03 | fio write MiB/s | 46.2 MiB/s |
| F03 | fio write IOPS | 11838.2 IOPS |
| F04 | fio read MiB/s | 62.5 MiB/s |
| F04 | fio read IOPS | 16000.0 IOPS |

## Observations

- F01 (1M write 64M): Exec 653.5 ms, Commit 592.4 ms; fio write MiB/s: 421.1 MiB/s, fio write IOPS: 421.1 IOPS.
- F02 (1M read 64M): Exec 647.0 ms, Commit 3.8 ms; fio read MiB/s: 279.5 MiB/s, fio read IOPS: 279.5 IOPS.
- F03 (4k randwrite 8M): Exec 657.3 ms, Commit 69.9 ms; fio write MiB/s: 46.2 MiB/s, fio write IOPS: 11838.2 IOPS.
- F04 (4k randread 8M): Exec 397.9 ms, Commit 3.0 ms; fio read MiB/s: 62.5 MiB/s, fio read IOPS: 16000.0 IOPS.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Run on local x86_64 WSL2 with native Docker (`linux/amd64` `layerfs-bench:v2` image); timings are diagnostics with uncontrolled caches (INELIGIBLE).
- F02 and F04 start from committed 64 MiB / 8 MiB `fio.data` files imported into each row's own fresh Store.

## Cleanup

COMPLETE
