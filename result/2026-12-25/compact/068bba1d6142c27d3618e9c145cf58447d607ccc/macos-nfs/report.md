# compact — 2026-12-25

**2 of 2 rows ran; none failed; macOS native NFS (Apple M2, upstream main, layerfs-project#423).**

Nothing is timed. Bytes come from `store get --with stats` and `commit list --detail`; the Store's own `dedupe` field is not used.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-storage` / `compact`, spec [layerfs-project#221](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/221) |
| LayerFS | `068bba1d6142c27d3618e9c145cf58447d607ccc`; CLI `7f967a00fd08b64c44160d1e19f1d7f8eddca29a1c1b82bf40865014f00860ab`, daemon `ec271a67e0cc2a4ae7625db8948241e4ba1d743b15dc4ed0b5a503fb6bafc63f`; `release` build; `Ephemeral-AI-Lab/layerfs` `main` ([layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423)) |
| Image | none (native `macos-host` host-process Sandbox; no container image) |
| Machine | native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Store | SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Host load | 1-minute load average 2.43 → 2.55 |
| Free disk | host 96.3 GB → 96.3 GB |
| Wall time | 11.8 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `3b067b9` (`mac/native-runner` native macOS harness); `python3 fs-storage/compact/src/run.py --env env-upstream.json` |

## Headline

| Case | Route | Commits | Raw MB | Stored MB | Raw ÷ stored | Dedup × | Compression × | Whole-file unique B |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| R1 | file | 101 | 6744.39 | 10.11 | 666.90× | 92.15× | 9.06× | 67,592,488 |
| R2 | file | 501 | 33454.55 | 9.75 | 3431.77× | 357.23× | 10.55× | 68,404,988 |

- Raw = Σ Commit `size`. Stored = final Store `size` − empty-Store `size` (SQLite file + WAL).
- Dedup = Raw ÷ Σ `new_canonical_bytes`. Compression = Σ `new_canonical_bytes` ÷ Σ `new_stored_bytes`.
- Whole-file unique = what an overlayfs or Docker-layer copy-up would store.

### Per Commit

#### R1

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 66,779,988 | 68,021,406 | 7,881,065 | 2,074,797 | 18,969,352 |
| 2 | file | 66,780,471 | 59,507 | 2,037 | 1,159 | 19,826,312 |
| 3 | file | 66,769,136 | 53,749 | 4,213 | 3,639 | 19,826,312 |
| 4 | file | 66,769,186 | 68,088 | 1,364 | 963 | 19,826,312 |
| 5 | file | 66,760,244 | 46,788 | 1,450 | 1,234 | 19,826,312 |
| 6 | file | 66,760,294 | 40,714 | 1,743 | 882 | 19,826,312 |
| 97 | file | 66,780,021 | 43,608 | 1,553 | 937 | 14,565,376 |
| 98 | file | 66,780,076 | 57,334 | 1,574 | 856 | 14,565,376 |
| 99 | file | 66,780,131 | 50,479 | 1,887 | 779 | 14,565,376 |
| 100 | file | 66,781,031 | 43,369 | 1,267 | 997 | 14,565,376 |
| 101 | file | 66,781,075 | 45,694 | 1,979 | 959 | 14,565,376 |

#### R2

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 66,779,988 | 68,021,406 | 7,881,065 | 2,074,797 | 18,969,352 |
| 2 | file | 66,780,471 | 59,507 | 2,034 | 1,156 | 19,888,112 |
| 3 | file | 66,769,136 | 53,749 | 4,209 | 3,635 | 19,888,112 |
| 4 | file | 66,769,186 | 68,088 | 1,364 | 963 | 19,888,112 |
| 5 | file | 66,760,244 | 46,788 | 1,448 | 1,232 | 19,888,112 |
| 6 | file | 66,760,294 | 40,714 | 1,747 | 886 | 19,888,112 |
| 497 | file | 66,780,899 | 42,304 | 1,366 | 1,136 | 16,506,880 |
| 498 | file | 66,780,949 | 52,285 | 1,514 | 875 | 16,506,880 |
| 499 | file | 66,780,999 | 51,629 | 1,502 | 874 | 16,506,880 |
| 500 | file | 66,781,060 | 45,878 | 1,614 | 862 | 16,506,880 |
| 501 | file | 66,781,099 | 37,022 | 1,162 | 862 | 16,506,880 |

### Compact

#### R1

| Item | Before | After |
| --- | ---: | ---: |
| Store `size` B | 14,565,376 | 10,387,456 |
| `stored_bytes` | 8,080,019 | 8,080,019 |
| Branches | 21 | 6 |

`store compact` answer: `freed_bytes` 0, `dead_bytes` 147,038, `reusable_bytes` 0, `peak_temp_bytes` 0, `residue_bytes` 0, `zero_reasons` `[{'field': 'discarded_bytes', 'reason': 'none-path'}, {'field': 'freed_bytes', 'reason': 'none-path'}, {'field': 'reusable_bytes', 'reason': 'none-path'}, {'field': 'peak_temp_bytes', 'reason': 'none-path'}]`.

#### R2

| Item | Before | After |
| --- | ---: | ---: |
| Store `size` B | 16,506,880 | 10,022,912 |
| `stored_bytes` | 8,877,894 | 7,979,705 |
| Branches | 101 | 11 |

`store compact` answer: `freed_bytes` 2,318,336, `dead_bytes` 888,130, `reusable_bytes` 0, `peak_temp_bytes` 10,649,600, `residue_bytes` 0, `zero_reasons` `[{'field': 'reusable_bytes', 'reason': 'no-free-pages'}]`.

## Observations

- R1: `freed_bytes` = 0 B (`dead_bytes` = 147,038 B, `reusable_bytes` = 0 B); Store `size` 14.57 MB → 10.39 MB; `stored_bytes` 8.08 MB → 8.08 MB.
- R2: `freed_bytes` = 2,318,336 B (`dead_bytes` = 888,130 B, `reusable_bytes` = 0 B); Store `size` 16.51 MB → 10.02 MB; `stored_bytes` 8.88 MB → 7.98 MB.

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
