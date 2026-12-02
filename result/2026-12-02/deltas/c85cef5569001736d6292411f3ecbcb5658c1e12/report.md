# deltas — 2026-12-02

**5 of 5 rows ran; none failed.**

Nothing is timed. Bytes come from `store get --with stats` and `commit list --detail`; the Store's own `dedupe` field is not used.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-storage` / `deltas`, spec [layerfs-project#221](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/221) |
| LayerFS | `c85cef5569001736d6292411f3ecbcb5658c1e12`; CLI `62eac40ac565d84e474cf75abf7a3553feeaa634caae9a556f3783b654bcf256`; daemon `34e8369c2a7d6922dd2bdd76e55a633a2a1a54329f6563faab7098943e61f15a`; bundle `434511dc9bcdead28e96a379042e447c937ee24e36d09ae098894528f5117897`; `release` build |
| Image | `layerfs-bench:v2`, Id `sha256:aac5da5477513dc5fcb8ef45d2b364d8e694cc709c541732627f3d83986854e7`, recipe at `8087786`; `bin/fio` `5ce1f84164580e8e1a46cb04d2e0578191d882694a0338a46d06ead5ea36e205`; `bin/mdtest` `12373d6ef02e40d6400ccec9ee6b4014c20446aee483120359096dd3593178b5c`; `PACKAGES` 603 pkgs; `S1_BYTES` 501,697,419 B |
| Machine | built-in `docker` on `x86_64` WSL2, 24 CPUs / 19 GiB host (unthrottled; #218 reference is 8 CPUs / 8 GB) |
| Store | SQLite, `normal` profile, on this computer (file and init routes) or the `docker` machine (Workspace route), per the Route column |
| Host load | 1-minute load average 0.89 → 0.84 |
| Free disk | host 1010.8 GB → 1010.8 GB; Docker 941.4 GiB → 941.3 GiB |
| Runner | `shared/` at `cbce6dc`; `python3 fs-storage/deltas/src/run.py --env /bench/campaign-2026-12-02/env.json` |

## Headline

| Case | Route | Commits | Raw MB | Stored MB | Raw ÷ stored | Dedup × | Compression × | Whole-file unique B |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M03 | file | 21 | 89.50 | 4.21 | 21.24× | 1.00× | 126.11× | 89,503,278 |
| M04 | workspace | 21 | 89.50 | 3.99 | 22.43× | 1.00× | 125.50× | 89,503,278 |
| M05 | file | 21 | 89.50 | 5.49 | 16.31× | 1.00× | 94.74× | 89,503,278 |
| M06 | workspace | 6 | 411.07 | 69.48 | 5.92× | 6.00× | 1.00× | 405,803,008 |
| M08 | workspace | 12 | 402.51 | 30.24 | 13.31× | 3.73× | 4.30× | 402,505,728 |

- Raw = Σ Commit `size`. Stored = final Store `size` − empty-Store `size` (SQLite file + WAL).
- Dedup = Raw ÷ Σ `new_canonical_bytes`. Compression = Σ `new_canonical_bytes` ÷ Σ `new_stored_bytes`.
- Whole-file unique = what an overlayfs or Docker-layer copy-up would store.

### Per Commit

#### M03

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 4,236,336 | 4,249,002 | 165,548 | 298,314 | 499,712 |
| 2 | file | 4,238,852 | 4,249,674 | 18,283 | 757 | 635,704 |
| 3 | file | 4,241,340 | 4,252,162 | 17,907 | 785 | 767,544 |
| 4 | file | 4,243,836 | 4,254,658 | 18,003 | 761 | 932,344 |
| 5 | file | 4,246,292 | 4,257,114 | 17,734 | 817 | 1,088,904 |
| 6 | file | 4,248,720 | 4,259,542 | 17,809 | 752 | 1,241,344 |
| 7 | file | 4,251,116 | 4,261,938 | 17,644 | 826 | 1,393,784 |
| 8 | file | 4,253,476 | 4,264,298 | 47,224 | 787 | 1,608,024 |
| 9 | file | 4,255,836 | 4,266,658 | 33,705 | 825 | 1,801,664 |
| 10 | file | 4,258,208 | 4,269,030 | 37,106 | 755 | 2,003,544 |
| 11 | file | 4,261,157 | 4,271,979 | 41,015 | 803 | 2,221,904 |
| 12 | file | 4,264,059 | 4,274,881 | 33,130 | 774 | 2,440,264 |
| 13 | file | 4,266,982 | 4,277,804 | 25,779 | 800 | 2,638,024 |
| 14 | file | 4,269,889 | 4,280,711 | 22,028 | 819 | 2,864,624 |
| 15 | file | 4,272,716 | 4,283,538 | 24,176 | 779 | 3,074,744 |
| 16 | file | 4,275,559 | 4,286,381 | 45,027 | 824 | 3,321,944 |
| 17 | file | 4,278,325 | 4,289,147 | 26,440 | 778 | 3,544,424 |
| 18 | file | 4,281,105 | 4,291,927 | 34,228 | 823 | 3,791,624 |
| 19 | file | 4,283,818 | 4,294,640 | 18,302 | 765 | 4,009,984 |
| 20 | file | 4,286,496 | 4,297,318 | 30,339 | 799 | 4,257,184 |
| 21 | file | 4,289,160 | 4,299,982 | 20,141 | 826 | 4,487,904 |

#### M04

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 4,236,336 | 4,249,002 | 164,729 | 299,138 | 499,712 |
| 2 | workspace | 4,238,852 | 4,251,518 | 18,550 | 1,024 | 635,704 |
| 3 | workspace | 4,241,340 | 4,254,006 | 18,203 | 1,081 | 751,064 |
| 4 | workspace | 4,243,836 | 4,256,502 | 18,362 | 1,120 | 878,784 |
| 5 | workspace | 4,246,292 | 4,258,958 | 18,068 | 1,151 | 1,022,984 |
| 6 | workspace | 4,248,720 | 4,261,386 | 18,198 | 1,141 | 1,158,944 |
| 7 | workspace | 4,251,116 | 4,263,782 | 17,966 | 1,148 | 1,307,264 |
| 8 | workspace | 4,253,476 | 4,266,142 | 40,595 | 1,172 | 1,513,264 |
| 9 | workspace | 4,255,836 | 4,268,502 | 35,397 | 1,180 | 1,698,664 |
| 10 | workspace | 4,258,208 | 4,270,874 | 42,793 | 1,205 | 1,908,784 |
| 11 | workspace | 4,261,157 | 4,273,823 | 35,682 | 1,152 | 2,090,064 |
| 12 | workspace | 4,264,059 | 4,276,725 | 32,712 | 1,191 | 2,291,944 |
| 13 | workspace | 4,266,982 | 4,279,648 | 29,897 | 1,166 | 2,506,184 |
| 14 | workspace | 4,269,889 | 4,282,555 | 20,266 | 1,182 | 2,695,704 |
| 15 | workspace | 4,272,716 | 4,285,382 | 26,994 | 1,156 | 2,893,464 |
| 16 | workspace | 4,275,559 | 4,288,225 | 45,276 | 1,185 | 3,128,304 |
| 17 | workspace | 4,278,325 | 4,290,991 | 26,767 | 1,142 | 3,342,544 |
| 18 | workspace | 4,281,105 | 4,293,771 | 33,588 | 1,196 | 3,589,744 |
| 19 | workspace | 4,283,818 | 4,296,484 | 19,382 | 1,178 | 3,795,744 |
| 20 | workspace | 4,286,496 | 4,299,162 | 30,929 | 1,147 | 4,022,344 |
| 21 | workspace | 4,289,160 | 4,301,826 | 20,941 | 1,181 | 4,253,064 |

#### M05

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 4,236,336 | 4,249,002 | 165,939 | 302,018 | 503,808 |
| 2 | file | 4,238,852 | 4,251,818 | 93,637 | 1,037 | 775,760 |
| 3 | file | 4,241,340 | 4,254,306 | 25,156 | 1,140 | 965,280 |
| 4 | file | 4,243,836 | 4,256,802 | 25,642 | 1,147 | 1,175,400 |
| 5 | file | 4,246,292 | 4,259,258 | 25,747 | 1,211 | 1,364,920 |
| 6 | file | 4,248,720 | 4,261,686 | 26,186 | 1,136 | 1,579,160 |
| 7 | file | 4,251,116 | 4,264,082 | 26,261 | 1,203 | 1,793,400 |
| 8 | file | 4,253,476 | 4,266,442 | 26,403 | 1,146 | 2,007,640 |
| 9 | file | 4,255,836 | 4,268,802 | 52,506 | 1,195 | 2,242,480 |
| 10 | file | 4,258,208 | 4,271,174 | 38,105 | 1,185 | 2,510,280 |
| 11 | file | 4,261,157 | 4,274,223 | 49,702 | 1,170 | 2,765,720 |
| 12 | file | 4,264,059 | 4,277,125 | 44,445 | 1,189 | 3,054,120 |
| 13 | file | 4,266,982 | 4,280,048 | 37,952 | 1,172 | 3,321,920 |
| 14 | file | 4,269,889 | 4,282,955 | 34,790 | 1,200 | 3,569,120 |
| 15 | file | 4,272,716 | 4,285,782 | 29,870 | 1,167 | 3,820,440 |
| 16 | file | 4,275,559 | 4,288,625 | 50,970 | 1,206 | 4,108,840 |
| 17 | file | 4,278,325 | 4,291,391 | 39,998 | 1,158 | 4,376,640 |
| 18 | file | 4,281,105 | 4,294,171 | 48,592 | 1,212 | 4,693,880 |
| 19 | file | 4,283,818 | 4,296,884 | 32,059 | 1,191 | 5,763,072 |
| 20 | file | 4,286,496 | 4,299,562 | 40,600 | 1,163 | 5,763,072 |
| 21 | file | 4,289,160 | 4,302,226 | 33,013 | 1,196 | 5,763,072 |

#### M06

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 68,161,536 | 68,379,439 | 68,358,952 | 966,500 | 69,238,784 |
| 2 | workspace | 68,161,537 | 7,309 | 1,021 | 967 | 69,362,416 |
| 3 | workspace | 68,161,538 | 44,947 | 4,702 | 4,519 | 69,486,016 |
| 4 | workspace | 68,161,538 | 14,012 | 4,874 | 725 | 69,580,776 |
| 5 | workspace | 69,210,114 | 6,971 | 2,492 | 2,492 | 69,659,056 |
| 6 | workspace | 69,210,113 | 4,691 | 886 | 886 | 69,745,576 |

#### M08

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 33,542,144 | 33,648,165 | 22,252,828 | 548,375 | 22,777,856 |
| 2 | workspace | 33,542,144 | 4,525,892 | 326,495 | 73,589 | 23,474,168 |
| 3 | workspace | 33,542,144 | 4,528,636 | 167,301 | 81,389 | 24,108,648 |
| 4 | workspace | 33,542,144 | 4,531,528 | 173,395 | 84,581 | 24,870,848 |
| 5 | workspace | 33,542,144 | 4,534,380 | 170,914 | 82,508 | 25,793,728 |
| 6 | workspace | 33,542,144 | 4,537,192 | 174,130 | 85,414 | 26,807,248 |
| 7 | workspace | 33,542,144 | 4,540,044 | 180,885 | 89,693 | 28,348,416 |
| 8 | workspace | 33,542,144 | 4,542,416 | 187,370 | 92,725 | 28,348,416 |
| 9 | workspace | 33,542,144 | 4,544,948 | 180,562 | 86,588 | 28,348,416 |
| 10 | workspace | 33,542,144 | 4,547,360 | 327,210 | 126,075 | 30,146,624 |
| 11 | workspace | 33,542,144 | 4,550,132 | 195,387 | 92,826 | 29,413,376 |
| 12 | workspace | 33,542,144 | 28,774,381 | 749,584 | 59,951 | 31,129,088 |

## Observations

- M03 route pre-check: file Σ new_stored_bytes = 707,223 B vs workspace = 707,283 B (diff 0.01%); selected `file` route for M03, M04, M05.
- M04 ran on `workspace` route (POSIX write temp + `os.replace`) because 2.0 `file.apply` `mv` refuses `Exists` on an existing destination.
- M03 (file): Raw 89.50 MB → Stored 4.21 MB (21.24×).
- M04 (workspace): Raw 89.50 MB → Stored 3.99 MB (22.43×).
- M05 (file): Raw 89.50 MB → Stored 5.49 MB (16.31×).
- M06 (64 MiB random, 5 edits): per-edit `new_stored_bytes` = [1021, 4702, 4874, 2492, 886] B; total Stored 69.48 MB (5.92×).
- M08 (SQLite DB): avg 1%-update Commit `new_stored_bytes` = 208,365 B; `VACUUM` Commit = 749,584 B.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Run on local x86_64 WSL2; nothing timed; Store `dedupe` field unused.
- M03 route pre-check: file Σ new_stored_bytes = 707,223 B vs workspace = 707,283 B (diff 0.01%); selected `file` route for M03, M04, M05.
- M04 ran on `workspace` route (POSIX write temp + `os.replace`) because 2.0 `file.apply` `mv` refuses `Exists` on an existing destination.

## Cleanup

COMPLETE
