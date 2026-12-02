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
| Host load | 1-minute load average 0.81 → 0.88 |
| Free disk | host 1010.8 GB → 1010.7 GB; Docker 941.3 GiB → 941.3 GiB |
| Runner | `shared/` at `4148626`; `python3 fs-storage/deltas/src/run.py --env /bench/campaign-2026-12-02/env.json` |

## Headline

| Case | Route | Commits | Raw MB | Stored MB | Raw ÷ stored | Dedup × | Compression × | Whole-file unique B |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M03 | file | 21 | 89.50 | 4.24 | 21.12× | 1.00× | 125.97× | 89,503,278 |
| M04 | workspace | 21 | 89.50 | 4.05 | 22.11× | 1.00× | 125.02× | 89,503,278 |
| M05 | file | 21 | 89.50 | 5.49 | 16.29× | 1.00× | 94.32× | 89,503,278 |
| M06 | workspace | 6 | 404.75 | 69.60 | 5.82× | 5.91× | 1.00× | 404,750,336 |
| M08 | workspace | 12 | 402.51 | 30.22 | 13.32× | 3.73× | 4.30× | 402,505,728 |

- Raw = Σ Commit `size`. Stored = final Store `size` − empty-Store `size` (SQLite file + WAL).
- Dedup = Raw ÷ Σ `new_canonical_bytes`. Compression = Σ `new_canonical_bytes` ÷ Σ `new_stored_bytes`.
- Whole-file unique = what an overlayfs or Docker-layer copy-up would store.

### Per Commit

#### M03

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 4,236,336 | 4,249,002 | 164,841 | 299,024 | 499,712 |
| 2 | file | 4,238,852 | 4,249,674 | 18,283 | 757 | 639,824 |
| 3 | file | 4,241,340 | 4,252,162 | 17,912 | 790 | 779,904 |
| 4 | file | 4,243,836 | 4,254,658 | 17,999 | 757 | 948,824 |
| 5 | file | 4,246,292 | 4,257,114 | 17,738 | 821 | 1,088,904 |
| 6 | file | 4,248,720 | 4,259,542 | 17,808 | 751 | 1,257,824 |
| 7 | file | 4,251,116 | 4,261,938 | 17,642 | 824 | 1,422,624 |
| 8 | file | 4,253,476 | 4,264,298 | 44,163 | 775 | 1,636,864 |
| 9 | file | 4,255,836 | 4,266,658 | 34,372 | 826 | 1,822,264 |
| 10 | file | 4,258,208 | 4,269,030 | 42,706 | 756 | 2,036,504 |
| 11 | file | 4,261,157 | 4,271,979 | 37,466 | 804 | 2,267,224 |
| 12 | file | 4,264,059 | 4,274,881 | 29,360 | 777 | 2,481,464 |
| 13 | file | 4,266,982 | 4,277,804 | 30,330 | 804 | 2,679,224 |
| 14 | file | 4,269,889 | 4,280,711 | 19,860 | 821 | 2,885,224 |
| 15 | file | 4,272,716 | 4,283,538 | 27,463 | 784 | 3,091,224 |
| 16 | file | 4,275,559 | 4,286,381 | 44,840 | 813 | 3,338,424 |
| 17 | file | 4,278,325 | 4,289,147 | 26,835 | 778 | 3,560,904 |
| 18 | file | 4,281,105 | 4,291,927 | 34,034 | 816 | 3,812,224 |
| 19 | file | 4,283,818 | 4,294,640 | 18,305 | 768 | 4,042,944 |
| 20 | file | 4,286,496 | 4,297,318 | 30,246 | 800 | 4,277,784 |
| 21 | file | 4,289,160 | 4,299,982 | 20,148 | 828 | 4,512,624 |

#### M04

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 4,236,336 | 4,249,002 | 166,033 | 306,024 | 507,904 |
| 2 | workspace | 4,238,852 | 4,251,518 | 18,550 | 1,024 | 643,896 |
| 3 | workspace | 4,241,340 | 4,254,006 | 18,200 | 1,078 | 759,256 |
| 4 | workspace | 4,243,836 | 4,256,502 | 18,363 | 1,121 | 886,976 |
| 5 | workspace | 4,246,292 | 4,258,958 | 18,069 | 1,152 | 1,031,176 |
| 6 | workspace | 4,248,720 | 4,261,386 | 18,197 | 1,140 | 1,167,136 |
| 7 | workspace | 4,251,116 | 4,263,782 | 17,976 | 1,158 | 1,307,216 |
| 8 | workspace | 4,253,476 | 4,266,142 | 44,537 | 1,168 | 1,504,976 |
| 9 | workspace | 4,255,836 | 4,268,502 | 28,947 | 1,165 | 1,702,736 |
| 10 | workspace | 4,258,208 | 4,270,874 | 46,754 | 1,204 | 1,908,736 |
| 11 | workspace | 4,261,157 | 4,273,823 | 35,412 | 1,160 | 2,102,376 |
| 12 | workspace | 4,264,059 | 4,276,725 | 34,250 | 1,191 | 2,316,616 |
| 13 | workspace | 4,266,982 | 4,279,648 | 27,573 | 1,168 | 2,518,496 |
| 14 | workspace | 4,269,889 | 4,282,555 | 18,816 | 1,179 | 2,703,896 |
| 15 | workspace | 4,272,716 | 4,285,382 | 28,916 | 1,153 | 2,909,896 |
| 16 | workspace | 4,275,559 | 4,288,225 | 44,598 | 1,188 | 3,132,376 |
| 17 | workspace | 4,278,325 | 4,290,991 | 28,112 | 1,139 | 3,367,216 |
| 18 | workspace | 4,281,105 | 4,293,771 | 34,264 | 1,192 | 3,622,656 |
| 19 | workspace | 4,283,818 | 4,296,484 | 19,381 | 1,177 | 3,845,136 |
| 20 | workspace | 4,286,496 | 4,299,162 | 30,589 | 1,148 | 4,067,616 |
| 21 | workspace | 4,289,160 | 4,301,826 | 20,502 | 1,182 | 4,310,696 |

#### M05

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 4,236,336 | 4,249,002 | 163,935 | 299,924 | 499,712 |
| 2 | file | 4,238,852 | 4,251,818 | 95,956 | 1,034 | 771,664 |
| 3 | file | 4,241,340 | 4,254,306 | 25,160 | 1,144 | 957,064 |
| 4 | file | 4,243,836 | 4,256,802 | 25,639 | 1,144 | 1,167,184 |
| 5 | file | 4,246,292 | 4,259,258 | 25,750 | 1,214 | 1,352,584 |
| 6 | file | 4,248,720 | 4,261,686 | 26,182 | 1,132 | 1,566,824 |
| 7 | file | 4,251,116 | 4,264,082 | 26,260 | 1,202 | 1,781,064 |
| 8 | file | 4,253,476 | 4,266,442 | 26,404 | 1,147 | 1,995,304 |
| 9 | file | 4,255,836 | 4,268,802 | 55,425 | 1,200 | 2,250,744 |
| 10 | file | 4,258,208 | 4,271,174 | 36,367 | 1,184 | 2,510,304 |
| 11 | file | 4,261,157 | 4,274,223 | 47,524 | 1,176 | 2,765,744 |
| 12 | file | 4,264,059 | 4,277,125 | 43,870 | 1,185 | 3,058,264 |
| 13 | file | 4,266,982 | 4,280,048 | 41,020 | 1,169 | 3,334,304 |
| 14 | file | 4,269,889 | 4,282,955 | 34,787 | 1,197 | 3,602,104 |
| 15 | file | 4,272,716 | 4,285,782 | 31,217 | 1,166 | 3,874,024 |
| 16 | file | 4,275,559 | 4,288,625 | 47,195 | 1,205 | 4,158,304 |
| 17 | file | 4,278,325 | 4,291,391 | 42,329 | 1,159 | 4,434,344 |
| 18 | file | 4,281,105 | 4,294,171 | 52,132 | 1,211 | 4,768,064 |
| 19 | file | 4,283,818 | 4,296,884 | 30,645 | 1,185 | 5,767,168 |
| 20 | file | 4,286,496 | 4,299,562 | 36,090 | 1,166 | 5,767,168 |
| 21 | file | 4,289,160 | 4,302,226 | 37,929 | 1,194 | 5,767,168 |

#### M06

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 67,108,864 | 67,323,103 | 67,302,889 | 959,471 | 68,177,920 |
| 2 | workspace | 67,108,865 | 7,147 | 1,023 | 969 | 68,289,192 |
| 3 | workspace | 67,108,866 | 44,785 | 4,700 | 4,517 | 68,425,152 |
| 4 | workspace | 67,108,866 | 13,850 | 4,867 | 718 | 68,524,032 |
| 5 | workspace | 68,157,442 | 1,056,519 | 1,052,185 | 2,483 | 69,805,352 |
| 6 | workspace | 68,157,441 | 4,529 | 901 | 901 | 69,863,032 |

#### M08

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 33,542,144 | 33,648,165 | 22,252,828 | 548,375 | 22,777,856 |
| 2 | workspace | 33,542,144 | 4,525,892 | 326,495 | 73,589 | 23,474,168 |
| 3 | workspace | 33,542,144 | 4,528,636 | 167,301 | 81,389 | 24,104,528 |
| 4 | workspace | 33,542,144 | 4,531,528 | 173,396 | 84,582 | 24,862,608 |
| 5 | workspace | 33,542,144 | 4,534,380 | 170,914 | 82,508 | 25,781,368 |
| 6 | workspace | 33,542,144 | 4,537,192 | 174,131 | 85,415 | 26,794,888 |
| 7 | workspace | 33,542,144 | 4,540,044 | 180,885 | 89,693 | 28,352,512 |
| 8 | workspace | 33,542,144 | 4,542,416 | 187,371 | 92,726 | 28,352,512 |
| 9 | workspace | 33,542,144 | 4,544,948 | 180,560 | 86,586 | 28,352,512 |
| 10 | workspace | 33,542,144 | 4,547,360 | 327,211 | 126,076 | 29,397,056 |
| 11 | workspace | 33,542,144 | 4,550,132 | 195,389 | 92,828 | 29,409,280 |
| 12 | workspace | 33,542,144 | 28,774,381 | 749,584 | 59,951 | 31,091,984 |

## Observations

- M03 route pre-check: file Σ new_stored_bytes = 708,268 B vs workspace = 706,638 B (diff 0.23%); selected `file` route for M03, M04, M05.
- M04 ran on `workspace` route (POSIX write temp + `os.replace`) because 2.0 `file.apply` `mv` refuses `Exists` on an existing destination.
- M03 (file): Raw 89.50 MB → Stored 4.24 MB (21.12×).
- M04 (workspace): Raw 89.50 MB → Stored 4.05 MB (22.11×).
- M05 (file): Raw 89.50 MB → Stored 5.49 MB (16.29×).
- M06 (64 MiB random, 5 edits): per-edit `new_stored_bytes` = [1023, 4700, 4867, 1052185, 901] B; total Stored 69.60 MB (5.82×).
- M08 (SQLite DB): avg 1%-update Commit `new_stored_bytes` = 208,365 B; `VACUUM` Commit = 749,584 B.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Run on local x86_64 WSL2; nothing timed; Store `dedupe` field unused.
- M03 route pre-check: file Σ new_stored_bytes = 708,268 B vs workspace = 706,638 B (diff 0.23%); selected `file` route for M03, M04, M05.
- M04 ran on `workspace` route (POSIX write temp + `os.replace`) because 2.0 `file.apply` `mv` refuses `Exists` on an existing destination.

## Cleanup

COMPLETE
