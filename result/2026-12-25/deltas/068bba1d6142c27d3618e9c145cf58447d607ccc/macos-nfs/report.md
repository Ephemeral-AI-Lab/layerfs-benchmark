# deltas — 2026-12-25

**5 of 5 rows ran; none failed; macOS native NFS (Apple M2, upstream main, layerfs-project#423).**

Nothing is timed. Bytes come from `store get --with stats` and `commit list --detail`; the Store's own `dedupe` field is not used.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-storage` / `deltas`, spec [layerfs-project#221](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/221) |
| LayerFS | `068bba1d6142c27d3618e9c145cf58447d607ccc`; CLI `7f967a00fd08b64c44160d1e19f1d7f8eddca29a1c1b82bf40865014f00860ab`, daemon `ec271a67e0cc2a4ae7625db8948241e4ba1d743b15dc4ed0b5a503fb6bafc63f`; `release` build; `Ephemeral-AI-Lab/layerfs` `main` ([layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423)) |
| Image | none (native `macos-host` host-process Sandbox; no container image) |
| Machine | native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Store | SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Host load | 1-minute load average 3.23 → 3.00 |
| Free disk | host 96.2 GB → 96.1 GB |
| Wall time | 24.6 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `3b067b9` (`mac/native-runner` native macOS harness); `python3 fs-storage/deltas/src/run.py --env env-upstream.json` |

## Headline

| Case | Route | Commits | Raw MB | Stored MB | Raw ÷ stored | Dedup × | Compression × | Whole-file unique B |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M03 | file | 21 | 89.50 | 2.56 | 34.94× | 1.00× | 126.68× | 89,503,278 |
| M04 | workspace | 21 | 89.50 | 1.28 | 69.95× | 1.00× | 125.45× | 89,503,278 |
| M05 | file | 21 | 89.50 | 3.70 | 24.16× | 1.00× | 94.70× | 89,503,278 |
| M06 | workspace | 6 | 404.75 | 69.03 | 5.86× | 5.91× | 1.00× | 404,750,336 |
| M08 | workspace | 12 | 402.51 | 30.74 | 13.09× | 3.57× | 4.32× | 402,505,728 |

- Raw = Σ Commit `size`. Stored = final Store `size` − empty-Store `size` (SQLite file + WAL).
- Dedup = Raw ÷ Σ `new_canonical_bytes`. Compression = Σ `new_canonical_bytes` ÷ Σ `new_stored_bytes`.
- Whole-file unique = what an overlayfs or Docker-layer copy-up would store.

### Per Commit

#### M03

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 4,236,336 | 4,249,002 | 165,455 | 306,604 | 1,192,072 |
| 2 | file | 4,238,852 | 4,249,674 | 18,281 | 755 | 1,352,752 |
| 3 | file | 4,241,340 | 4,252,162 | 17,904 | 782 | 1,476,352 |
| 4 | file | 4,243,836 | 4,254,658 | 18,000 | 758 | 1,727,168 |
| 5 | file | 4,246,292 | 4,257,114 | 17,734 | 817 | 1,727,168 |
| 6 | file | 4,248,720 | 4,259,542 | 17,808 | 751 | 1,727,168 |
| 7 | file | 4,251,116 | 4,261,938 | 17,642 | 824 | 1,727,168 |
| 8 | file | 4,253,476 | 4,264,298 | 43,822 | 787 | 1,862,336 |
| 9 | file | 4,255,836 | 4,266,658 | 31,524 | 819 | 1,862,336 |
| 10 | file | 4,258,208 | 4,269,030 | 38,042 | 758 | 1,862,336 |
| 11 | file | 4,261,157 | 4,271,979 | 36,341 | 797 | 1,997,504 |
| 12 | file | 4,264,059 | 4,274,881 | 34,563 | 773 | 1,997,504 |
| 13 | file | 4,266,982 | 4,277,804 | 28,894 | 802 | 1,997,504 |
| 14 | file | 4,269,889 | 4,280,711 | 19,902 | 818 | 2,145,152 |
| 15 | file | 4,272,716 | 4,283,538 | 26,625 | 787 | 2,145,152 |
| 16 | file | 4,275,559 | 4,286,381 | 44,377 | 814 | 2,145,152 |
| 17 | file | 4,278,325 | 4,289,147 | 26,003 | 773 | 2,288,512 |
| 18 | file | 4,281,105 | 4,291,927 | 35,099 | 813 | 2,288,512 |
| 19 | file | 4,283,818 | 4,294,640 | 18,307 | 770 | 2,288,512 |
| 20 | file | 4,286,496 | 4,297,318 | 31,428 | 801 | 2,592,768 |
| 21 | file | 4,289,160 | 4,299,982 | 20,588 | 828 | 2,835,848 |

#### M04

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 4,236,336 | 4,249,002 | 165,454 | 306,604 | 1,192,072 |
| 2 | workspace | 4,238,852 | 4,251,518 | 18,552 | 1,026 | 643,896 |
| 3 | workspace | 4,241,340 | 4,254,006 | 18,202 | 1,080 | 755,136 |
| 4 | workspace | 4,243,836 | 4,256,502 | 18,360 | 1,118 | 899,336 |
| 5 | workspace | 4,246,292 | 4,258,958 | 18,070 | 1,153 | 1,137,720 |
| 6 | workspace | 4,248,720 | 4,261,386 | 18,193 | 1,136 | 758,680 |
| 7 | workspace | 4,251,116 | 4,263,782 | 17,968 | 1,150 | 774,968 |
| 8 | workspace | 4,253,476 | 4,266,142 | 44,206 | 1,171 | 853,056 |
| 9 | workspace | 4,255,836 | 4,268,502 | 31,885 | 1,180 | 1,034,336 |
| 10 | workspace | 4,258,208 | 4,270,874 | 38,491 | 1,207 | 976,032 |
| 11 | workspace | 4,261,157 | 4,273,823 | 36,697 | 1,153 | 1,012,800 |
| 12 | workspace | 4,264,059 | 4,276,725 | 34,978 | 1,188 | 1,078,408 |
| 13 | workspace | 4,266,982 | 4,279,648 | 29,260 | 1,168 | 1,144,040 |
| 14 | workspace | 4,269,889 | 4,282,555 | 20,271 | 1,187 | 1,172,592 |
| 15 | workspace | 4,272,716 | 4,285,382 | 26,988 | 1,150 | 1,209,480 |
| 16 | workspace | 4,275,559 | 4,288,225 | 44,754 | 1,191 | 1,283,400 |
| 17 | workspace | 4,278,325 | 4,290,991 | 26,367 | 1,137 | 1,361,320 |
| 18 | workspace | 4,281,105 | 4,293,771 | 35,480 | 1,194 | 1,402,232 |
| 19 | workspace | 4,283,818 | 4,296,484 | 18,706 | 1,169 | 1,426,640 |
| 20 | workspace | 4,286,496 | 4,299,162 | 31,774 | 1,147 | 1,488,248 |
| 21 | workspace | 4,289,160 | 4,301,826 | 20,940 | 1,180 | 1,541,520 |

#### M05

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 4,236,336 | 4,249,002 | 165,448 | 306,604 | 1,187,952 |
| 2 | file | 4,238,852 | 4,251,818 | 91,181 | 1,032 | 1,459,872 |
| 3 | file | 4,241,340 | 4,254,306 | 25,163 | 1,147 | 1,800,896 |
| 4 | file | 4,243,836 | 4,256,802 | 25,635 | 1,140 | 1,800,896 |
| 5 | file | 4,246,292 | 4,259,258 | 25,752 | 1,216 | 1,800,896 |
| 6 | file | 4,248,720 | 4,261,686 | 26,183 | 1,133 | 1,956,544 |
| 7 | file | 4,251,116 | 4,264,082 | 26,262 | 1,204 | 1,956,544 |
| 8 | file | 4,253,476 | 4,266,442 | 26,405 | 1,148 | 1,956,544 |
| 9 | file | 4,255,836 | 4,268,802 | 55,285 | 1,196 | 2,136,768 |
| 10 | file | 4,258,208 | 4,271,174 | 35,703 | 1,184 | 2,136,768 |
| 11 | file | 4,261,157 | 4,274,223 | 51,816 | 1,169 | 2,136,768 |
| 12 | file | 4,264,059 | 4,277,125 | 42,578 | 1,190 | 2,316,992 |
| 13 | file | 4,266,982 | 4,280,048 | 39,548 | 1,168 | 2,316,992 |
| 14 | file | 4,269,889 | 4,282,955 | 34,785 | 1,195 | 2,456,256 |
| 15 | file | 4,272,716 | 4,285,782 | 31,819 | 1,164 | 2,456,256 |
| 16 | file | 4,275,559 | 4,288,625 | 46,533 | 1,205 | 2,456,256 |
| 17 | file | 4,278,325 | 4,291,391 | 41,813 | 1,162 | 2,924,784 |
| 18 | file | 4,281,105 | 4,294,171 | 50,326 | 1,215 | 3,217,304 |
| 19 | file | 4,283,818 | 4,296,884 | 30,963 | 1,192 | 3,501,584 |
| 20 | file | 4,286,496 | 4,299,562 | 39,319 | 1,162 | 3,978,376 |
| 21 | file | 4,289,160 | 4,302,226 | 35,448 | 1,197 | 3,978,376 |

#### M06

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 67,108,864 | 67,323,103 | 67,302,889 | 959,471 | 138,827,712 |
| 2 | workspace | 67,108,865 | 7,147 | 1,022 | 968 | 68,285,072 |
| 3 | workspace | 67,108,866 | 44,785 | 4,702 | 4,519 | 68,421,032 |
| 4 | workspace | 67,108,866 | 13,850 | 4,867 | 718 | 68,511,672 |
| 5 | workspace | 68,157,442 | 1,056,519 | 1,052,185 | 2,483 | 69,788,872 |
| 6 | workspace | 68,157,441 | 4,529 | 901 | 901 | 69,292,472 |

#### M08

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 33,542,144 | 33,648,165 | 22,262,076 | 547,348 | 40,724,560 |
| 2 | workspace | 33,542,144 | 4,525,892 | 326,502 | 73,592 | 23,474,120 |
| 3 | workspace | 33,542,144 | 4,528,636 | 167,296 | 81,384 | 24,104,480 |
| 4 | workspace | 33,542,144 | 4,531,528 | 173,343 | 84,529 | 24,862,560 |
| 5 | workspace | 33,542,144 | 4,534,380 | 170,888 | 82,482 | 24,474,624 |
| 6 | workspace | 33,542,144 | 4,537,192 | 174,143 | 85,427 | 24,864,680 |
| 7 | workspace | 33,542,144 | 4,540,044 | 180,878 | 89,686 | 25,217,536 |
| 8 | workspace | 33,542,144 | 4,542,416 | 187,391 | 92,746 | 25,586,848 |
| 9 | workspace | 33,542,144 | 4,544,948 | 180,590 | 86,616 | 25,960,352 |
| 10 | workspace | 33,542,144 | 4,547,360 | 327,218 | 126,079 | 26,449,168 |
| 11 | workspace | 33,542,144 | 4,550,132 | 195,392 | 92,831 | 26,858,864 |
| 12 | workspace | 33,542,144 | 33,649,264 | 1,708,627 | 60,796 | 31,014,912 |

## Observations

- M03 route pre-check: file Σ new_stored_bytes = 708,320 B vs workspace = 708,348 B (diff 0.00%); selected `file` route for M03, M04, M05.
- M04 ran on `workspace` route (POSIX write temp + `os.replace`) because 2.0 `file.apply` `mv` refuses `Exists` on an existing destination.
- M03 (file): Raw 89.50 MB → Stored 2.56 MB (34.94×).
- M04 (workspace): Raw 89.50 MB → Stored 1.28 MB (69.95×).
- M05 (file): Raw 89.50 MB → Stored 3.70 MB (24.16×).
- M06 (64 MiB random, 5 edits): per-edit `new_stored_bytes` = [1022, 4702, 4867, 1052185, 901] B; total Stored 69.03 MB (5.86×).
- M08 (SQLite DB): avg 1%-update Commit `new_stored_bytes` = 208,364 B; `VACUUM` Commit = 1,708,627 B.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Machine: native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)); nothing timed; Store `dedupe` field unused.
- M03 route pre-check: file Σ new_stored_bytes = 708,320 B vs workspace = 708,348 B (diff 0.00%); selected `file` route for M03, M04, M05.
- M04 ran on `workspace` route (POSIX write temp + `os.replace`) because 2.0 `file.apply` `mv` refuses `Exists` on an existing destination.
- Persistence & comparison context: SQLite `normal` profile (`WAL`, `synchronous=NORMAL`), `Durable: NOT_RUN` (disabled by owner until explicit reauthorization), `n=1` per row; part of the 3-arm macOS native NFS comparison (`upstream` `068bba1d61` vs 4-PR `47cbcf6c45` vs archived 14-PR `00e4ede46e`) summarized in [layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423).

## Cleanup

COMPLETE
