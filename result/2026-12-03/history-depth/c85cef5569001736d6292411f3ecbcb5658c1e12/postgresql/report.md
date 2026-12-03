# history-depth — 2026-12-03

**6 of 6 rows ran; none failed; all times are diagnostics.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-workspace-lifecycle` / `history-depth`, spec [layerfs-project#220](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/220) |
| LayerFS | `c85cef5569001736d6292411f3ecbcb5658c1e12`; CLI `62eac40ac565d84e474cf75abf7a3553feeaa634caae9a556f3783b654bcf256`; daemon `34e8369c2a7d6922dd2bdd76e55a633a2a1a54329f6563faab7098943e61f15a`; bundle `434511dc9bcdead28e96a379042e447c937ee24e36d09ae098894528f5117897`; `release` build |
| Image | `layerfs-bench:v2`, Id `sha256:aac5da5477513dc5fcb8ef45d2b364d8e694cc709c541732627f3d83986854e7`, recipe at `8087786`; `bin/fio` `5ce1f84164580e8e1a46cb04d2e0578191d882694a0338a46d06ead5ea36e205`; `bin/mdtest` `12373d6ef02e40d6400ccec9ee6b4014c20446aee483120359096dd3593178b5c`; `PACKAGES` 603 pkgs; `S1_BYTES` 501,697,419 B |
| Machine | built-in `docker` on `x86_64` WSL2, 24 CPUs / 19 GiB host (unthrottled; #218 reference is 8 CPUs / 8 GB) |
| Store | PostgreSQL 17.12 (`postgres:17.12`, `sha256:97fb53376be3e4fb1a8a61421daa69dcc3bf2fa39bda3259f5245f9a455af1a9`), `synchronous_commit=local`, server in Docker on `127.0.0.1:54329` (`--cpus 4`, `--memory 4g`) |
| Host load | 1-minute load average 0.79 → 0.86 |
| Free disk | host 1008.9 GB → 1009.1 GB; Docker 939.6 GiB → 939.8 GiB |
| Wall time | 156.0 s for the whole suite: every row's preparation, timed calls and cleanup (batch timer) |
| Runner | `shared/` at `b92beeb`; `python3 fs-workspace-lifecycle/history-depth/src/run.py --env /bench/campaign-2026-12-02/env.json --store postgresql` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| H1 | D=10 | 119.2 | 67.9 | 46.0 | 8.2 |
| H1 | D=100 | 156.4 | 115.4 | 88.0 | 5.7 |
| H1 | D=1000 | 99.0 | 69.0 | 58.1 | 6.0 |
| H2 | D=10 | 94.1 | — | — | 4.2 |
| H2 | D=100 | 136.9 | — | — | 7.4 |
| H2 | D=1000 | 132.4 | — | — | 7.8 |

### By size

A time grows with size only when the largest is more than 2× the smallest **and** more than 5 ms slower.

| Case | Phase | D=10 | D=100 | D=1000 | Grows with size? |
| --- | --- | ---: | ---: | ---: | --- |
| H1 | Mount | 119.2 | 156.4 | 99.0 | no |
| H1 | Exec | 67.9 | 115.4 | 69.0 | no |
| H1 | Commit | 46.0 | 88.0 | 58.1 | no |
| H1 | Unmount | 8.2 | 5.7 | 6.0 | no |
| H2 | Mount | 94.1 | 136.9 | 132.4 | no |
| H2 | Unmount | 4.2 | 7.4 | 7.8 | no |

## Observations

- H1 Mount across D=10/100/1000: 119.2 / 156.4 / 99.0 ms (grows: no); Commit: 46.0 / 88.0 / 58.1 ms (grows: no).
- H2 Mount across D=10/100/1000: 94.1 / 136.9 / 132.4 ms (grows: no).
- Preparation times (outside timers): H1 D=10: 3.2s, H1 D=100: 8.4s, H1 D=1000: 64.2s, H2 D=10: 2.6s, H2 D=100: 7.0s, H2 D=1000: 65.0s.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Machine: built-in `docker` on `x86_64` WSL2, 24 CPUs / 19 GiB host (unthrottled; #218 reference is 8 CPUs / 8 GB) (`layerfs-bench:v2` image); timings are diagnostics with uncontrolled caches (INELIGIBLE).
- D=1000 rows declare up to 300 s Store preparation budget.
- PostgreSQL Store uses `synchronous_commit=local`: each Commit waits for the server's disk sync, whereas a SQLite `normal` Commit does not.

## Cleanup

COMPLETE
