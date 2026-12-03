# smallfile — 2026-12-03

**5 of 5 rows ran; none failed; all times are diagnostics.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-basic` / `smallfile`, spec [layerfs-project#223](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/223) |
| LayerFS | `c85cef5569001736d6292411f3ecbcb5658c1e12`; CLI `62eac40ac565d84e474cf75abf7a3553feeaa634caae9a556f3783b654bcf256`; daemon `34e8369c2a7d6922dd2bdd76e55a633a2a1a54329f6563faab7098943e61f15a`; bundle `434511dc9bcdead28e96a379042e447c937ee24e36d09ae098894528f5117897`; `release` build |
| Image | `layerfs-bench:v2`, Id `sha256:aac5da5477513dc5fcb8ef45d2b364d8e694cc709c541732627f3d83986854e7`, recipe at `8087786`; `bin/fio` `5ce1f84164580e8e1a46cb04d2e0578191d882694a0338a46d06ead5ea36e205`; `bin/mdtest` `12373d6ef02e40d6400ccec9ee6b4014c20446aee483120359096dd3593178b5c`; `PACKAGES` 603 pkgs; `S1_BYTES` 501,697,419 B |
| Machine | built-in `docker` on `x86_64` WSL2, 24 CPUs / 19 GiB host (unthrottled; #218 reference is 8 CPUs / 8 GB) |
| Store | PostgreSQL 17.12 (`postgres:17.12`, `sha256:97fb53376be3e4fb1a8a61421daa69dcc3bf2fa39bda3259f5245f9a455af1a9`), `synchronous_commit=local`, server in Docker on `127.0.0.1:54329` (`--cpus 4`, `--memory 4g`) |
| Host load | 1-minute load average 0.59 → 0.39 |
| Free disk | host 1009.4 GB → 1009.4 GB; Docker 940.1 GiB → 940.1 GiB |
| Wall time | 24.0 s for the whole suite: every row's preparation, timed calls and cleanup (batch timer) |
| Runner | `shared/` at `b92beeb`; `python3 fs-basic/smallfile/src/run.py --env /bench/campaign-2026-12-02/env.json --store postgresql` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| L01 | create | 105.1 | 3751.1 | 86.1 | 6.9 |
| L02 | read | 110.7 | 3695.1 | 35.2 | 5.0 |
| L03 | stat | 108.1 | 3620.5 | 35.1 | 6.6 |
| L04 | rename | 120.0 | 3736.7 | 57.8 | 5.7 |
| L05 | delete | 113.5 | 3701.6 | 51.5 | 7.2 |

### Tool figures

| Case | Figure | Value |
| --- | --- | ---: |
| L01 | smallfile files/s | 5997.9 files/s |
| L02 | smallfile files/s | 6416.4 files/s |
| L03 | smallfile files/s | 16440.0 files/s |
| L04 | smallfile files/s | 3425.9 files/s |
| L05 | smallfile files/s | 6585.2 files/s |

## Observations

- L01 (create): Exec 3751.1 ms, Commit 86.1 ms, 5997.9 files/s.
- L02 (read): Exec 3695.1 ms, Commit 35.2 ms, 6416.4 files/s.
- L03 (stat): Exec 3620.5 ms, Commit 35.1 ms, 16440.0 files/s.
- L04 (rename): Exec 3736.7 ms, Commit 57.8 ms, 3425.9 files/s.
- L05 (delete): Exec 3701.6 ms, Commit 51.5 ms, 6585.2 files/s.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Machine: built-in `docker` on `x86_64` WSL2, 24 CPUs / 19 GiB host (unthrottled; #218 reference is 8 CPUs / 8 GB) (`layerfs-bench:v2` image); timings are diagnostics with uncontrolled caches (INELIGIBLE).
- L02–L05 starting state generated once with the exact L01 `smallfile` create parameters and imported into each row's own fresh Store.
- PostgreSQL Store uses `synchronous_commit=local`: each Commit waits for the server's disk sync, whereas a SQLite `normal` Commit does not.

## Cleanup

COMPLETE
