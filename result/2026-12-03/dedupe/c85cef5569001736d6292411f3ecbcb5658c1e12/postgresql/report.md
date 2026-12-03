# dedupe — 2026-12-03

**3 of 3 rows ran; none failed.**

Nothing is timed. Bytes come from `pg_database_size` (Store `size`), `store get --with stats`, and `commit list --detail`; the Store's own `dedupe` field is not used.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-storage` / `dedupe`, spec [layerfs-project#221](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/221) |
| LayerFS | `c85cef5569001736d6292411f3ecbcb5658c1e12`; CLI `62eac40ac565d84e474cf75abf7a3553feeaa634caae9a556f3783b654bcf256`; daemon `34e8369c2a7d6922dd2bdd76e55a633a2a1a54329f6563faab7098943e61f15a`; bundle `434511dc9bcdead28e96a379042e447c937ee24e36d09ae098894528f5117897`; `release` build |
| Image | `layerfs-bench:v2`, Id `sha256:aac5da5477513dc5fcb8ef45d2b364d8e694cc709c541732627f3d83986854e7`, recipe at `8087786`; `bin/fio` `5ce1f84164580e8e1a46cb04d2e0578191d882694a0338a46d06ead5ea36e205`; `bin/mdtest` `12373d6ef02e40d6400ccec9ee6b4014c20446aee483120359096dd3593178b5c`; `PACKAGES` 603 pkgs; `S1_BYTES` 501,697,419 B |
| Machine | built-in `docker` on `x86_64` WSL2, 24 CPUs / 19 GiB host (unthrottled; #218 reference is 8 CPUs / 8 GB) |
| Store | PostgreSQL 17.12 (`postgres:17.12`, `sha256:97fb53376be3e4fb1a8a61421daa69dcc3bf2fa39bda3259f5245f9a455af1a9`), `synchronous_commit=local`, server in Docker on `127.0.0.1:54329` (`--cpus 4`, `--memory 4g`) |
| Host load | 1-minute load average 0.56 → 0.96 |
| Free disk | host 1009.4 GB → 1009.3 GB; Docker 940.1 GiB → 940.0 GiB |
| Wall time | 134.0 s for the whole suite: every row's preparation, timed calls and cleanup (batch timer) |
| Runner | `shared/` at `b92beeb`; `python3 fs-storage/dedupe/src/run.py --env /bench/campaign-2026-12-02/env.json --store postgresql` |

## Headline

| Case | Route | Commits | Raw MB | Stored MB | Raw ÷ stored | Dedup × | Compression × | Whole-file unique B |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M02 | workspace | 2 | 600.00 | 52.93 | 11.34× | 11.95× | 1.00× | 550,000,000 |
| M09-10p | init | 10 | 4984.56 | 174.00 | 28.65× | 10.59× | 2.93× | 4,981,022,020 |
| M09-1p | init | 1 | 498.46 | 172.41 | 2.89× | 1.06× | 2.93× | 498,102,202 |

- Raw = Σ Commit `size`. Stored = final Store `size` − empty-Store `size` (PostgreSQL `pg_database_size`).
- Dedup = Raw ÷ Σ `new_canonical_bytes`. Compression = Σ `new_canonical_bytes` ÷ Σ `new_stored_bytes`.
- Whole-file unique = what an overlayfs or Docker-layer copy-up would store.

### Per Commit

#### M02

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 50,000,000 | 50,171,626 | 50,147,600 | 3,357,721 | 61,920,947 |
| 2 | workspace | 550,000,000 | 58,278 | 3,753 | 3,753 | 62,043,827 |

#### M09-10p

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 498,456,246 | 470,627,410 | 160,666,940 | 13,373,599 | 181,663,411 |
| 2 | init | 498,456,246 | 129 | 178 | 155,648 | 181,819,059 |
| 3 | init | 498,456,246 | 129 | 178 | 155,648 | 181,974,707 |
| 4 | init | 498,456,246 | 129 | 178 | 147,456 | 182,138,547 |
| 5 | init | 498,456,246 | 129 | 178 | 147,456 | 182,286,003 |
| 6 | init | 498,456,246 | 129 | 178 | 155,648 | 182,539,955 |
| 7 | init | 498,456,246 | 129 | 178 | 139,264 | 182,679,219 |
| 8 | init | 498,456,246 | 129 | 178 | 139,264 | 182,818,483 |
| 9 | init | 498,456,246 | 129 | 178 | 155,648 | 182,974,131 |
| 10 | init | 498,456,246 | 129 | 178 | 139,264 | 183,113,395 |

#### M09-1p

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 498,456,246 | 470,627,410 | 160,691,081 | 13,218,567 | 181,524,147 |

## Observations

- M02 (50 MB tree + 10× `cp -r`): Raw 600.00 MB vs Stored 52.93 MB (11.34×); 2nd Commit new stored bytes = 3753 B.
- M09 (S1 `node_modules`): 10 projects in 1 Store = 174.00 MB (28.65× vs 4984.56 MB raw) against 10 separate Stores ≈ 1724.09 MB (1 project alone = 172.41 MB).

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Machine: built-in `docker` on `x86_64` WSL2, 24 CPUs / 19 GiB host (unthrottled; #218 reference is 8 CPUs / 8 GB); nothing timed; bytes read from `store get --with stats` and `commit list --detail` (Store `dedupe` field unused).
- S1 `node_modules` exported once from `layerfs-bench:v2` `/opt/layerfs-bench/data/s1`.
- PostgreSQL Store uses `synchronous_commit=local`: each Commit waits for the server's disk sync, whereas a SQLite `normal` Commit does not.
- Store bytes are PostgreSQL database pages (`pg_database_size`) against a SQLite file: compare them as a direction only.

## Cleanup

COMPLETE
