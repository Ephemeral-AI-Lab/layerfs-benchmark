# history-depth — 2026-12-02

**6 of 6 rows ran; none failed; all times are diagnostics.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-workspace-lifecycle` / `history-depth`, spec [layerfs-project#220](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/220) |
| LayerFS | `c85cef5569001736d6292411f3ecbcb5658c1e12`; CLI `62eac40ac565d84e474cf75abf7a3553feeaa634caae9a556f3783b654bcf256`; daemon `34e8369c2a7d6922dd2bdd76e55a633a2a1a54329f6563faab7098943e61f15a`; bundle `434511dc9bcdead28e96a379042e447c937ee24e36d09ae098894528f5117897`; `release` build |
| Image | `layerfs-bench:v2`, Id `sha256:aac5da5477513dc5fcb8ef45d2b364d8e694cc709c541732627f3d83986854e7`, recipe at `8087786`; `bin/fio` `5ce1f84164580e8e1a46cb04d2e0578191d882694a0338a46d06ead5ea36e205`; `bin/mdtest` `12373d6ef02e40d6400ccec9ee6b4014c20446aee483120359096dd3593178b5c`; `PACKAGES` 603 pkgs; `S1_BYTES` 501,697,419 B |
| Machine | built-in `docker` on `x86_64` WSL2, 24 CPUs / 19 GiB host (unthrottled; #218 reference is 8 CPUs / 8 GB) |
| Store | SQLite, `normal` profile, on the `docker` machine |
| Host load | 1-minute load average 1.12 → 1.12 |
| Free disk | host 1012.1 GB → 1012.1 GB; Docker 942.6 GiB → 942.6 GiB |
| Runner | `shared/` at `cbce6dc`; `python3 fs-workspace-lifecycle/history-depth/src/run.py --env /bench/campaign-2026-12-02/env.json` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| H1 | D=10 | 33.7 | 52.0 | 11.7 | 5.1 |
| H1 | D=100 | 31.0 | 47.3 | 18.7 | 6.5 |
| H1 | D=1000 | 47.1 | 49.2 | 14.0 | 4.7 |
| H2 | D=10 | 55.2 | — | — | 7.3 |
| H2 | D=100 | 36.5 | — | — | 5.2 |
| H2 | D=1000 | 31.2 | — | — | 5.5 |

### By size

A time grows with size only when the largest is more than 2× the smallest **and** more than 5 ms slower.

| Case | Phase | D=10 | D=100 | D=1000 | Grows with size? |
| --- | --- | ---: | ---: | ---: | --- |
| H1 | Mount | 33.7 | 31.0 | 47.1 | no |
| H1 | Exec | 52.0 | 47.3 | 49.2 | no |
| H1 | Commit | 11.7 | 18.7 | 14.0 | no |
| H1 | Unmount | 5.1 | 6.5 | 4.7 | no |
| H2 | Mount | 55.2 | 36.5 | 31.2 | no |
| H2 | Unmount | 7.3 | 5.2 | 5.5 | no |

## Observations

- H1 Mount across D=10/100/1000: 33.7 / 31.0 / 47.1 ms (grows: no); Commit: 11.7 / 18.7 / 14.0 ms (grows: no).
- H2 Mount across D=10/100/1000: 55.2 / 36.5 / 31.2 ms (grows: no).
- Preparation times (outside timers): H1 D=10: 1.3s, H1 D=100: 2.6s, H1 D=1000: 18.5s, H2 D=10: 1.0s, H2 D=100: 2.6s, H2 D=1000: 17.7s.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Run on local x86_64 WSL2 with native Docker (`linux/amd64` `layerfs-bench:v2` image); timings are diagnostics with uncontrolled caches (INELIGIBLE).
- D=1000 rows declare up to 300 s Store preparation budget.

## Cleanup

COMPLETE
