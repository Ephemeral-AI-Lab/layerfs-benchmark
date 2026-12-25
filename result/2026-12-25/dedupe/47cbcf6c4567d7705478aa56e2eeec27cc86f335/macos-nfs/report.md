# dedupe — 2026-12-25

**3 of 3 rows ran; none failed; macOS native NFS (Apple M2, 4-PR NFS #1483+#1448+#1467+#1466, layerfs-project#423).**

Nothing is timed. Bytes come from `store get --with stats` and `commit list --detail`; the Store's own `dedupe` field is not used.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-storage` / `dedupe`, spec [layerfs-project#221](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/221) |
| LayerFS | `47cbcf6c4567d7705478aa56e2eeec27cc86f335`; CLI `229729bb007af4109bf3412d1f1f9dc6d0f1271e28e11ac050878aa07815e751`, daemon `158edbbabbbecb440bfd207325751a246645135c364e4e64416a421a7b09eed9`; `release` build; 4-PR NFS evaluation merge of `068bba1d61` + `#1483` (`845fac55f4`) + `#1448` (`4f6902f289`) + `#1467` (`83249e7d71`) + `#1466` (`2198ec9d8b`) ([layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423)) |
| Image | none (native `macos-host` host-process Sandbox; no container image) |
| Machine | native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Store | SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Host load | 1-minute load average 2.02 → 2.02 |
| Free disk | host 92.8 GB → 92.7 GB |
| Wall time | 12.9 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `3b067b9` (`mac/native-runner` native macOS harness); `python3 fs-storage/dedupe/src/run.py --env env-nfs4.json` |

## Headline

| Case | Route | Commits | Raw MB | Stored MB | Raw ÷ stored | Dedup × | Compression × | Whole-file unique B |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M02 | workspace | 2 | 600.00 | 50.82 | 11.81× | 11.95× | 1.00× | 550,000,000 |
| M09-10p | init | 10 | 2955.74 | 97.81 | 30.22× | 10.81× | 3.16× | 2,952,369,140 |
| M09-1p | init | 1 | 295.57 | 102.02 | 2.90× | 1.08× | 3.16× | 295,236,914 |

- Raw = Σ Commit `size`. Stored = final Store `size` − empty-Store `size` (SQLite file + WAL).
- Dedup = Raw ÷ Σ `new_canonical_bytes`. Compression = Σ `new_canonical_bytes` ÷ Σ `new_stored_bytes`.
- Whole-file unique = what an overlayfs or Docker-layer copy-up would store.

### Per Commit

#### M02

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 50,000,000 | 50,171,626 | 50,147,645 | 793,501 | 103,356,960 |
| 2 | workspace | 550,000,000 | 58,278 | 3,751 | 3,751 | 51,098,880 |

#### M09-10p

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 295,574,081 | 273,380,436 | 86,384,358 | 3,296,717 | 102,293,800 |
| 2 | init | 295,574,081 | 129 | 178 | 143,360 | 96,907,264 |
| 3 | init | 295,574,081 | 129 | 178 | 151,552 | 99,229,920 |
| 4 | init | 295,574,081 | 129 | 178 | 143,360 | 97,214,464 |
| 5 | init | 295,574,081 | 129 | 178 | 143,360 | 93,749,248 |
| 6 | init | 295,574,081 | 129 | 178 | 151,552 | 104,752,272 |
| 7 | init | 295,574,081 | 129 | 178 | 143,360 | 97,652,736 |
| 8 | init | 295,574,081 | 129 | 178 | 147,456 | 94,187,520 |
| 9 | init | 295,574,081 | 129 | 178 | 143,360 | 105,207,000 |
| 10 | init | 295,574,081 | 129 | 178 | 147,456 | 98,086,912 |

#### M09-1p

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 295,574,081 | 273,380,436 | 86,384,358 | 3,296,717 | 102,293,800 |

## Observations

- M02 (50 MB tree + 10× `cp -r`): Raw 600.00 MB vs Stored 50.82 MB (11.81×); 2nd Commit new stored bytes = 3751 B.
- M09 (S1 `node_modules`): 10 projects in 1 Store = 97.81 MB (30.22× vs 2955.74 MB raw) against 10 separate Stores ≈ 1020.19 MB (1 project alone = 102.02 MB).

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Machine: native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)); nothing timed; bytes read from `store get --with stats` and `commit list --detail` (Store `dedupe` field unused).
- S1 `node_modules` exported once from `layerfs-bench:v2` `/opt/layerfs-bench/data/s1`.
- Persistence & comparison context: SQLite `normal` profile (`WAL`, `synchronous=NORMAL`), `Durable: NOT_RUN` (disabled by owner until explicit reauthorization), `n=1` per row; part of the 3-arm macOS native NFS comparison (`upstream` `068bba1d61` vs 4-PR `47cbcf6c45` vs archived 14-PR `00e4ede46e`) summarized in [layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423).

## Cleanup

COMPLETE
