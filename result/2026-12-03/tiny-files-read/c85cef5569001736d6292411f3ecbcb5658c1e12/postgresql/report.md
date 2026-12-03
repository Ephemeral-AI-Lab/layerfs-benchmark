# tiny-files-read — 2026-12-03

**8 of 9 rows ran; 1 failed; all times are diagnostics.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-workspace-one-shot` / `tiny-files-read`, spec [layerfs-project#219](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/219) |
| LayerFS | `c85cef5569001736d6292411f3ecbcb5658c1e12`; CLI `62eac40ac565d84e474cf75abf7a3553feeaa634caae9a556f3783b654bcf256`; daemon `34e8369c2a7d6922dd2bdd76e55a633a2a1a54329f6563faab7098943e61f15a`; bundle `434511dc9bcdead28e96a379042e447c937ee24e36d09ae098894528f5117897`; `release` build |
| Image | `layerfs-bench:v2`, Id `sha256:aac5da5477513dc5fcb8ef45d2b364d8e694cc709c541732627f3d83986854e7`, recipe at `8087786`; `bin/fio` `5ce1f84164580e8e1a46cb04d2e0578191d882694a0338a46d06ead5ea36e205`; `bin/mdtest` `12373d6ef02e40d6400ccec9ee6b4014c20446aee483120359096dd3593178b5c`; `PACKAGES` 603 pkgs; `S1_BYTES` 501,697,419 B |
| Machine | built-in `docker` on `x86_64` WSL2, 24 CPUs / 19 GiB host (unthrottled; #218 reference is 8 CPUs / 8 GB) |
| Store | PostgreSQL 17.12 (`postgres:17.12`, `sha256:97fb53376be3e4fb1a8a61421daa69dcc3bf2fa39bda3259f5245f9a455af1a9`), `synchronous_commit=local`, server in Docker on `127.0.0.1:54329` (`--cpus 4`, `--memory 4g`) |
| Host load | 1-minute load average 0.54 → 1.05 |
| Free disk | host 1009.5 GB → 1009.4 GB; Docker 940.2 GiB → 940.1 GiB |
| Wall time | 116.0 s for the whole suite: every row's preparation, timed calls and cleanup (batch timer) |
| Runner | `shared/` at `b92beeb`; `python3 fs-workspace-one-shot/tiny-files-read/src/run.py --env /bench/campaign-2026-12-02/env.json --store postgresql` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| T1 | 1k | 96.9 | 119.7 | 4.1 | 6.3 |
| T1 | 10k | 137.4 | 1107.5 | 5.3 | 9.9 |
| T1 | 100k | 107.7 | 8870.6 | 4.5 | 69.4 |
| T2 | 1k | 119.2 | 253.5 | 4.0 | 6.9 |
| T2 | 10k | 90.4 | 2534.8 | 4.5 | 14.7 |
| T2 | 100k | failed | — | — | — |
| T3 | 1k | 112.2 | 104.6 | 4.4 | 5.5 |
| T3 | 10k | 110.9 | 834.6 | 4.5 | 11.7 |
| T3 | 100k | 123.7 | 10185.6 | 6.1 | 93.1 |

### By size

A time grows with size only when the largest is more than 2× the smallest **and** more than 5 ms slower.

| Case | Phase | 1k | 10k | 100k | Grows with size? |
| --- | --- | ---: | ---: | ---: | --- |
| T1 | Mount | 96.9 | 137.4 | 107.7 | no |
| T1 | Exec | 119.7 | 1107.5 | 8870.6 | yes |
| T1 | Commit | 4.1 | 5.3 | 4.5 | no |
| T1 | Unmount | 6.3 | 9.9 | 69.4 | yes |
| T2 | Mount | 119.2 | 90.4 | — | no |
| T2 | Exec | 253.5 | 2534.8 | — | yes |
| T2 | Commit | 4.0 | 4.5 | — | no |
| T2 | Unmount | 6.9 | 14.7 | — | yes |
| T3 | Mount | 112.2 | 110.9 | 123.7 | no |
| T3 | Exec | 104.6 | 834.6 | 10185.6 | yes |
| T3 | Commit | 4.4 | 4.5 | 6.1 | no |
| T3 | Unmount | 5.5 | 11.7 | 93.1 | yes |

## Observations

- T1 Mount across 1k/10k/100k: 96.9 / 137.4 / 107.7 ms (grows with size: no); Exec: 119.7 / 1107.5 / 8870.6 ms.
- T2 Mount across 1k/10k/100k: 119.2 / 90.4 / — ms (grows with size: no); Exec: 253.5 / 2534.8 / — ms.
- T3 Mount across 1k/10k/100k: 112.2 / 110.9 / 123.7 ms (grows with size: no); Exec: 104.6 / 834.6 / 10185.6 ms.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| T2 | 100k | failed: exit -1 | workspace exec: timeout after 25s |

## Limitations

- Machine: built-in `docker` on `x86_64` WSL2, 24 CPUs / 19 GiB host (unthrottled; #218 reference is 8 CPUs / 8 GB) (`layerfs-bench:v2` image); timings are diagnostics with uncontrolled caches (INELIGIBLE).
- 100k rows declare up to 300 s Store preparation budget and 25 s row execution budget; read-only host input trees reused across independent per-row Stores.
- PostgreSQL Store uses `synchronous_commit=local`: each Commit waits for the server's disk sync, whereas a SQLite `normal` Commit does not.

## Cleanup

COMPLETE
