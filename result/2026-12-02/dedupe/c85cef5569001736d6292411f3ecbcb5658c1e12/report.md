# dedupe — 2026-12-02

**3 of 3 rows ran; none failed.**

Nothing is timed. Bytes come from `store get --with stats` and `commit list --detail`; the Store's own `dedupe` field is not used.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-storage` / `dedupe`, spec [layerfs-project#221](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/221) |
| LayerFS | `c85cef5569001736d6292411f3ecbcb5658c1e12`; CLI `62eac40ac565d84e`; daemon `34e8369c2a7d6922`; bundle `434511dc9bcdead2`; `release` build |
| Image | `layerfs-bench:v2`, Id `sha256:aac5da5477513dc5fcb8ef45d2b364d8e694cc709c541732627f3d83986854e7`, recipe at `8087786` |
| Machine | built-in `docker`, 8 CPUs / 8 GB (x86_64 WSL2) |
| Store | SQLite, `normal` profile, on this computer (file and init routes) or the `docker` machine (Workspace route), per the Route column |
| Host load | 1-minute load average 0.40 → 0.92 |
| Free disk | host 1012.1 GB → 1012.1 GB; Docker 942.6 GiB → 942.6 GiB |
| Runner | `shared/` at `8087786`; `python3 fs-storage/dedupe/src/run.py --env /bench/campaign-2026-12-02/env.json` |

## Headline

| Case | Route | Commits | Raw MB | Stored MB | Raw ÷ stored | Dedup × | Compression × | Whole-file unique B |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M02 | workspace | 1 | 550.00 | 50.83 | 10.82× | 9437.52× | 15.50× | 550,000,000 |
| M09-10p | init | 10 | 4984.56 | 165.52 | 30.11× | 10.59× | 2.93× | 4,981,022,020 |
| M09-1p | init | 1 | 498.46 | 164.34 | 3.03× | 1.06× | 2.93× | 498,102,202 |

- Raw = Σ Commit `size`. Stored = final Store `size` − empty-Store `size` (SQLite file + WAL).
- Dedup = Raw ÷ Σ `new_canonical_bytes`. Compression = Σ `new_canonical_bytes` ÷ Σ `new_stored_bytes`.
- Whole-file unique = what an overlayfs or Docker-layer copy-up would store.

### Per Commit

#### M02

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | workspace | 550,000,000 | 58,278 | 3,759 | 3,759 | 50,860,032 |

#### M09-10p

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 498,456,246 | 470,627,410 | 160,704,571 | 4,655,038 | 164,470,784 |
| 2 | init | 498,456,246 | 129 | 178 | 147,456 | 164,581,376 |
| 3 | init | 498,456,246 | 129 | 178 | 159,744 | 164,741,120 |
| 4 | init | 498,456,246 | 129 | 178 | 151,552 | 164,892,672 |
| 5 | init | 498,456,246 | 129 | 178 | 147,456 | 165,040,128 |
| 6 | init | 498,456,246 | 129 | 178 | 155,648 | 165,195,776 |
| 7 | init | 498,456,246 | 129 | 178 | 147,456 | 165,343,232 |
| 8 | init | 498,456,246 | 129 | 178 | 151,552 | 165,494,784 |
| 9 | init | 498,456,246 | 129 | 178 | 147,456 | 165,642,240 |
| 10 | init | 498,456,246 | 129 | 178 | 151,552 | 165,793,792 |

#### M09-1p

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 498,456,246 | 470,627,410 | 160,724,913 | 4,786,830 | 164,614,144 |

## Observations

- M02 (50 MB tree + 10× `cp -r`): Raw 550.00 MB vs Stored 50.83 MB (10.82×); 2nd Commit new stored bytes = n/a B.
- M09 (S1 `node_modules`): 10 projects in 1 Store = 165.52 MB (30.11× vs 4984.56 MB raw) against 10 separate Stores ≈ 1643.40 MB (1 project alone = 164.34 MB).

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Run on local x86_64 WSL2; nothing timed; bytes read from `store get --with stats` and `commit list --detail` (Store `dedupe` field unused).
- S1 `node_modules` exported once from `layerfs-bench:v2` `/opt/layerfs-bench/data/s1`.

## Cleanup

COMPLETE
