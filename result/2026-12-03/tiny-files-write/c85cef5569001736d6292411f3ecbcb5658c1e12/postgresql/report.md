# tiny-files-write — 2026-12-03

**8 of 8 rows ran; none failed; all times are diagnostics.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-workspace-one-shot` / `tiny-files-write`, spec [layerfs-project#219](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/219) |
| LayerFS | `c85cef5569001736d6292411f3ecbcb5658c1e12`; CLI `62eac40ac565d84e474cf75abf7a3553feeaa634caae9a556f3783b654bcf256`; daemon `34e8369c2a7d6922dd2bdd76e55a633a2a1a54329f6563faab7098943e61f15a`; bundle `434511dc9bcdead28e96a379042e447c937ee24e36d09ae098894528f5117897`; `release` build |
| Image | `layerfs-bench:v2`, Id `sha256:aac5da5477513dc5fcb8ef45d2b364d8e694cc709c541732627f3d83986854e7`, recipe at `8087786`; `bin/fio` `5ce1f84164580e8e1a46cb04d2e0578191d882694a0338a46d06ead5ea36e205`; `bin/mdtest` `12373d6ef02e40d6400ccec9ee6b4014c20446aee483120359096dd3593178b5c`; `PACKAGES` 603 pkgs; `S1_BYTES` 501,697,419 B |
| Machine | built-in `docker` on `x86_64` WSL2, 24 CPUs / 19 GiB host (unthrottled; #218 reference is 8 CPUs / 8 GB) |
| Store | PostgreSQL 17.12 (`postgres:17.12`, `sha256:97fb53376be3e4fb1a8a61421daa69dcc3bf2fa39bda3259f5245f9a455af1a9`), `synchronous_commit=local`, server in Docker on `127.0.0.1:54329` (`--cpus 4`, `--memory 4g`) |
| Host load | 1-minute load average 1.05 → 1.11 |
| Free disk | host 1009.4 GB → 1009.4 GB; Docker 940.1 GiB → 940.1 GiB |
| Wall time | 87.0 s for the whole suite: every row's preparation, timed calls and cleanup (batch timer) |
| Runner | `shared/` at `b92beeb`; `python3 fs-workspace-one-shot/tiny-files-write/src/run.py --env /bench/campaign-2026-12-02/env.json --store postgresql` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| T4 | 1k | 114.5 | 14.8 | 42.0 | 12.3 |
| T4 | 10k | 119.1 | 15.5 | 33.2 | 5.2 |
| T4 | 100k | 116.1 | 61.7 | 67.3 | 7.4 |
| T5 | 1k | 153.1 | 354.7 | 276.2 | 9.5 |
| T5 | 10k | 107.5 | 2888.7 | 1279.0 | 16.7 |
| T6 | 1k | 120.8 | 237.8 | 73.4 | 6.5 |
| T6 | 10k | 171.1 | 2301.5 | 472.6 | 9.6 |
| T6 | 100k | 115.9 | 24719.0 | 4722.7 | 39.2 |

### By size

A time grows with size only when the largest is more than 2× the smallest **and** more than 5 ms slower.

| Case | Phase | 1k | 10k | 100k | Grows with size? |
| --- | --- | ---: | ---: | ---: | --- |
| T4 | Mount | 114.5 | 119.1 | 116.1 | no |
| T4 | Exec | 14.8 | 15.5 | 61.7 | yes |
| T4 | Commit | 42.0 | 33.2 | 67.3 | yes |
| T4 | Unmount | 12.3 | 5.2 | 7.4 | yes |
| T5 | Mount | 153.1 | 107.5 | — | no |
| T5 | Exec | 354.7 | 2888.7 | — | yes |
| T5 | Commit | 276.2 | 1279.0 | — | yes |
| T5 | Unmount | 9.5 | 16.7 | — | no |
| T6 | Mount | 120.8 | 171.1 | 115.9 | no |
| T6 | Exec | 237.8 | 2301.5 | 24719.0 | yes |
| T6 | Commit | 73.4 | 472.6 | 4722.7 | yes |
| T6 | Unmount | 6.5 | 9.6 | 39.2 | yes |

## Observations

- T4 Commit across 1k/10k/100k: 42.0 / 33.2 / 67.3 ms (grows with size: yes); Mount: 114.5 / 119.1 / 116.1 ms.
- T5 (1k created in empty Workspace): Exec 354.7 ms, Commit 276.2 ms, Unmount 9.5 ms.
- T5 (10k created in empty Workspace): Exec 2888.7 ms, Commit 1279.0 ms, Unmount 16.7 ms.
- T6 (delete all files) Commit across 1k/10k/100k: 73.4 / 472.6 / 4722.7 ms; Unmount: 6.5 / 9.6 / 39.2 ms.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Machine: built-in `docker` on `x86_64` WSL2, 24 CPUs / 19 GiB host (unthrottled; #218 reference is 8 CPUs / 8 GB) (`layerfs-bench:v2` image); timings are diagnostics with uncontrolled caches (INELIGIBLE).
- T5 10k and all 100k rows declare a 25 s row budget; 100k rows declare up to 300 s Store preparation budget.
- PostgreSQL Store uses `synchronous_commit=local`: each Commit waits for the server's disk sync, whereas a SQLite `normal` Commit does not.

## Cleanup

COMPLETE
