# compression — 2026-12-02

**3 of 3 rows ran; none failed.**

Nothing is timed. Bytes come from `store get --with stats` and `commit list --detail`; the Store's own `dedupe` field is not used.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-storage` / `compression`, spec [layerfs-project#221](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/221) |
| LayerFS | `c85cef5569001736d6292411f3ecbcb5658c1e12`; CLI `62eac40ac565d84e474cf75abf7a3553feeaa634caae9a556f3783b654bcf256`; daemon `34e8369c2a7d6922dd2bdd76e55a633a2a1a54329f6563faab7098943e61f15a`; bundle `434511dc9bcdead28e96a379042e447c937ee24e36d09ae098894528f5117897`; `release` build |
| Image | `layerfs-bench:v2`, Id `sha256:aac5da5477513dc5fcb8ef45d2b364d8e694cc709c541732627f3d83986854e7`, recipe at `8087786`; `bin/fio` `5ce1f84164580e8e1a46cb04d2e0578191d882694a0338a46d06ead5ea36e205`; `bin/mdtest` `12373d6ef02e40d6400ccec9ee6b4014c20446aee483120359096dd3593178b5c`; `PACKAGES` 603 pkgs; `S1_BYTES` 501,697,419 B |
| Machine | built-in `docker` on `x86_64` WSL2, 24 CPUs / 19 GiB host (unthrottled; #218 reference is 8 CPUs / 8 GB) |
| Store | SQLite, `normal` profile, on this computer (file and init routes) or the `docker` machine (Workspace route), per the Route column |
| Host load | 1-minute load average 0.62 → 0.68 |
| Free disk | host 1010.5 GB → 1010.5 GB; Docker 941.1 GiB → 941.1 GiB |
| Runner | `shared/` at `cbce6dc`; `python3 fs-storage/compression/src/run.py --env /bench/campaign-2026-12-02/env.json` |

## Headline

| Case | Route | Commits | Raw MB | Stored MB | Raw ÷ stored | Dedup × | Compression × | Whole-file unique B |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M01 | file | 1 | 20.43 | 11.94 | 1.71× | 0.94× | 3.22× | 20,430,754 |
| M07 | file | 3 | 402.65 | 88.07 | 4.57× | 2.99× | 1.65× | 201,326,592 |
| M10 | file | 7 | 928.93 | 128.27 | 7.24× | 6.25× | 1.57× | 231,355,542 |

- Raw = Σ Commit `size`. Stored = final Store `size` − empty-Store `size` (SQLite file + WAL).
- Dedup = Raw ÷ Σ `new_canonical_bytes`. Compression = Σ `new_canonical_bytes` ÷ Σ `new_stored_bytes`.
- Whole-file unique = what an overlayfs or Docker-layer copy-up would store.

### Per Commit

#### M01

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | file | 20,430,754 | 21,631,143 | 6,709,516 | 69,051 | 12,210,176 |

#### M07

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | file | 67,108,864 | 67,323,110 | 67,302,847 | 121,262 | 138,552,272 |
| 2 | file | 134,217,728 | 39,372 | 765 | 689 | 72,335,360 |
| 3 | file | 201,326,592 | 67,322,367 | 14,315,260 | 120,805 | 88,346,648 |

#### M10

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | file | 33,554,432 | 810,419 | 213,077 | 3,498 | 678,008 |
| 2 | file | 67,108,864 | 7,265,972 | 1,715,109 | 26,804 | 2,659,728 |
| 3 | file | 100,663,296 | 9,439,762 | 1,886,212 | 30,053 | 8,323,072 |
| 4 | file | 134,217,728 | 33,664,077 | 4,389,265 | 62,193 | 14,509,304 |
| 5 | file | 164,233,216 | 30,111,542 | 18,855,106 | 54,424 | 28,569,600 |
| 6 | file | 197,801,110 | 33,675,796 | 33,664,235 | 61,012 | 97,668,080 |
| 7 | file | 231,355,542 | 33,662,926 | 33,652,018 | 61,304 | 128,541,656 |

## Observations

- M01 (10,000 tiny files): Raw 20.43 MB, Stored 11.94 MB (~1194 B/file net stored).
- M07 (64 MiB each): random new_stored=67.30 MB, zeros=0.00 MB, text=14.32 MB.
- M10 per-type compression ratios (canonical ÷ stored): click.py 3.80×, min.js 4.24×, json 5.00×, jsonl 7.67×, sqlite 1.60×, zip 1.00×, random 1.00×.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Run on local x86_64 WSL2; nothing timed; host `file` route (SQLite `normal` profile); Store `dedupe` field unused.
- M10 source code and JS/JSON inputs drawn from `layerfs-bench:v2` `/opt/layerfs-bench/data/{click,s1}`.

## Cleanup

COMPLETE
