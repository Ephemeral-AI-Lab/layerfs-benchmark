# compact — 2026-12-02

**2 of 2 rows ran; none failed.**

Nothing is timed. Bytes come from `store get --with stats` and `commit list --detail`; the Store's own `dedupe` field is not used.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-storage` / `compact`, spec [layerfs-project#221](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/221) |
| LayerFS | `c85cef5569001736d6292411f3ecbcb5658c1e12`; CLI `62eac40ac565d84e474cf75abf7a3553feeaa634caae9a556f3783b654bcf256`; daemon `34e8369c2a7d6922dd2bdd76e55a633a2a1a54329f6563faab7098943e61f15a`; bundle `434511dc9bcdead28e96a379042e447c937ee24e36d09ae098894528f5117897`; `release` build |
| Image | `layerfs-bench:v2`, Id `sha256:aac5da5477513dc5fcb8ef45d2b364d8e694cc709c541732627f3d83986854e7`, recipe at `8087786`; `bin/fio` `5ce1f84164580e8e1a46cb04d2e0578191d882694a0338a46d06ead5ea36e205`; `bin/mdtest` `12373d6ef02e40d6400ccec9ee6b4014c20446aee483120359096dd3593178b5c`; `PACKAGES` 603 pkgs; `S1_BYTES` 501,697,419 B |
| Machine | built-in `docker` on `x86_64` WSL2, 24 CPUs / 19 GiB host (unthrottled; #218 reference is 8 CPUs / 8 GB) |
| Store | SQLite, `normal` profile, on this computer (file and init routes) or the `docker` machine (Workspace route), per the Route column |
| Host load | 1-minute load average 1.10 → 1.08 |
| Free disk | host 1011.9 GB → 1011.9 GB; Docker 942.4 GiB → 942.4 GiB |
| Runner | `shared/` at `cbce6dc`; `python3 fs-storage/compact/src/run.py --env /bench/campaign-2026-12-02/env.json` |

## Headline

| Case | Route | Commits | Raw MB | Stored MB | Raw ÷ stored | Dedup × | Compression × | Whole-file unique B |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| R1 | file | 101 | 6744.39 | 10.15 | 664.48× | 92.15× | 9.06× | 67,592,488 |
| R2 | file | 501 | 33454.55 | 9.80 | 3413.13× | 357.23× | 10.55× | 68,404,988 |

- Raw = Σ Commit `size`. Stored = final Store `size` − empty-Store `size` (SQLite file + WAL).
- Dedup = Raw ÷ Σ `new_canonical_bytes`. Compression = Σ `new_canonical_bytes` ÷ Σ `new_stored_bytes`.
- Whole-file unique = what an overlayfs or Docker-layer copy-up would store.

### Per Commit

#### R1

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 66,779,988 | 68,021,406 | 7,882,134 | 2,139,288 | 10,117,120 |
| 2 | file | 66,780,471 | 59,507 | 2,033 | 1,155 | 10,937,032 |
| 3 | file | 66,769,136 | 53,749 | 4,208 | 3,634 | 10,937,032 |
| 4 | file | 66,769,186 | 68,088 | 1,364 | 963 | 10,937,032 |
| 5 | file | 66,760,244 | 46,788 | 1,447 | 1,231 | 10,937,032 |
| 6 | file | 66,760,294 | 40,714 | 1,747 | 886 | 10,937,032 |
| 97 | file | 66,780,021 | 43,608 | 1,552 | 936 | 11,215,488 |
| 98 | file | 66,780,076 | 57,334 | 1,573 | 855 | 11,215,488 |
| 99 | file | 66,780,131 | 50,479 | 1,891 | 783 | 11,215,488 |
| 100 | file | 66,781,031 | 43,369 | 1,271 | 1,001 | 11,215,488 |
| 101 | file | 66,781,075 | 45,694 | 1,979 | 959 | 11,215,488 |

#### R2

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 66,779,988 | 68,021,406 | 7,882,155 | 2,135,171 | 10,096,640 |
| 2 | file | 66,780,471 | 59,507 | 2,036 | 1,158 | 10,895,952 |
| 3 | file | 66,769,136 | 53,749 | 4,213 | 3,639 | 10,895,952 |
| 4 | file | 66,769,186 | 68,088 | 1,362 | 961 | 10,895,952 |
| 5 | file | 66,760,244 | 46,788 | 1,449 | 1,233 | 10,895,952 |
| 6 | file | 66,760,294 | 40,714 | 1,747 | 886 | 10,895,952 |
| 497 | file | 66,780,899 | 42,304 | 1,359 | 1,129 | 13,107,456 |
| 498 | file | 66,780,949 | 52,285 | 1,509 | 870 | 13,107,456 |
| 499 | file | 66,780,999 | 51,629 | 1,504 | 876 | 13,107,456 |
| 500 | file | 66,781,060 | 45,878 | 1,615 | 863 | 13,107,456 |
| 501 | file | 66,781,099 | 37,022 | 1,163 | 863 | 13,107,456 |

### Compact

#### R1

| Item | Before | After |
| --- | ---: | ---: |
| Store `size` B | 11,215,488 | 10,424,320 |
| `stored_bytes` | 8,081,073 | 8,081,073 |
| Branches | 21 | 6 |

`store compact` answer: `freed_bytes` 0, `dead_bytes` 147,011, `reusable_bytes` 0, `peak_temp_bytes` 0, `residue_bytes` 0, `zero_reasons` `[{'field': 'discarded_bytes', 'reason': 'none-path'}, {'field': 'freed_bytes', 'reason': 'none-path'}, {'field': 'reusable_bytes', 'reason': 'none-path'}, {'field': 'peak_temp_bytes', 'reason': 'none-path'}]`.

#### R2

| Item | Before | After |
| --- | ---: | ---: |
| Store `size` B | 13,107,456 | 10,076,160 |
| `stored_bytes` | 8,878,978 | 7,980,736 |
| Branches | 101 | 11 |

`store compact` answer: `freed_bytes` 2,297,856, `dead_bytes` 888,179, `reusable_bytes` 0, `peak_temp_bytes` 10,694,656, `residue_bytes` 0, `zero_reasons` `[{'field': 'reusable_bytes', 'reason': 'no-free-pages'}]`.

## Observations

- R1: `freed_bytes` = 0 B (`dead_bytes` = 147,011 B, `reusable_bytes` = 0 B); Store `size` 11.22 MB → 10.42 MB; `stored_bytes` 8.08 MB → 8.08 MB.
- R2: `freed_bytes` = 2,297,856 B (`dead_bytes` = 888,179 B, `reusable_bytes` = 0 B); Store `size` 13.11 MB → 10.08 MB; `stored_bytes` 8.88 MB → 7.98 MB.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Run on local x86_64 WSL2; nothing timed; host `file` route; 2.0 `store compact --detail` used unmodified.
- For readability, Per Commit tables on >30-commit rows display base + first 5 + last 5 Commits; Headline aggregates all Commits.

## Cleanup

COMPLETE
