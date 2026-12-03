# compact — 2026-12-03

**2 of 2 rows ran; none failed.**

Nothing is timed. Bytes come from `pg_database_size` (Store `size`), `store get --with stats`, and `commit list --detail`; the Store's own `dedupe` field is not used.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-storage` / `compact`, spec [layerfs-project#221](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/221) |
| LayerFS | `c85cef5569001736d6292411f3ecbcb5658c1e12`; CLI `62eac40ac565d84e474cf75abf7a3553feeaa634caae9a556f3783b654bcf256`; daemon `34e8369c2a7d6922dd2bdd76e55a633a2a1a54329f6563faab7098943e61f15a`; bundle `434511dc9bcdead28e96a379042e447c937ee24e36d09ae098894528f5117897`; `release` build |
| Image | `layerfs-bench:v2`, Id `sha256:aac5da5477513dc5fcb8ef45d2b364d8e694cc709c541732627f3d83986854e7`, recipe at `8087786`; `bin/fio` `5ce1f84164580e8e1a46cb04d2e0578191d882694a0338a46d06ead5ea36e205`; `bin/mdtest` `12373d6ef02e40d6400ccec9ee6b4014c20446aee483120359096dd3593178b5c`; `PACKAGES` 603 pkgs; `S1_BYTES` 501,697,419 B |
| Machine | built-in `docker` on `x86_64` WSL2, 24 CPUs / 19 GiB host (unthrottled; #218 reference is 8 CPUs / 8 GB) |
| Store | PostgreSQL 17.12 (`postgres:17.12`, `sha256:97fb53376be3e4fb1a8a61421daa69dcc3bf2fa39bda3259f5245f9a455af1a9`), `synchronous_commit=local`, server in Docker on `127.0.0.1:54329` (`--cpus 4`, `--memory 4g`) |
| Host load | 1-minute load average 1.23 → 1.07 |
| Free disk | host 1009.4 GB → 1009.4 GB; Docker 940.1 GiB → 940.1 GiB |
| Wall time | 82.0 s for the whole suite: every row's preparation, timed calls and cleanup (batch timer) |
| Runner | `shared/` at `b92beeb`; `python3 fs-storage/compact/src/run.py --env /bench/campaign-2026-12-02/env.json --store postgresql` |

## Headline

| Case | Route | Commits | Raw MB | Stored MB | Raw ÷ stored | Dedup × | Compression × | Whole-file unique B |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| R1 | file | 101 | 6744.39 | 12.48 | 540.22× | 92.15× | 9.06× | 67,592,488 |
| R2 | file | 501 | 33454.55 | 13.62 | 2457.16× | 357.23× | 10.55× | 68,404,988 |

- Raw = Σ Commit `size`. Stored = final Store `size` − empty-Store `size` (PostgreSQL `pg_database_size`).
- Dedup = Raw ÷ Σ `new_canonical_bytes`. Compression = Σ `new_canonical_bytes` ÷ Σ `new_stored_bytes`.
- Whole-file unique = what an overlayfs or Docker-layer copy-up would store.

### Per Commit

#### R1

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 66,779,988 | 68,021,406 | 7,882,033 | 4,449,488 | 20,772,531 |
| 2 | file | 66,780,471 | 59,507 | 2,037 | 1,159 | 20,846,259 |
| 3 | file | 66,769,136 | 53,749 | 4,215 | 3,641 | 20,846,259 |
| 4 | file | 66,769,186 | 68,088 | 1,362 | 961 | 20,846,259 |
| 5 | file | 66,760,244 | 46,788 | 1,449 | 1,233 | 20,846,259 |
| 6 | file | 66,760,294 | 40,714 | 1,745 | 884 | 20,846,259 |
| 97 | file | 66,780,021 | 43,608 | 1,548 | 932 | 21,362,355 |
| 98 | file | 66,780,076 | 57,334 | 1,572 | 854 | 21,362,355 |
| 99 | file | 66,780,131 | 50,479 | 1,891 | 783 | 21,362,355 |
| 100 | file | 66,781,031 | 43,369 | 1,271 | 1,001 | 21,362,355 |
| 101 | file | 66,781,075 | 45,694 | 1,974 | 954 | 21,362,355 |

#### R2

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 66,779,988 | 68,021,406 | 7,882,138 | 4,449,381 | 20,772,531 |
| 2 | file | 66,780,471 | 59,507 | 2,039 | 1,161 | 20,846,259 |
| 3 | file | 66,769,136 | 53,749 | 4,215 | 3,641 | 20,846,259 |
| 4 | file | 66,769,186 | 68,088 | 1,363 | 962 | 20,846,259 |
| 5 | file | 66,760,244 | 46,788 | 1,444 | 1,228 | 20,846,259 |
| 6 | file | 66,760,294 | 40,714 | 1,744 | 883 | 20,846,259 |
| 497 | file | 66,780,899 | 42,304 | 1,359 | 1,129 | 24,147,635 |
| 498 | file | 66,780,949 | 52,285 | 1,513 | 874 | 24,147,635 |
| 499 | file | 66,780,999 | 51,629 | 1,505 | 877 | 24,147,635 |
| 500 | file | 66,781,060 | 45,878 | 1,595 | 843 | 24,147,635 |
| 501 | file | 66,781,099 | 37,022 | 1,165 | 865 | 24,147,635 |

### Compact

#### R1

| Item | Before | After |
| --- | ---: | ---: |
| Store `size` B | 21,477,043 | 21,599,923 |
| `stored_bytes` | 8,080,928 | 8,080,928 |
| Branches | 21 | 6 |

`store compact` answer: `freed_bytes` 0, `dead_bytes` 146,985, `reusable_bytes` 0, `peak_temp_bytes` 0, `residue_bytes` 0, `zero_reasons` `[{'field': 'discarded_bytes', 'reason': 'none-path'}, {'field': 'freed_bytes', 'reason': 'none-path'}, {'field': 'reusable_bytes', 'reason': 'postgresql-in-place'}, {'field': 'peak_temp_bytes', 'reason': 'none-path'}]`.

#### R2

| Item | Before | After |
| --- | ---: | ---: |
| Store `size` B | 24,147,635 | 22,730,419 |
| `stored_bytes` | 8,878,866 | 7,990,791 |
| Branches | 101 | 11 |

`store compact` answer: `freed_bytes` 1,884,160, `dead_bytes` 888,075, `reusable_bytes` 0, `peak_temp_bytes` 20,972,688, `residue_bytes` 0, `zero_reasons` `[{'field': 'reusable_bytes', 'reason': 'postgresql-in-place'}]`.

## Observations

- R1: `freed_bytes` = 0 B (`dead_bytes` = 146,985 B, `reusable_bytes` = 0 B); Store `size` 21.48 MB → 21.60 MB; `stored_bytes` 8.08 MB → 8.08 MB.
- R2: `freed_bytes` = 1,884,160 B (`dead_bytes` = 888,075 B, `reusable_bytes` = 0 B); Store `size` 24.15 MB → 22.73 MB; `stored_bytes` 8.88 MB → 7.99 MB.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Machine: built-in `docker` on `x86_64` WSL2, 24 CPUs / 19 GiB host (unthrottled; #218 reference is 8 CPUs / 8 GB); nothing timed; `file` route; 2.0 `store compact --detail` used unmodified.
- For readability, Per Commit tables on >30-commit rows display base + first 5 + last 5 Commits; Headline aggregates all Commits.
- PostgreSQL Store uses `synchronous_commit=local`: each Commit waits for the server's disk sync, whereas a SQLite `normal` Commit does not.
- Store bytes are PostgreSQL database pages (`pg_database_size`) against a SQLite file: compare them as a direction only.

## Cleanup

COMPLETE
