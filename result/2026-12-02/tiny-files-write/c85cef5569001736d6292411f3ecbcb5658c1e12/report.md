# tiny-files-write — 2026-12-02

**8 of 8 rows ran; none failed; all times are diagnostics.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-workspace-one-shot` / `tiny-files-write`, spec [layerfs-project#219](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/219) |
| LayerFS | `c85cef5569001736d6292411f3ecbcb5658c1e12`; CLI `62eac40ac565d84e474cf75abf7a3553feeaa634caae9a556f3783b654bcf256`; daemon `34e8369c2a7d6922dd2bdd76e55a633a2a1a54329f6563faab7098943e61f15a`; bundle `434511dc9bcdead28e96a379042e447c937ee24e36d09ae098894528f5117897`; `release` build |
| Image | `layerfs-bench:v2`, Id `sha256:aac5da5477513dc5fcb8ef45d2b364d8e694cc709c541732627f3d83986854e7`, recipe at `8087786`; `bin/fio` `5ce1f84164580e8e1a46cb04d2e0578191d882694a0338a46d06ead5ea36e205`; `bin/mdtest` `12373d6ef02e40d6400ccec9ee6b4014c20446aee483120359096dd3593178b5c`; `PACKAGES` 603 pkgs; `S1_BYTES` 501,697,419 B |
| Machine | built-in `docker` on `x86_64` WSL2, 24 CPUs / 19 GiB host (unthrottled; #218 reference is 8 CPUs / 8 GB) |
| Store | SQLite, `normal` profile, on the `docker` machine |
| Host load | 1-minute load average 1.11 → 1.37 |
| Free disk | host 1013.5 GB → 1013.5 GB; Docker 943.9 GiB → 943.9 GiB |
| Runner | `shared/` at `cbce6dc`; `python3 fs-workspace-one-shot/tiny-files-write/src/run.py --env /bench/campaign-2026-12-02/env.json` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| T4 | 1k | 28.5 | 14.1 | 8.8 | 5.4 |
| T4 | 10k | 30.6 | 13.6 | 15.0 | 5.8 |
| T4 | 100k | 26.3 | 19.3 | 21.1 | 3.8 |
| T5 | 1k | 24.7 | 345.7 | 115.8 | 5.9 |
| T5 | 10k | 25.6 | 3492.9 | 1108.6 | 16.5 |
| T6 | 1k | 39.5 | 230.4 | 47.9 | 4.6 |
| T6 | 10k | 51.3 | 2208.4 | 445.7 | 7.8 |
| T6 | 100k | 28.1 | 24487.8 | 5006.9 | 37.6 |

### By size

A time grows with size only when the largest is more than 2× the smallest **and** more than 5 ms slower.

| Case | Phase | 1k | 10k | 100k | Grows with size? |
| --- | --- | ---: | ---: | ---: | --- |
| T4 | Mount | 28.5 | 30.6 | 26.3 | no |
| T4 | Exec | 14.1 | 13.6 | 19.3 | no |
| T4 | Commit | 8.8 | 15.0 | 21.1 | yes |
| T4 | Unmount | 5.4 | 5.8 | 3.8 | no |
| T5 | Mount | 24.7 | 25.6 | — | no |
| T5 | Exec | 345.7 | 3492.9 | — | yes |
| T5 | Commit | 115.8 | 1108.6 | — | yes |
| T5 | Unmount | 5.9 | 16.5 | — | yes |
| T6 | Mount | 39.5 | 51.3 | 28.1 | no |
| T6 | Exec | 230.4 | 2208.4 | 24487.8 | yes |
| T6 | Commit | 47.9 | 445.7 | 5006.9 | yes |
| T6 | Unmount | 4.6 | 7.8 | 37.6 | yes |

## Observations

- T4 Commit across 1k/10k/100k: 8.8 / 15.0 / 21.1 ms (grows with size: yes); Mount: 28.5 / 30.6 / 26.3 ms.
- T5 (1k created in empty Workspace): Exec 345.7 ms, Commit 115.8 ms, Unmount 5.9 ms.
- T5 (10k created in empty Workspace): Exec 3492.9 ms, Commit 1108.6 ms, Unmount 16.5 ms.
- T6 (delete all files) Commit across 1k/10k/100k: 47.9 / 445.7 / 5006.9 ms; Unmount: 4.6 / 7.8 / 37.6 ms.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Run on local x86_64 WSL2 with native Docker (`linux/amd64` `layerfs-bench:v2` image); timings are diagnostics with uncontrolled caches (INELIGIBLE).
- T5 10k and all 100k rows declare a 25 s row budget; 100k rows declare up to 300 s Store preparation budget.

## Cleanup

COMPLETE
