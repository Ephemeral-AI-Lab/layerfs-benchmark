# deltas — 2026-12-25

**5 of 5 rows ran; none failed; macOS native NFS (Apple M2, archived 14-PR legacy, layerfs-project#423).**

Nothing is timed. Bytes come from `store get --with stats` and `commit list --detail`; the Store's own `dedupe` field is not used.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-storage` / `deltas`, spec [layerfs-project#221](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/221) |
| LayerFS | `00e4ede46e79730ad19efe4319873e3ef73e8fce`; CLI `a77ed428e7946fe7342bdb495c05e2b3f4334d9d6eadfc637f3f82f2b308d2b6`, daemon `63a010aee1c28f65828d32c916fe8c31da5aaa17d5bdec00d49b39158350d1de`; `release` build; archived 14-PR branch `jiangkoumo/layerfs:mac-nfs-wave1-legacy` ([layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423)) |
| Image | none (native `macos-host` host-process Sandbox; no container image) |
| Machine | native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Store | SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Host load | 1-minute load average 3.55 → 2.81 |
| Free disk | host 89.3 GB → 89.2 GB |
| Wall time | 27.8 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `3b067b9` (`mac/native-runner` native macOS harness); `python3 fs-storage/deltas/src/run.py --env env-legacy.json` |

## Headline

| Case | Route | Commits | Raw MB | Stored MB | Raw ÷ stored | Dedup × | Compression × | Whole-file unique B |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M03 | file | 21 | 89.50 | 3.48 | 25.69× | 1.00× | 126.68× | 89,503,278 |
| M04 | workspace | 21 | 89.50 | 1.27 | 70.41× | 1.00× | 125.45× | 89,503,278 |
| M05 | file | 21 | 89.50 | 2.87 | 31.21× | 1.00× | 94.70× | 89,503,278 |
| M06 | workspace | 6 | 404.75 | 69.49 | 5.82× | 5.91× | 1.00× | 404,750,336 |
| M08 | workspace | 12 | 402.51 | 30.75 | 13.09× | 3.57× | 4.32× | 402,505,728 |

- Raw = Σ Commit `size`. Stored = final Store `size` − empty-Store `size` (SQLite file + WAL).
- Dedup = Raw ÷ Σ `new_canonical_bytes`. Compression = Σ `new_canonical_bytes` ÷ Σ `new_stored_bytes`.
- Whole-file unique = what an overlayfs or Docker-layer copy-up would store.

### Per Commit

#### M03

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 4,236,336 | 4,249,002 | 165,452 | 306,604 | 1,192,072 |
| 2 | file | 4,238,852 | 4,249,674 | 18,280 | 754 | 1,352,752 |
| 3 | file | 4,241,340 | 4,252,162 | 17,905 | 783 | 1,476,352 |
| 4 | file | 4,243,836 | 4,254,658 | 17,989 | 747 | 1,698,352 |
| 5 | file | 4,246,292 | 4,257,114 | 17,732 | 815 | 1,698,352 |
| 6 | file | 4,248,720 | 4,259,542 | 17,807 | 750 | 1,698,352 |
| 7 | file | 4,251,116 | 4,261,938 | 17,635 | 817 | 1,698,352 |
| 8 | file | 4,253,476 | 4,264,298 | 43,811 | 776 | 1,833,520 |
| 9 | file | 4,255,836 | 4,266,658 | 31,524 | 819 | 1,833,520 |
| 10 | file | 4,258,208 | 4,269,030 | 38,040 | 756 | 1,833,520 |
| 11 | file | 4,261,157 | 4,271,979 | 36,346 | 802 | 2,067,544 |
| 12 | file | 4,264,059 | 4,274,881 | 34,565 | 775 | 2,285,904 |
| 13 | file | 4,266,982 | 4,277,804 | 28,892 | 800 | 2,504,264 |
| 14 | file | 4,269,889 | 4,280,711 | 19,902 | 818 | 2,820,832 |
| 15 | file | 4,272,716 | 4,283,538 | 26,624 | 786 | 3,030,952 |
| 16 | file | 4,275,559 | 4,286,381 | 44,378 | 815 | 3,265,792 |
| 17 | file | 4,278,325 | 4,289,147 | 26,009 | 779 | 3,639,896 |
| 18 | file | 4,281,105 | 4,291,927 | 35,107 | 821 | 3,639,896 |
| 19 | file | 4,283,818 | 4,294,640 | 18,298 | 761 | 3,639,896 |
| 20 | file | 4,286,496 | 4,297,318 | 31,437 | 810 | 3,758,680 |
| 21 | file | 4,289,160 | 4,299,982 | 20,587 | 827 | 3,758,680 |

#### M04

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 4,236,336 | 4,249,002 | 165,454 | 306,604 | 1,192,072 |
| 2 | workspace | 4,238,852 | 4,251,518 | 18,547 | 1,021 | 639,776 |
| 3 | workspace | 4,241,340 | 4,254,006 | 18,201 | 1,079 | 751,016 |
| 4 | workspace | 4,243,836 | 4,256,502 | 18,360 | 1,118 | 672,592 |
| 5 | workspace | 4,246,292 | 4,258,958 | 18,071 | 1,154 | 709,456 |
| 6 | workspace | 4,248,720 | 4,261,386 | 18,193 | 1,136 | 758,680 |
| 7 | workspace | 4,251,116 | 4,263,782 | 17,967 | 1,149 | 774,968 |
| 8 | workspace | 4,253,476 | 4,266,142 | 44,205 | 1,170 | 853,056 |
| 9 | workspace | 4,255,836 | 4,268,502 | 31,885 | 1,180 | 1,034,336 |
| 10 | workspace | 4,258,208 | 4,270,874 | 38,489 | 1,205 | 988,392 |
| 11 | workspace | 4,261,157 | 4,273,823 | 36,705 | 1,161 | 1,012,800 |
| 12 | workspace | 4,264,059 | 4,276,725 | 34,980 | 1,190 | 1,078,408 |
| 13 | workspace | 4,266,982 | 4,279,648 | 29,259 | 1,167 | 1,139,920 |
| 14 | workspace | 4,269,889 | 4,282,555 | 20,264 | 1,180 | 1,180,856 |
| 15 | workspace | 4,272,716 | 4,285,382 | 26,993 | 1,155 | 1,213,600 |
| 16 | workspace | 4,275,559 | 4,288,225 | 44,747 | 1,184 | 1,287,520 |
| 17 | workspace | 4,278,325 | 4,290,991 | 26,370 | 1,140 | 1,357,176 |
| 18 | workspace | 4,281,105 | 4,293,771 | 35,481 | 1,195 | 1,406,304 |
| 19 | workspace | 4,283,818 | 4,296,484 | 18,719 | 1,182 | 1,426,640 |
| 20 | workspace | 4,286,496 | 4,299,162 | 31,769 | 1,142 | 1,484,152 |
| 21 | workspace | 4,289,160 | 4,301,826 | 20,934 | 1,174 | 1,533,280 |

#### M05

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 4,236,336 | 4,249,002 | 165,449 | 306,604 | 1,192,072 |
| 2 | file | 4,238,852 | 4,251,818 | 91,183 | 1,034 | 1,463,992 |
| 3 | file | 4,241,340 | 4,254,306 | 25,156 | 1,140 | 1,805,016 |
| 4 | file | 4,243,836 | 4,256,802 | 25,628 | 1,133 | 1,805,016 |
| 5 | file | 4,246,292 | 4,259,258 | 25,749 | 1,213 | 1,805,016 |
| 6 | file | 4,248,720 | 4,261,686 | 26,189 | 1,139 | 1,960,664 |
| 7 | file | 4,251,116 | 4,264,082 | 26,257 | 1,199 | 1,960,664 |
| 8 | file | 4,253,476 | 4,266,442 | 26,405 | 1,148 | 1,960,664 |
| 9 | file | 4,255,836 | 4,268,802 | 55,286 | 1,197 | 2,140,888 |
| 10 | file | 4,258,208 | 4,271,174 | 35,704 | 1,185 | 2,140,888 |
| 11 | file | 4,261,157 | 4,274,223 | 51,821 | 1,174 | 2,140,888 |
| 12 | file | 4,264,059 | 4,277,125 | 42,576 | 1,188 | 2,440,592 |
| 13 | file | 4,266,982 | 4,280,048 | 39,551 | 1,171 | 2,440,592 |
| 14 | file | 4,269,889 | 4,282,955 | 34,785 | 1,195 | 2,579,856 |
| 15 | file | 4,272,716 | 4,285,782 | 31,826 | 1,171 | 2,579,856 |
| 16 | file | 4,275,559 | 4,288,625 | 46,531 | 1,203 | 2,579,856 |
| 17 | file | 4,278,325 | 4,291,391 | 41,813 | 1,162 | 2,957,720 |
| 18 | file | 4,281,105 | 4,294,171 | 50,324 | 1,213 | 2,957,720 |
| 19 | file | 4,283,818 | 4,296,884 | 30,961 | 1,190 | 2,957,720 |
| 20 | file | 4,286,496 | 4,299,562 | 39,322 | 1,165 | 3,142,040 |
| 21 | file | 4,289,160 | 4,302,226 | 35,447 | 1,196 | 3,142,040 |

#### M06

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 67,108,864 | 67,323,103 | 67,302,889 | 959,471 | 138,815,352 |
| 2 | workspace | 67,108,865 | 7,147 | 1,023 | 969 | 72,372,224 |
| 3 | workspace | 67,108,866 | 44,785 | 4,701 | 4,518 | 68,313,912 |
| 4 | workspace | 67,108,866 | 13,850 | 4,867 | 718 | 68,421,032 |
| 5 | workspace | 68,157,442 | 1,056,519 | 1,052,185 | 2,483 | 69,698,232 |
| 6 | workspace | 68,157,441 | 4,529 | 901 | 901 | 69,755,912 |

#### M08

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 33,542,144 | 33,648,165 | 22,262,076 | 547,348 | 40,728,680 |
| 2 | workspace | 33,542,144 | 4,525,892 | 326,504 | 73,594 | 23,461,760 |
| 3 | workspace | 33,542,144 | 4,528,636 | 167,297 | 81,385 | 23,768,720 |
| 4 | workspace | 33,542,144 | 4,531,528 | 173,343 | 84,529 | 24,129,912 |
| 5 | workspace | 33,542,144 | 4,534,380 | 170,887 | 82,481 | 24,478,744 |
| 6 | workspace | 33,542,144 | 4,537,192 | 174,143 | 85,427 | 24,872,872 |
| 7 | workspace | 33,542,144 | 4,540,044 | 180,878 | 89,686 | 25,217,512 |
| 8 | workspace | 33,542,144 | 4,542,416 | 187,391 | 92,746 | 25,586,848 |
| 9 | workspace | 33,542,144 | 4,544,948 | 180,590 | 86,616 | 25,943,872 |
| 10 | workspace | 33,542,144 | 4,547,360 | 327,218 | 126,079 | 26,461,528 |
| 11 | workspace | 33,542,144 | 4,550,132 | 195,392 | 92,831 | 26,846,456 |
| 12 | workspace | 33,542,144 | 33,649,264 | 1,708,574 | 60,743 | 31,027,200 |

## Observations

- M03 route pre-check: file Σ new_stored_bytes = 708,362 B vs workspace = 708,332 B (diff 0.00%); selected `file` route for M03, M04, M05.
- M04 ran on `workspace` route (POSIX write temp + `os.replace`) because 2.0 `file.apply` `mv` refuses `Exists` on an existing destination.
- M03 (file): Raw 89.50 MB → Stored 3.48 MB (25.69×).
- M04 (workspace): Raw 89.50 MB → Stored 1.27 MB (70.41×).
- M05 (file): Raw 89.50 MB → Stored 2.87 MB (31.21×).
- M06 (64 MiB random, 5 edits): per-edit `new_stored_bytes` = [1023, 4701, 4867, 1052185, 901] B; total Stored 69.49 MB (5.82×).
- M08 (SQLite DB): avg 1%-update Commit `new_stored_bytes` = 208,364 B; `VACUUM` Commit = 1,708,574 B.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Machine: native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)); nothing timed; Store `dedupe` field unused.
- M03 route pre-check: file Σ new_stored_bytes = 708,362 B vs workspace = 708,332 B (diff 0.00%); selected `file` route for M03, M04, M05.
- M04 ran on `workspace` route (POSIX write temp + `os.replace`) because 2.0 `file.apply` `mv` refuses `Exists` on an existing destination.
- Persistence & comparison context: SQLite `normal` profile (`WAL`, `synchronous=NORMAL`), `Durable: NOT_RUN` (disabled by owner until explicit reauthorization), `n=1` per row; part of the 3-arm macOS native NFS comparison (`upstream` `068bba1d61` vs 4-PR `47cbcf6c45` vs archived 14-PR `00e4ede46e`) summarized in [layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423).

## Cleanup

COMPLETE
