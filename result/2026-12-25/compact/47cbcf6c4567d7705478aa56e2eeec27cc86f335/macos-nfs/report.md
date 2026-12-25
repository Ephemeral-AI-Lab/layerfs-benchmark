# compact — 2026-12-25

**2 of 2 rows ran; none failed; macOS native NFS (Apple M2, 4-PR NFS #1483+#1448+#1467+#1466, layerfs-project#423).**

Nothing is timed. Bytes come from `store get --with stats` and `commit list --detail`; the Store's own `dedupe` field is not used.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-storage` / `compact`, spec [layerfs-project#221](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/221) |
| LayerFS | `47cbcf6c4567d7705478aa56e2eeec27cc86f335`; CLI `229729bb007af4109bf3412d1f1f9dc6d0f1271e28e11ac050878aa07815e751`, daemon `158edbbabbbecb440bfd207325751a246645135c364e4e64416a421a7b09eed9`; `release` build; 4-PR NFS evaluation merge of `068bba1d61` + `#1483` (`845fac55f4`) + `#1448` (`4f6902f289`) + `#1467` (`83249e7d71`) + `#1466` (`2198ec9d8b`) ([layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423)) |
| Image | none (native `macos-host` host-process Sandbox; no container image) |
| Machine | native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Store | SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Host load | 1-minute load average 2.49 → 2.49 |
| Free disk | host 92.9 GB → 92.9 GB |
| Wall time | 11.7 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `3b067b9` (`mac/native-runner` native macOS harness); `python3 fs-storage/compact/src/run.py --env env-nfs4.json` |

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
| 1 | init | 66,779,988 | 68,021,406 | 7,881,060 | 2,078,893 | 18,882,928 |
| 2 | file | 66,780,471 | 59,507 | 2,039 | 1,161 | 19,727,528 |
| 3 | file | 66,769,136 | 53,749 | 4,217 | 3,643 | 19,727,528 |
| 4 | file | 66,769,186 | 68,088 | 1,365 | 964 | 19,727,528 |
| 5 | file | 66,760,244 | 46,788 | 1,450 | 1,234 | 19,727,528 |
| 6 | file | 66,760,294 | 40,714 | 1,748 | 887 | 19,727,528 |
| 97 | file | 66,780,021 | 43,608 | 1,547 | 931 | 14,557,184 |
| 98 | file | 66,780,076 | 57,334 | 1,578 | 860 | 14,557,184 |
| 99 | file | 66,780,131 | 50,479 | 1,889 | 781 | 14,557,184 |
| 100 | file | 66,781,031 | 43,369 | 1,271 | 1,001 | 14,557,184 |
| 101 | file | 66,781,075 | 45,694 | 1,979 | 959 | 14,557,184 |

#### R2

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 66,779,988 | 68,021,406 | 7,881,057 | 2,078,893 | 18,882,928 |
| 2 | file | 66,780,471 | 59,507 | 2,036 | 1,158 | 19,706,928 |
| 3 | file | 66,769,136 | 53,749 | 4,216 | 3,642 | 19,706,928 |
| 4 | file | 66,769,186 | 68,088 | 1,366 | 965 | 19,706,928 |
| 5 | file | 66,760,244 | 46,788 | 1,455 | 1,239 | 19,706,928 |
| 6 | file | 66,760,294 | 40,714 | 1,744 | 883 | 19,706,928 |
| 497 | file | 66,780,899 | 42,304 | 1,363 | 1,133 | 16,486,400 |
| 498 | file | 66,780,949 | 52,285 | 1,512 | 873 | 16,486,400 |
| 499 | file | 66,780,999 | 51,629 | 1,503 | 875 | 16,486,400 |
| 500 | file | 66,781,060 | 45,878 | 1,614 | 862 | 16,486,400 |
| 501 | file | 66,781,099 | 37,022 | 1,165 | 865 | 16,486,400 |

### Compact

#### R1

| Item | Before | After |
| --- | ---: | ---: |
| Store `size` B | 14,557,184 | 10,371,072 |
| `stored_bytes` | 8,079,865 | 8,079,865 |
| Branches | 21 | 6 |

`store compact` answer: `freed_bytes` 0, `dead_bytes` 146,872, `reusable_bytes` 0, `peak_temp_bytes` 0, `residue_bytes` 0, `zero_reasons` `[{'field': 'discarded_bytes', 'reason': 'none-path'}, {'field': 'freed_bytes', 'reason': 'none-path'}, {'field': 'reusable_bytes', 'reason': 'none-path'}, {'field': 'peak_temp_bytes', 'reason': 'none-path'}]`.

#### R2

| Item | Before | After |
| --- | ---: | ---: |
| Store `size` B | 16,486,400 | 10,022,912 |
| `stored_bytes` | 8,878,116 | 7,979,760 |
| Branches | 101 | 11 |

`store compact` answer: `freed_bytes` 2,318,336, `dead_bytes` 888,298, `reusable_bytes` 0, `peak_temp_bytes` 10,649,600, `residue_bytes` 0, `zero_reasons` `[{'field': 'reusable_bytes', 'reason': 'no-free-pages'}]`.

## Observations

- R1: `freed_bytes` = 0 B (`dead_bytes` = 146,872 B, `reusable_bytes` = 0 B); Store `size` 14.56 MB → 10.37 MB; `stored_bytes` 8.08 MB → 8.08 MB.
- R2: `freed_bytes` = 2,318,336 B (`dead_bytes` = 888,298 B, `reusable_bytes` = 0 B); Store `size` 16.49 MB → 10.02 MB; `stored_bytes` 8.88 MB → 7.98 MB.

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
