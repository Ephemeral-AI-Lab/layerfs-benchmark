# tiny-files-read — 2026-12-02

**9 of 9 rows ran; none failed; all times are diagnostics.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-workspace-one-shot` / `tiny-files-read`, spec [layerfs-project#219](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/219) |
| LayerFS | `c85cef5569001736d6292411f3ecbcb5658c1e12`; CLI `62eac40ac565d84e474cf75abf7a3553feeaa634caae9a556f3783b654bcf256`; daemon `34e8369c2a7d6922dd2bdd76e55a633a2a1a54329f6563faab7098943e61f15a`; bundle `434511dc9bcdead28e96a379042e447c937ee24e36d09ae098894528f5117897`; `release` build |
| Image | `layerfs-bench:v2`, Id `sha256:aac5da5477513dc5fcb8ef45d2b364d8e694cc709c541732627f3d83986854e7`, recipe at `8087786`; `bin/fio` `5ce1f84164580e8e1a46cb04d2e0578191d882694a0338a46d06ead5ea36e205`; `bin/mdtest` `12373d6ef02e40d6400ccec9ee6b4014c20446aee483120359096dd3593178b5c`; `PACKAGES` 603 pkgs; `S1_BYTES` 501,697,419 B |
| Machine | built-in `docker` on `x86_64` WSL2, 24 CPUs / 19 GiB host (unthrottled; #218 reference is 8 CPUs / 8 GB) |
| Store | SQLite, `normal` profile, on the `docker` machine |
| Host load | 1-minute load average 0.47 → 1.11 |
| Free disk | host 1013.9 GB → 1013.5 GB; Docker 944.3 GiB → 943.9 GiB |
| Runner | `shared/` at `cbce6dc`; `python3 fs-workspace-one-shot/tiny-files-read/src/run.py --env /bench/campaign-2026-12-02/env.json` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| T1 | 1k | 47.2 | 93.2 | 3.0 | 3.9 |
| T1 | 10k | 38.9 | 813.7 | 3.0 | 8.5 |
| T1 | 100k | 34.6 | 7636.7 | 2.7 | 67.9 |
| T2 | 1k | 32.6 | 226.8 | 2.8 | 4.2 |
| T2 | 10k | 52.2 | 2287.3 | 2.9 | 11.5 |
| T2 | 100k | 37.4 | 23694.4 | 3.1 | 97.7 |
| T3 | 1k | 29.3 | 95.6 | 2.9 | 5.0 |
| T3 | 10k | 52.0 | 667.7 | 2.9 | 8.5 |
| T3 | 100k | 40.1 | 7575.9 | 3.1 | 69.1 |

### By size

A time grows with size only when the largest is more than 2× the smallest **and** more than 5 ms slower.

| Case | Phase | 1k | 10k | 100k | Grows with size? |
| --- | --- | ---: | ---: | ---: | --- |
| T1 | Mount | 47.2 | 38.9 | 34.6 | no |
| T1 | Exec | 93.2 | 813.7 | 7636.7 | yes |
| T1 | Commit | 3.0 | 3.0 | 2.7 | no |
| T1 | Unmount | 3.9 | 8.5 | 67.9 | yes |
| T2 | Mount | 32.6 | 52.2 | 37.4 | no |
| T2 | Exec | 226.8 | 2287.3 | 23694.4 | yes |
| T2 | Commit | 2.8 | 2.9 | 3.1 | no |
| T2 | Unmount | 4.2 | 11.5 | 97.7 | yes |
| T3 | Mount | 29.3 | 52.0 | 40.1 | no |
| T3 | Exec | 95.6 | 667.7 | 7575.9 | yes |
| T3 | Commit | 2.9 | 2.9 | 3.1 | no |
| T3 | Unmount | 5.0 | 8.5 | 69.1 | yes |

## Observations

- T1 Mount across 1k/10k/100k: 47.2 / 38.9 / 34.6 ms (grows with size: no); Exec: 93.2 / 813.7 / 7636.7 ms.
- T2 Mount across 1k/10k/100k: 32.6 / 52.2 / 37.4 ms (grows with size: no); Exec: 226.8 / 2287.3 / 23694.4 ms.
- T3 Mount across 1k/10k/100k: 29.3 / 52.0 / 40.1 ms (grows with size: no); Exec: 95.6 / 667.7 / 7575.9 ms.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Run on local x86_64 WSL2 with native Docker (`linux/amd64` `layerfs-bench:v2` image); timings are diagnostics with uncontrolled caches (INELIGIBLE).
- 100k rows declare up to 300 s Store preparation budget and 25 s row execution budget; read-only host input trees reused across independent per-row Stores.

## Cleanup

COMPLETE
