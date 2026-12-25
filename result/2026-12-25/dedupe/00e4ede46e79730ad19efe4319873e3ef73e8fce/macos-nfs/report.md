# dedupe — 2026-12-25

**3 of 3 rows ran; none failed; macOS native NFS (Apple M2, archived 14-PR legacy, layerfs-project#423).**

Nothing is timed. Bytes come from `store get --with stats` and `commit list --detail`; the Store's own `dedupe` field is not used.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-storage` / `dedupe`, spec [layerfs-project#221](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/221) |
| LayerFS | `00e4ede46e79730ad19efe4319873e3ef73e8fce`; CLI `a77ed428e7946fe7342bdb495c05e2b3f4334d9d6eadfc637f3f82f2b308d2b6`, daemon `63a010aee1c28f65828d32c916fe8c31da5aaa17d5bdec00d49b39158350d1de`; `release` build; archived 14-PR branch `jiangkoumo/layerfs:mac-nfs-wave1-legacy` ([layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423)) |
| Image | none (native `macos-host` host-process Sandbox; no container image) |
| Machine | native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Store | SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Host load | 1-minute load average 4.19 → 4.17 |
| Free disk | host 89.3 GB → 89.3 GB |
| Wall time | 11.8 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `3b067b9` (`mac/native-runner` native macOS harness); `python3 fs-storage/dedupe/src/run.py --env env-legacy.json` |

## Headline

| Case | Route | Commits | Raw MB | Stored MB | Raw ÷ stored | Dedup × | Compression × | Whole-file unique B |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M02 | workspace | 2 | 600.00 | 50.82 | 11.81× | 11.95× | 1.00× | 550,000,000 |
| M09-10p | init | 10 | 2955.74 | 97.82 | 30.21× | 10.81× | 3.16× | 2,952,369,140 |
| M09-1p | init | 1 | 295.57 | 101.60 | 2.91× | 1.08× | 3.16× | 295,236,914 |

- Raw = Σ Commit `size`. Stored = final Store `size` − empty-Store `size` (SQLite file + WAL).
- Dedup = Raw ÷ Σ `new_canonical_bytes`. Compression = Σ `new_canonical_bytes` ÷ Σ `new_stored_bytes`.
- Whole-file unique = what an overlayfs or Docker-layer copy-up would store.

### Per Commit

#### M02

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 50,000,000 | 50,171,626 | 50,147,643 | 793,501 | 103,356,960 |
| 2 | workspace | 550,000,000 | 58,278 | 3,753 | 3,753 | 51,090,640 |

#### M09-10p

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 295,574,081 | 273,380,436 | 86,384,356 | 3,292,621 | 101,869,464 |
| 2 | init | 295,574,081 | 129 | 178 | 143,360 | 96,927,744 |
| 3 | init | 295,574,081 | 129 | 178 | 151,552 | 99,295,720 |
| 4 | init | 295,574,081 | 129 | 178 | 147,456 | 97,234,944 |
| 5 | init | 295,574,081 | 129 | 178 | 143,360 | 93,749,248 |
| 6 | init | 295,574,081 | 129 | 178 | 151,552 | 104,834,528 |
| 7 | init | 295,574,081 | 129 | 178 | 143,360 | 97,677,312 |
| 8 | init | 295,574,081 | 129 | 178 | 147,456 | 94,187,520 |
| 9 | init | 295,574,081 | 129 | 178 | 143,360 | 105,301,616 |
| 10 | init | 295,574,081 | 129 | 178 | 147,456 | 98,099,200 |

#### M09-1p

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 295,574,081 | 273,380,436 | 86,384,355 | 3,292,621 | 101,869,464 |

## Observations

- M02 (50 MB tree + 10× `cp -r`): Raw 600.00 MB vs Stored 50.82 MB (11.81×); 2nd Commit new stored bytes = 3753 B.
- M09 (S1 `node_modules`): 10 projects in 1 Store = 97.82 MB (30.21× vs 2955.74 MB raw) against 10 separate Stores ≈ 1015.95 MB (1 project alone = 101.60 MB).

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
