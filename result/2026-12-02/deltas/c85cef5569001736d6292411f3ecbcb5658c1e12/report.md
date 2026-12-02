# deltas — 2026-12-02

**5 of 5 rows ran; none failed.**

Nothing is timed. Bytes come from `store get --with stats` and `commit list --detail`; the Store's own `dedupe` field is not used.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-storage` / `deltas`, spec [layerfs-project#221](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/221) |
| LayerFS | `c85cef5569001736d6292411f3ecbcb5658c1e12`; CLI `62eac40ac565d84e`; daemon `34e8369c2a7d6922`; bundle `434511dc9bcdead2`; `release` build |
| Image | `layerfs-bench:v2`, Id `sha256:aac5da5477513dc5fcb8ef45d2b364d8e694cc709c541732627f3d83986854e7`, recipe at `8087786` |
| Machine | built-in `docker`, 8 CPUs / 8 GB (x86_64 WSL2) |
| Store | SQLite, `normal` profile, on this computer (file and init routes) or the `docker` machine (Workspace route), per the Route column |
| Host load | 1-minute load average 0.24 → 0.62 |
| Free disk | host 1010.5 GB → 1010.5 GB; Docker 941.1 GiB → 941.1 GiB |
| Runner | `shared/` at `8087786`; `python3 fs-storage/deltas/src/run.py --env /bench/campaign-2026-12-02/env.json` |

## Headline

| Case | Route | Commits | Raw MB | Stored MB | Raw ÷ stored | Dedup × | Compression × | Whole-file unique B |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M03 | file | 20 | 85.27 | 4.18 | 20.38× | 1.00× | 157.70× | 89,503,278 |
| M04 | workspace | 20 | 85.27 | 4.02 | 21.19× | 1.00× | 155.71× | 89,503,278 |
| M05 | file | 20 | 85.27 | 5.49 | 15.54× | 1.00× | 109.22× | 89,503,278 |
| M06 | workspace | 5 | 342.90 | 69.44 | 4.94× | 4400.16× | 5.58× | 405,803,008 |
| M08 | workspace | 11 | 330.17 | 27.52 | 12.00× | 4.97× | 25.87× | 330,170,368 |

- Raw = Σ Commit `size`. Stored = final Store `size` − empty-Store `size` (SQLite file + WAL).
- Dedup = Raw ÷ Σ `new_canonical_bytes`. Compression = Σ `new_canonical_bytes` ÷ Σ `new_stored_bytes`.
- Whole-file unique = what an overlayfs or Docker-layer copy-up would store.

### Per Commit

#### M03

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | file | 4,238,852 | 4,249,674 | 18,282 | 756 | 512,000 |
| 2 | file | 4,241,340 | 4,252,162 | 17,904 | 782 | 652,112 |
| 3 | file | 4,243,836 | 4,254,658 | 17,989 | 747 | 783,952 |
| 4 | file | 4,246,292 | 4,257,114 | 17,735 | 818 | 932,272 |
| 5 | file | 4,248,720 | 4,259,542 | 17,809 | 752 | 1,072,352 |
| 6 | file | 4,251,116 | 4,261,938 | 17,633 | 815 | 1,237,152 |
| 7 | file | 4,253,476 | 4,264,298 | 41,036 | 780 | 1,393,712 |
| 8 | file | 4,255,836 | 4,266,658 | 34,510 | 825 | 1,595,592 |
| 9 | file | 4,258,208 | 4,269,030 | 40,642 | 756 | 1,801,592 |
| 10 | file | 4,261,157 | 4,271,979 | 33,400 | 804 | 2,007,592 |
| 11 | file | 4,264,059 | 4,274,881 | 34,810 | 773 | 2,221,832 |
| 12 | file | 4,266,982 | 4,277,804 | 27,284 | 801 | 2,431,952 |
| 13 | file | 4,269,889 | 4,280,711 | 18,454 | 817 | 2,633,832 |
| 14 | file | 4,272,716 | 4,283,538 | 28,552 | 789 | 2,835,712 |
| 15 | file | 4,275,559 | 4,286,381 | 43,608 | 819 | 3,054,072 |
| 16 | file | 4,278,325 | 4,289,147 | 28,811 | 774 | 3,293,032 |
| 17 | file | 4,281,105 | 4,291,927 | 34,299 | 822 | 3,523,752 |
| 18 | file | 4,283,818 | 4,294,640 | 18,297 | 760 | 3,775,072 |
| 19 | file | 4,286,496 | 4,297,318 | 30,848 | 798 | 3,985,192 |
| 20 | file | 4,289,160 | 4,299,982 | 20,147 | 827 | 4,228,272 |

#### M04

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | workspace | 4,238,852 | 4,251,518 | 18,547 | 1,021 | 507,904 |
| 2 | workspace | 4,241,340 | 4,254,006 | 18,197 | 1,075 | 648,016 |
| 3 | workspace | 4,243,836 | 4,256,502 | 18,359 | 1,117 | 775,736 |
| 4 | workspace | 4,246,292 | 4,258,958 | 18,066 | 1,149 | 903,456 |
| 5 | workspace | 4,248,720 | 4,261,386 | 18,190 | 1,133 | 1,047,656 |
| 6 | workspace | 4,251,116 | 4,263,782 | 17,965 | 1,147 | 1,200,096 |
| 7 | workspace | 4,253,476 | 4,266,142 | 44,493 | 1,169 | 1,344,296 |
| 8 | workspace | 4,255,836 | 4,268,502 | 31,761 | 1,179 | 1,525,576 |
| 9 | workspace | 4,258,208 | 4,270,874 | 38,454 | 1,207 | 1,719,216 |
| 10 | workspace | 4,261,157 | 4,273,823 | 39,201 | 1,161 | 1,916,976 |
| 11 | workspace | 4,264,059 | 4,276,725 | 34,234 | 1,188 | 2,102,376 |
| 12 | workspace | 4,266,982 | 4,279,648 | 29,255 | 1,163 | 2,308,376 |
| 13 | workspace | 4,269,889 | 4,282,555 | 18,120 | 1,187 | 2,514,376 |
| 14 | workspace | 4,272,716 | 4,285,382 | 25,044 | 1,154 | 2,699,776 |
| 15 | workspace | 4,275,559 | 4,288,225 | 46,019 | 1,188 | 2,893,416 |
| 16 | workspace | 4,278,325 | 4,290,991 | 28,512 | 1,144 | 3,132,376 |
| 17 | workspace | 4,281,105 | 4,293,771 | 34,708 | 1,195 | 3,354,856 |
| 18 | workspace | 4,283,818 | 4,296,484 | 18,707 | 1,170 | 3,593,816 |
| 19 | workspace | 4,286,496 | 4,299,162 | 31,566 | 1,144 | 3,824,536 |
| 20 | workspace | 4,289,160 | 4,301,826 | 19,819 | 1,177 | 4,063,496 |

#### M05

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | file | 4,238,852 | 4,251,818 | 90,046 | 1,033 | 507,904 |
| 2 | file | 4,241,340 | 4,254,306 | 25,158 | 1,142 | 771,616 |
| 3 | file | 4,243,836 | 4,256,802 | 25,637 | 1,142 | 957,016 |
| 4 | file | 4,246,292 | 4,259,258 | 25,746 | 1,210 | 1,167,136 |
| 5 | file | 4,248,720 | 4,261,686 | 26,188 | 1,138 | 1,369,016 |
| 6 | file | 4,251,116 | 4,264,082 | 26,261 | 1,203 | 1,583,256 |
| 7 | file | 4,253,476 | 4,266,442 | 26,405 | 1,148 | 1,797,496 |
| 8 | file | 4,255,836 | 4,268,802 | 56,591 | 1,196 | 2,011,736 |
| 9 | file | 4,258,208 | 4,271,174 | 34,435 | 1,185 | 2,254,816 |
| 10 | file | 4,261,157 | 4,274,223 | 53,146 | 1,170 | 2,506,136 |
| 11 | file | 4,264,059 | 4,277,125 | 43,347 | 1,187 | 2,765,696 |
| 12 | file | 4,266,982 | 4,280,048 | 39,553 | 1,173 | 3,062,336 |
| 13 | file | 4,269,889 | 4,282,955 | 35,495 | 1,201 | 3,338,376 |
| 14 | file | 4,272,716 | 4,285,782 | 31,109 | 1,167 | 3,610,296 |
| 15 | file | 4,275,559 | 4,288,625 | 48,337 | 1,205 | 3,873,976 |
| 16 | file | 4,278,325 | 4,291,391 | 40,039 | 1,165 | 4,178,856 |
| 17 | file | 4,281,105 | 4,294,171 | 50,510 | 1,215 | 4,442,536 |
| 18 | file | 4,283,818 | 4,296,884 | 30,962 | 1,191 | 4,788,616 |
| 19 | file | 4,286,496 | 4,299,562 | 36,658 | 1,163 | 5,763,072 |
| 20 | file | 4,289,160 | 4,302,226 | 37,467 | 1,200 | 5,763,072 |

#### M06

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | workspace | 68,161,537 | 7,309 | 1,022 | 968 | 69,238,784 |
| 2 | workspace | 68,161,538 | 44,947 | 4,702 | 4,519 | 69,358,296 |
| 3 | workspace | 68,161,538 | 14,012 | 4,874 | 725 | 69,477,776 |
| 4 | workspace | 69,210,114 | 6,971 | 2,492 | 2,492 | 69,564,296 |
| 5 | workspace | 69,210,113 | 4,691 | 886 | 886 | 69,642,576 |

#### M08

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | workspace | 30,015,488 | 4,048,996 | 285,309 | 64,249 | 20,414,464 |
| 2 | workspace | 30,015,488 | 4,051,460 | 152,980 | 75,636 | 20,933,616 |
| 3 | workspace | 30,015,488 | 4,053,992 | 158,484 | 78,010 | 21,329,136 |
| 4 | workspace | 30,015,488 | 4,056,564 | 153,526 | 75,565 | 21,786,456 |
| 5 | workspace | 30,015,488 | 4,059,136 | 156,589 | 79,228 | 22,293,216 |
| 6 | workspace | 30,015,488 | 4,061,668 | 158,844 | 76,122 | 22,894,736 |
| 7 | workspace | 30,015,488 | 4,063,840 | 168,445 | 85,405 | 23,525,096 |
| 8 | workspace | 30,015,488 | 4,065,960 | 167,718 | 82,432 | 24,217,256 |
| 9 | workspace | 30,015,488 | 4,068,052 | 295,416 | 115,935 | 24,971,216 |
| 10 | workspace | 30,015,488 | 4,070,544 | 181,616 | 88,381 | 26,435,584 |
| 11 | workspace | 30,015,488 | 25,803,474 | 688,206 | 53,696 | 26,435,584 |

## Observations

- M03 route pre-check: file Σ new_stored_bytes = 547,747 B vs workspace = 542,627 B (diff 0.94%); selected `file` route for M03, M04, M05.
- M04 ran on `workspace` route (POSIX write temp + `os.replace`) because 2.0 `file.apply` `mv` refuses `Exists` on an existing destination.
- M03 (file): Raw 85.27 MB → Stored 4.18 MB (20.38×).
- M04 (workspace): Raw 85.27 MB → Stored 4.02 MB (21.19×).
- M05 (file): Raw 85.27 MB → Stored 5.49 MB (15.54×).
- M06 (64 MiB random, 5 edits): per-edit `new_stored_bytes` = [4702, 4874, 2492, 886] B; total Stored 69.44 MB (4.94×).
- M08 (SQLite DB): avg 1%-update Commit `new_stored_bytes` = 228,182 B; `VACUUM` Commit = 0 B.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Run on local x86_64 WSL2; nothing timed; Store `dedupe` field unused.
- M03 route pre-check: file Σ new_stored_bytes = 547,747 B vs workspace = 542,627 B (diff 0.94%); selected `file` route for M03, M04, M05.
- M04 ran on `workspace` route (POSIX write temp + `os.replace`) because 2.0 `file.apply` `mv` refuses `Exists` on an existing destination.

## Cleanup

COMPLETE
