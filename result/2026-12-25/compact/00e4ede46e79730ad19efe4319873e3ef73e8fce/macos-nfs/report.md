# compact — 2026-12-25

**2 of 2 rows ran; none failed; macOS native NFS (Apple M2, archived 14-PR legacy, layerfs-project#423).**

Nothing is timed. Bytes come from `store get --with stats` and `commit list --detail`; the Store's own `dedupe` field is not used.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-storage` / `compact`, spec [layerfs-project#221](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/221) |
| LayerFS | `00e4ede46e79730ad19efe4319873e3ef73e8fce`; CLI `a77ed428e7946fe7342bdb495c05e2b3f4334d9d6eadfc637f3f82f2b308d2b6`, daemon `63a010aee1c28f65828d32c916fe8c31da5aaa17d5bdec00d49b39158350d1de`; `release` build; archived 14-PR branch `jiangkoumo/layerfs:mac-nfs-wave1-legacy` ([layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423)) |
| Image | none (native `macos-host` host-process Sandbox; no container image) |
| Machine | native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Store | SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Host load | 1-minute load average 4.12 → 4.00 |
| Free disk | host 89.4 GB → 89.4 GB |
| Wall time | 13.6 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `3b067b9` (`mac/native-runner` native macOS harness); `python3 fs-storage/compact/src/run.py --env env-legacy.json` |

## Headline

| Case | Route | Commits | Raw MB | Stored MB | Raw ÷ stored | Dedup × | Compression × | Whole-file unique B |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| R1 | file | 101 | 6744.39 | 10.10 | 667.98× | 92.15× | 9.06× | 67,592,488 |
| R2 | file | 501 | 33454.55 | 9.75 | 3431.77× | 357.23× | 10.55× | 68,404,988 |

- Raw = Σ Commit `size`. Stored = final Store `size` − empty-Store `size` (SQLite file + WAL).
- Dedup = Raw ÷ Σ `new_canonical_bytes`. Compression = Σ `new_canonical_bytes` ÷ Σ `new_stored_bytes`.
- Whole-file unique = what an overlayfs or Docker-layer copy-up would store.

### Per Commit

#### R1

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 66,779,988 | 68,021,406 | 7,881,100 | 2,074,797 | 18,907,648 |
| 2 | file | 66,780,471 | 59,507 | 2,031 | 1,153 | 19,719,288 |
| 3 | file | 66,769,136 | 53,749 | 4,217 | 3,643 | 19,719,288 |
| 4 | file | 66,769,186 | 68,088 | 1,363 | 962 | 19,719,288 |
| 5 | file | 66,760,244 | 46,788 | 1,452 | 1,236 | 19,719,288 |
| 6 | file | 66,760,294 | 40,714 | 1,746 | 885 | 19,719,288 |
| 97 | file | 66,780,021 | 43,608 | 1,548 | 932 | 14,553,088 |
| 98 | file | 66,780,076 | 57,334 | 1,570 | 852 | 14,553,088 |
| 99 | file | 66,780,131 | 50,479 | 1,882 | 774 | 14,553,088 |
| 100 | file | 66,781,031 | 43,369 | 1,270 | 1,000 | 14,553,088 |
| 101 | file | 66,781,075 | 45,694 | 1,971 | 951 | 14,553,088 |

#### R2

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 66,779,988 | 68,021,406 | 7,881,101 | 2,074,797 | 18,907,648 |
| 2 | file | 66,780,471 | 59,507 | 2,035 | 1,157 | 19,797,568 |
| 3 | file | 66,769,136 | 53,749 | 4,223 | 3,649 | 19,797,568 |
| 4 | file | 66,769,186 | 68,088 | 1,364 | 963 | 19,797,568 |
| 5 | file | 66,760,244 | 46,788 | 1,448 | 1,232 | 19,797,568 |
| 6 | file | 66,760,294 | 40,714 | 1,749 | 888 | 19,797,568 |
| 497 | file | 66,780,899 | 42,304 | 1,362 | 1,132 | 16,486,400 |
| 498 | file | 66,780,949 | 52,285 | 1,509 | 870 | 16,486,400 |
| 499 | file | 66,780,999 | 51,629 | 1,498 | 870 | 16,486,400 |
| 500 | file | 66,781,060 | 45,878 | 1,613 | 861 | 16,486,400 |
| 501 | file | 66,781,099 | 37,022 | 1,162 | 862 | 16,486,400 |

### Compact

#### R1

| Item | Before | After |
| --- | ---: | ---: |
| Store `size` B | 14,553,088 | 10,371,072 |
| `stored_bytes` | 8,079,977 | 8,079,977 |
| Branches | 21 | 6 |

`store compact` answer: `freed_bytes` 0, `dead_bytes` 146,994, `reusable_bytes` 0, `peak_temp_bytes` 0, `residue_bytes` 0, `zero_reasons` `[{'field': 'discarded_bytes', 'reason': 'none-path'}, {'field': 'freed_bytes', 'reason': 'none-path'}, {'field': 'reusable_bytes', 'reason': 'none-path'}, {'field': 'peak_temp_bytes', 'reason': 'none-path'}]`.

#### R2

| Item | Before | After |
| --- | ---: | ---: |
| Store `size` B | 16,486,400 | 10,022,912 |
| `stored_bytes` | 8,878,393 | 7,979,770 |
| Branches | 101 | 11 |

`store compact` answer: `freed_bytes` 2,306,048, `dead_bytes` 888,559, `reusable_bytes` 0, `peak_temp_bytes` 10,649,600, `residue_bytes` 0, `zero_reasons` `[{'field': 'reusable_bytes', 'reason': 'no-free-pages'}]`.

## Observations

- R1: `freed_bytes` = 0 B (`dead_bytes` = 146,994 B, `reusable_bytes` = 0 B); Store `size` 14.55 MB → 10.37 MB; `stored_bytes` 8.08 MB → 8.08 MB.
- R2: `freed_bytes` = 2,306,048 B (`dead_bytes` = 888,559 B, `reusable_bytes` = 0 B); Store `size` 16.49 MB → 10.02 MB; `stored_bytes` 8.88 MB → 7.98 MB.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Machine: native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)); nothing timed; `file` route; 2.0 `store compact --detail` used unmodified.
- For readability, Per Commit tables on >30-commit rows display base + first 5 + last 5 Commits; Headline aggregates all Commits.
- Persistence & comparison context: SQLite `normal` profile (`WAL`, `synchronous=NORMAL`), `Durable: NOT_RUN` (disabled by owner until explicit reauthorization), `n=1` per row; part of the 3-arm macOS native NFS comparison (`upstream` `068bba1d61` vs 4-PR `47cbcf6c45` vs archived 14-PR `00e4ede46e`) summarized in [layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423).

## Cleanup

COMPLETE
