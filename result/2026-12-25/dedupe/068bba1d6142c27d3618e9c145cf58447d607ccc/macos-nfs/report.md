# dedupe — 2026-12-25

**3 of 3 rows ran; none failed; macOS native NFS (Apple M2, upstream main, layerfs-project#423).**

Nothing is timed. Bytes come from `store get --with stats` and `commit list --detail`; the Store's own `dedupe` field is not used.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-storage` / `dedupe`, spec [layerfs-project#221](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/221) |
| LayerFS | `068bba1d6142c27d3618e9c145cf58447d607ccc`; CLI `7f967a00fd08b64c44160d1e19f1d7f8eddca29a1c1b82bf40865014f00860ab`, daemon `ec271a67e0cc2a4ae7625db8948241e4ba1d743b15dc4ed0b5a503fb6bafc63f`; `release` build; `Ephemeral-AI-Lab/layerfs` `main` ([layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423)) |
| Image | none (native `macos-host` host-process Sandbox; no container image) |
| Machine | native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Store | SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Host load | 1-minute load average 3.04 → 3.20 |
| Free disk | host 96.2 GB → 96.2 GB |
| Wall time | 13.0 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `3b067b9` (`mac/native-runner` native macOS harness); `python3 fs-storage/dedupe/src/run.py --env env-upstream.json` |

## Headline

| Case | Route | Commits | Raw MB | Stored MB | Raw ÷ stored | Dedup × | Compression × | Whole-file unique B |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M02 | workspace | 2 | 600.00 | 50.82 | 11.81× | 11.95× | 1.00× | 550,000,000 |
| M09-10p | init | 10 | 2955.74 | 97.85 | 30.21× | 10.81× | 3.16× | 2,952,369,140 |
| M09-1p | init | 1 | 295.57 | 102.12 | 2.89× | 1.08× | 3.16× | 295,236,914 |

- Raw = Σ Commit `size`. Stored = final Store `size` − empty-Store `size` (SQLite file + WAL).
- Dedup = Raw ÷ Σ `new_canonical_bytes`. Compression = Σ `new_canonical_bytes` ÷ Σ `new_stored_bytes`.
- Whole-file unique = what an overlayfs or Docker-layer copy-up would store.

### Per Commit

#### M02

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 50,000,000 | 50,171,626 | 50,147,641 | 793,501 | 103,369,320 |
| 2 | workspace | 550,000,000 | 58,278 | 3,750 | 3,750 | 51,090,640 |

#### M09-10p

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 295,574,081 | 273,380,436 | 86,384,331 | 3,300,813 | 102,396,896 |
| 2 | init | 295,574,081 | 129 | 178 | 143,360 | 96,952,320 |
| 3 | init | 295,574,081 | 129 | 178 | 151,552 | 104,379,656 |
| 4 | init | 295,574,081 | 129 | 178 | 143,360 | 97,247,232 |
| 5 | init | 295,574,081 | 129 | 178 | 143,360 | 99,747,048 |
| 6 | init | 295,574,081 | 129 | 178 | 151,552 | 97,533,952 |
| 7 | init | 295,574,081 | 129 | 178 | 143,360 | 100,050,200 |
| 8 | init | 295,574,081 | 129 | 178 | 147,456 | 97,828,864 |
| 9 | init | 295,574,081 | 129 | 178 | 143,360 | 100,336,896 |
| 10 | init | 295,574,081 | 129 | 178 | 147,456 | 98,119,680 |

#### M09-1p

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 295,574,081 | 273,380,436 | 86,384,331 | 3,300,813 | 102,396,896 |

## Observations

- M02 (50 MB tree + 10× `cp -r`): Raw 600.00 MB vs Stored 50.82 MB (11.81×); 2nd Commit new stored bytes = 3750 B.
- M09 (S1 `node_modules`): 10 projects in 1 Store = 97.85 MB (30.21× vs 2955.74 MB raw) against 10 separate Stores ≈ 1021.22 MB (1 project alone = 102.12 MB).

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
