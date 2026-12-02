# branch-count — 2026-12-02

**6 of 6 rows ran; none failed; all times are diagnostics.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-workspace-lifecycle` / `branch-count`, spec [layerfs-project#220](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/220) |
| LayerFS | `c85cef5569001736d6292411f3ecbcb5658c1e12`; CLI `62eac40ac565d84e474cf75abf7a3553feeaa634caae9a556f3783b654bcf256`; daemon `34e8369c2a7d6922dd2bdd76e55a633a2a1a54329f6563faab7098943e61f15a`; bundle `434511dc9bcdead28e96a379042e447c937ee24e36d09ae098894528f5117897`; `release` build |
| Image | `layerfs-bench:v2`, Id `sha256:aac5da5477513dc5fcb8ef45d2b364d8e694cc709c541732627f3d83986854e7`, recipe at `8087786`; `bin/fio` `5ce1f84164580e8e1a46cb04d2e0578191d882694a0338a46d06ead5ea36e205`; `bin/mdtest` `12373d6ef02e40d6400ccec9ee6b4014c20446aee483120359096dd3593178b5c`; `PACKAGES` 603 pkgs; `S1_BYTES` 501,697,419 B |
| Machine | built-in `docker` on `x86_64` WSL2, 24 CPUs / 19 GiB host (unthrottled; #218 reference is 8 CPUs / 8 GB) |
| Store | SQLite, `normal` profile, on the `docker` machine |
| Host load | 1-minute load average 1.12 → 1.05 |
| Free disk | host 1012.1 GB → 1012.1 GB; Docker 942.6 GiB → 942.6 GiB |
| Runner | `shared/` at `cbce6dc`; `python3 fs-workspace-lifecycle/branch-count/src/run.py --env /bench/campaign-2026-12-02/env.json` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| B2 | N=1 | 31.0 | 40.2 | 30.8 | 8.3 |
| B2 | N=100 | 49.7 | 44.4 | 26.1 | 4.7 |
| B2 | N=1000 | 51.1 | 43.0 | 36.0 | 5.2 |
| B4 | N=1 | 28.0 | — | — | 4.8 |
| B4 | N=100 | 27.0 | — | — | 5.2 |
| B4 | N=1000 | 24.9 | — | — | 4.5 |

### By size

A time grows with size only when the largest is more than 2× the smallest **and** more than 5 ms slower.

| Case | Phase | N=1 | N=100 | N=1000 | Grows with size? |
| --- | --- | ---: | ---: | ---: | --- |
| B2 | Mount | 31.0 | 49.7 | 51.1 | no |
| B2 | Exec | 40.2 | 44.4 | 43.0 | no |
| B2 | Commit | 30.8 | 26.1 | 36.0 | no |
| B2 | Unmount | 8.3 | 4.7 | 5.2 | no |
| B4 | Mount | 28.0 | 27.0 | 24.9 | no |
| B4 | Unmount | 4.8 | 5.2 | 4.5 | no |

## Observations

- B2 Mount across N=1/100/1000: 31.0 / 49.7 / 51.1 ms (grows: no); Commit: 30.8 / 26.1 / 36.0 ms (grows: no).
- B4 Mount across N=1/100/1000: 28.0 / 27.0 / 24.9 ms (grows: no).
- Preparation times (outside timers): B2 N=1: 0.9s, B2 N=100: 4.4s, B2 N=1000: 38.5s, B4 N=1: 1.0s, B4 N=100: 4.6s, B4 N=1000: 35.7s.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Run on local x86_64 WSL2 with native Docker (`linux/amd64` `layerfs-bench:v2` image); timings are diagnostics with uncontrolled caches (INELIGIBLE).
- N=1000 rows declare up to 300 s Store preparation budget.

## Cleanup

COMPLETE
