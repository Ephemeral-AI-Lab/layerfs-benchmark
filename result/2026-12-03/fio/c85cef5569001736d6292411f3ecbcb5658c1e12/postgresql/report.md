# fio — 2026-12-03

**4 of 4 rows ran; none failed; all times are diagnostics.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-basic` / `fio`, spec [layerfs-project#223](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/223) |
| LayerFS | `c85cef5569001736d6292411f3ecbcb5658c1e12`; CLI `62eac40ac565d84e474cf75abf7a3553feeaa634caae9a556f3783b654bcf256`; daemon `34e8369c2a7d6922dd2bdd76e55a633a2a1a54329f6563faab7098943e61f15a`; bundle `434511dc9bcdead28e96a379042e447c937ee24e36d09ae098894528f5117897`; `release` build |
| Image | `layerfs-bench:v2`, Id `sha256:aac5da5477513dc5fcb8ef45d2b364d8e694cc709c541732627f3d83986854e7`, recipe at `8087786`; `bin/fio` `5ce1f84164580e8e1a46cb04d2e0578191d882694a0338a46d06ead5ea36e205`; `bin/mdtest` `12373d6ef02e40d6400ccec9ee6b4014c20446aee483120359096dd3593178b5c`; `PACKAGES` 603 pkgs; `S1_BYTES` 501,697,419 B |
| Machine | built-in `docker` on `x86_64` WSL2, 24 CPUs / 19 GiB host (unthrottled; #218 reference is 8 CPUs / 8 GB) |
| Store | PostgreSQL 17.12 (`postgres:17.12`, `sha256:97fb53376be3e4fb1a8a61421daa69dcc3bf2fa39bda3259f5245f9a455af1a9`), `synchronous_commit=local`, server in Docker on `127.0.0.1:54329` (`--cpus 4`, `--memory 4g`) |
| Host load | 1-minute load average 0.60 → 0.63 |
| Free disk | host 1009.4 GB → 1009.5 GB; Docker 940.1 GiB → 940.2 GiB |
| Wall time | 8.0 s for the whole suite: every row's preparation, timed calls and cleanup (batch timer) |
| Runner | `shared/` at `b92beeb`; `python3 fs-basic/fio/src/run.py --env /bench/campaign-2026-12-02/env.json --store postgresql` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| F01 | 1M write 64M | 114.8 | 662.6 | 762.2 | 13.2 |
| F02 | 1M read 64M | 115.2 | 753.7 | 8.8 | 10.5 |
| F03 | 4k randwrite 8M | 130.7 | 649.1 | 84.3 | 7.2 |
| F04 | 4k randread 8M | 96.1 | 650.0 | 6.2 | 9.1 |

### Tool figures

| Case | Figure | Value |
| --- | --- | ---: |
| F01 | fio write MiB/s | 335.1 MiB/s |
| F01 | fio write IOPS | 335.1 IOPS |
| F02 | fio read MiB/s | 130.6 MiB/s |
| F02 | fio read IOPS | 130.6 IOPS |
| F03 | fio write MiB/s | 50.6 MiB/s |
| F03 | fio write IOPS | 12962.0 IOPS |
| F04 | fio read MiB/s | 35.7 MiB/s |
| F04 | fio read IOPS | 9142.9 IOPS |

## Observations

- F01 (1M write 64M): Exec 662.6 ms, Commit 762.2 ms; fio write MiB/s: 335.1 MiB/s, fio write IOPS: 335.1 IOPS.
- F02 (1M read 64M): Exec 753.7 ms, Commit 8.8 ms; fio read MiB/s: 130.6 MiB/s, fio read IOPS: 130.6 IOPS.
- F03 (4k randwrite 8M): Exec 649.1 ms, Commit 84.3 ms; fio write MiB/s: 50.6 MiB/s, fio write IOPS: 12962.0 IOPS.
- F04 (4k randread 8M): Exec 650.0 ms, Commit 6.2 ms; fio read MiB/s: 35.7 MiB/s, fio read IOPS: 9142.9 IOPS.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Machine: built-in `docker` on `x86_64` WSL2, 24 CPUs / 19 GiB host (unthrottled; #218 reference is 8 CPUs / 8 GB) (`layerfs-bench:v2` image); timings are diagnostics with uncontrolled caches (INELIGIBLE).
- F02 and F04 start from committed 64 MiB / 8 MiB `fio.data` files imported into each row's own fresh Store.
- PostgreSQL Store uses `synchronous_commit=local`: each Commit waits for the server's disk sync, whereas a SQLite `normal` Commit does not.

## Cleanup

COMPLETE
