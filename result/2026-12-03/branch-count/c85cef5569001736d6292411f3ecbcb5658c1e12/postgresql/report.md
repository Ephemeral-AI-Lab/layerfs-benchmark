# branch-count — 2026-12-03

**6 of 6 rows ran; none failed; all times are diagnostics.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-workspace-lifecycle` / `branch-count`, spec [layerfs-project#220](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/220) |
| LayerFS | `c85cef5569001736d6292411f3ecbcb5658c1e12`; CLI `62eac40ac565d84e474cf75abf7a3553feeaa634caae9a556f3783b654bcf256`; daemon `34e8369c2a7d6922dd2bdd76e55a633a2a1a54329f6563faab7098943e61f15a`; bundle `434511dc9bcdead28e96a379042e447c937ee24e36d09ae098894528f5117897`; `release` build |
| Image | `layerfs-bench:v2`, Id `sha256:aac5da5477513dc5fcb8ef45d2b364d8e694cc709c541732627f3d83986854e7`, recipe at `8087786`; `bin/fio` `5ce1f84164580e8e1a46cb04d2e0578191d882694a0338a46d06ead5ea36e205`; `bin/mdtest` `12373d6ef02e40d6400ccec9ee6b4014c20446aee483120359096dd3593178b5c`; `PACKAGES` 603 pkgs; `S1_BYTES` 501,697,419 B |
| Machine | built-in `docker` on `x86_64` WSL2, 24 CPUs / 19 GiB host (unthrottled; #218 reference is 8 CPUs / 8 GB) |
| Store | PostgreSQL 17.12 (`postgres:17.12`, `sha256:97fb53376be3e4fb1a8a61421daa69dcc3bf2fa39bda3259f5245f9a455af1a9`), `synchronous_commit=local`, server in Docker on `127.0.0.1:54329` (`--cpus 4`, `--memory 4g`) |
| Host load | 1-minute load average 0.86 → 0.98 |
| Free disk | host 1009.1 GB → 1009.3 GB; Docker 939.8 GiB → 940.0 GiB |
| Wall time | 304.0 s for the whole suite: every row's preparation, timed calls and cleanup (batch timer) |
| Runner | `shared/` at `b92beeb`; `python3 fs-workspace-lifecycle/branch-count/src/run.py --env /bench/campaign-2026-12-02/env.json --store postgresql` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| B2 | N=1 | 107.5 | 44.5 | 65.5 | 4.8 |
| B2 | N=100 | 132.2 | 46.8 | 79.2 | 7.5 |
| B2 | N=1000 | 135.2 | 48.1 | 78.0 | 6.3 |
| B4 | N=1 | 111.1 | — | — | 9.1 |
| B4 | N=100 | 109.7 | — | — | 5.8 |
| B4 | N=1000 | 127.3 | — | — | 6.9 |

### By size

A time grows with size only when the largest is more than 2× the smallest **and** more than 5 ms slower.

| Case | Phase | N=1 | N=100 | N=1000 | Grows with size? |
| --- | --- | ---: | ---: | ---: | --- |
| B2 | Mount | 107.5 | 132.2 | 135.2 | no |
| B2 | Exec | 44.5 | 46.8 | 48.1 | no |
| B2 | Commit | 65.5 | 79.2 | 78.0 | no |
| B2 | Unmount | 4.8 | 7.5 | 6.3 | no |
| B4 | Mount | 111.1 | 109.7 | 127.3 | no |
| B4 | Unmount | 9.1 | 5.8 | 6.9 | no |

## Observations

- B2 Mount across N=1/100/1000: 107.5 / 132.2 / 135.2 ms (grows: no); Commit: 65.5 / 79.2 / 78.0 ms (grows: no).
- B4 Mount across N=1/100/1000: 111.1 / 109.7 / 127.3 ms (grows: no).
- Preparation times (outside timers): B2 N=1: 2.0s, B2 N=100: 13.6s, B2 N=1000: 118.5s, B4 N=1: 2.0s, B4 N=100: 14.1s, B4 N=1000: 128.3s.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Machine: built-in `docker` on `x86_64` WSL2, 24 CPUs / 19 GiB host (unthrottled; #218 reference is 8 CPUs / 8 GB) (`layerfs-bench:v2` image); timings are diagnostics with uncontrolled caches (INELIGIBLE).
- N=1000 rows declare up to 300 s Store preparation budget.
- PostgreSQL Store uses `synchronous_commit=local`: each Commit waits for the server's disk sync, whereas a SQLite `normal` Commit does not.

## Cleanup

COMPLETE
