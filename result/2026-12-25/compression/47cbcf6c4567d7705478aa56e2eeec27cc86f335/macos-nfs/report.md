# compression — 2026-12-25

**3 of 3 rows ran; none failed; macOS native NFS (Apple M2, 4-PR NFS #1483+#1448+#1467+#1466, layerfs-project#423).**

Nothing is timed. Bytes come from `store get --with stats` and `commit list --detail`; the Store's own `dedupe` field is not used.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-storage` / `compression`, spec [layerfs-project#221](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/221) |
| LayerFS | `47cbcf6c4567d7705478aa56e2eeec27cc86f335`; CLI `229729bb007af4109bf3412d1f1f9dc6d0f1271e28e11ac050878aa07815e751`, daemon `158edbbabbbecb440bfd207325751a246645135c364e4e64416a421a7b09eed9`; `release` build; 4-PR NFS evaluation merge of `068bba1d61` + `#1483` (`845fac55f4`) + `#1448` (`4f6902f289`) + `#1467` (`83249e7d71`) + `#1466` (`2198ec9d8b`) ([layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423)) |
| Image | none (native `macos-host` host-process Sandbox; no container image) |
| Machine | native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Store | SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Host load | 1-minute load average 1.94 → 2.41 |
| Free disk | host 92.9 GB → 92.8 GB |
| Wall time | 9.2 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `3b067b9` (`mac/native-runner` native macOS harness); `python3 fs-storage/compression/src/run.py --env env-nfs4.json` |

## Headline

| Case | Route | Commits | Raw MB | Stored MB | Raw ÷ stored | Dedup × | Compression × | Whole-file unique B |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M01 | file | 1 | 20.43 | 10.12 | 2.02× | 0.94× | 3.22× | 20,430,754 |
| M07 | file | 3 | 402.65 | 92.95 | 4.33× | 2.99× | 1.65× | 201,326,592 |
| M10 | file | 7 | 928.93 | 119.52 | 7.77× | 6.18× | 1.58× | 231,355,542 |

- Raw = Σ Commit `size`. Stored = final Store `size` − empty-Store `size` (SQLite file + WAL).
- Dedup = Raw ÷ Σ `new_canonical_bytes`. Compression = Σ `new_canonical_bytes` ÷ Σ `new_stored_bytes`.
- Whole-file unique = what an overlayfs or Docker-layer copy-up would store.

### Per Commit

#### M01

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | file | 20,430,754 | 21,631,143 | 6,709,488 | 69,023 | 10,398,136 |

#### M07

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | file | 67,108,864 | 67,323,110 | 67,302,847 | 121,262 | 138,827,928 |
| 2 | file | 134,217,728 | 39,372 | 765 | 689 | 72,335,360 |
| 3 | file | 201,326,592 | 67,322,367 | 14,315,262 | 120,807 | 93,224,704 |

#### M10

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | file | 33,554,432 | 667,528 | 173,909 | 3,507 | 785,344 |
| 2 | file | 67,108,864 | 9,735,253 | 2,534,993 | 34,203 | 4,072,024 |
| 3 | file | 100,663,296 | 8,713,450 | 1,669,030 | 27,793 | 6,722,456 |
| 4 | file | 134,217,728 | 33,664,077 | 4,389,265 | 62,193 | 12,859,888 |
| 5 | file | 164,233,216 | 30,111,542 | 18,864,713 | 54,428 | 49,837,664 |
| 6 | file | 197,801,110 | 33,675,735 | 33,664,182 | 60,972 | 123,890,408 |
| 7 | file | 231,355,542 | 33,662,926 | 33,652,020 | 61,306 | 119,798,168 |

## Observations

- M01 (10,000 tiny files): Raw 20.43 MB, Stored 10.12 MB (~1012 B/file net stored).
- M07 (64 MiB each): random new_stored=67.30 MB, zeros=0.00 MB, text=14.32 MB.
- M10 per-type compression ratios (canonical ÷ stored): click.py 3.84×, min.js 3.84×, json 5.22×, jsonl 7.67×, sqlite 1.60×, zip 1.00×, random 1.00×.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Machine: native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)); nothing timed; `file` route (SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`))); Store `dedupe` field unused.
- M10 source code and JS/JSON inputs drawn from `layerfs-bench:v2` `/opt/layerfs-bench/data/{click,s1}`.
- Persistence & comparison context: SQLite `normal` profile (`WAL`, `synchronous=NORMAL`), `Durable: NOT_RUN` (disabled by owner until explicit reauthorization), `n=1` per row; part of the 3-arm macOS native NFS comparison (`upstream` `068bba1d61` vs 4-PR `47cbcf6c45` vs archived 14-PR `00e4ede46e`) summarized in [layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423).

## Cleanup

COMPLETE
