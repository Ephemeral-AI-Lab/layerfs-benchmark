# deltas — 2026-12-25

**5 of 5 rows ran; none failed; macOS native NFS (Apple M2, 4-PR NFS #1483+#1448+#1467+#1466, layerfs-project#423).**

Nothing is timed. Bytes come from `store get --with stats` and `commit list --detail`; the Store's own `dedupe` field is not used.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-storage` / `deltas`, spec [layerfs-project#221](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/221) |
| LayerFS | `47cbcf6c4567d7705478aa56e2eeec27cc86f335`; CLI `229729bb007af4109bf3412d1f1f9dc6d0f1271e28e11ac050878aa07815e751`, daemon `158edbbabbbecb440bfd207325751a246645135c364e4e64416a421a7b09eed9`; `release` build; 4-PR NFS evaluation merge of `068bba1d61` + `#1483` (`845fac55f4`) + `#1448` (`4f6902f289`) + `#1467` (`83249e7d71`) + `#1466` (`2198ec9d8b`) ([layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423)) |
| Image | none (native `macos-host` host-process Sandbox; no container image) |
| Machine | native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Store | SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Host load | 1-minute load average 1.81 → 2.06 |
| Free disk | host 92.7 GB → 92.6 GB |
| Wall time | 24.3 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `3b067b9` (`mac/native-runner` native macOS harness); `python3 fs-storage/deltas/src/run.py --env env-nfs4.json` |

## Headline

| Case | Route | Commits | Raw MB | Stored MB | Raw ÷ stored | Dedup × | Compression × | Whole-file unique B |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M03 | file | 21 | 89.50 | 2.54 | 35.28× | 1.00× | 126.68× | 89,503,278 |
| M04 | workspace | 21 | 89.50 | 1.28 | 69.95× | 1.00× | 125.45× | 89,503,278 |
| M05 | file | 21 | 89.50 | 3.99 | 22.42× | 1.00× | 94.71× | 89,503,278 |
| M06 | workspace | 6 | 404.75 | 68.96 | 5.87× | 5.91× | 1.00× | 404,750,336 |
| M08 | workspace | 12 | 402.51 | 30.75 | 13.09× | 3.57× | 4.32× | 402,505,728 |

- Raw = Σ Commit `size`. Stored = final Store `size` − empty-Store `size` (SQLite file + WAL).
- Dedup = Raw ÷ Σ `new_canonical_bytes`. Compression = Σ `new_canonical_bytes` ÷ Σ `new_stored_bytes`.
- Whole-file unique = what an overlayfs or Docker-layer copy-up would store.

### Per Commit

#### M03

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 4,236,336 | 4,249,002 | 165,453 | 306,604 | 1,192,072 |
| 2 | file | 4,238,852 | 4,249,674 | 18,282 | 756 | 1,352,752 |
| 3 | file | 4,241,340 | 4,252,162 | 17,905 | 783 | 1,476,352 |
| 4 | file | 4,243,836 | 4,254,658 | 17,989 | 747 | 1,727,168 |
| 5 | file | 4,246,292 | 4,257,114 | 17,736 | 819 | 1,727,168 |
| 6 | file | 4,248,720 | 4,259,542 | 17,811 | 754 | 1,727,168 |
| 7 | file | 4,251,116 | 4,261,938 | 17,644 | 826 | 1,727,168 |
| 8 | file | 4,253,476 | 4,264,298 | 43,810 | 775 | 1,862,336 |
| 9 | file | 4,255,836 | 4,266,658 | 31,521 | 816 | 1,862,336 |
| 10 | file | 4,258,208 | 4,269,030 | 38,050 | 766 | 1,862,336 |
| 11 | file | 4,261,157 | 4,271,979 | 36,349 | 805 | 1,997,504 |
| 12 | file | 4,264,059 | 4,274,881 | 34,564 | 774 | 1,997,504 |
| 13 | file | 4,266,982 | 4,277,804 | 28,894 | 802 | 1,997,504 |
| 14 | file | 4,269,889 | 4,280,711 | 19,901 | 817 | 2,157,512 |
| 15 | file | 4,272,716 | 4,283,538 | 26,626 | 788 | 2,157,512 |
| 16 | file | 4,275,559 | 4,286,381 | 44,378 | 815 | 2,157,512 |
| 17 | file | 4,278,325 | 4,289,147 | 26,009 | 779 | 2,296,776 |
| 18 | file | 4,281,105 | 4,291,927 | 35,107 | 821 | 2,296,776 |
| 19 | file | 4,283,818 | 4,294,640 | 18,305 | 768 | 2,296,776 |
| 20 | file | 4,286,496 | 4,297,318 | 31,427 | 800 | 2,576,264 |
| 21 | file | 4,289,160 | 4,299,982 | 20,588 | 828 | 2,811,104 |

#### M04

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 4,236,336 | 4,249,002 | 165,454 | 306,604 | 1,192,072 |
| 2 | workspace | 4,238,852 | 4,251,518 | 18,552 | 1,026 | 639,776 |
| 3 | workspace | 4,241,340 | 4,254,006 | 18,206 | 1,084 | 751,016 |
| 4 | workspace | 4,243,836 | 4,256,502 | 18,364 | 1,122 | 895,216 |
| 5 | workspace | 4,246,292 | 4,258,958 | 18,069 | 1,152 | 1,035,296 |
| 6 | workspace | 4,248,720 | 4,261,386 | 18,196 | 1,139 | 758,680 |
| 7 | workspace | 4,251,116 | 4,263,782 | 17,966 | 1,148 | 774,968 |
| 8 | workspace | 4,253,476 | 4,266,142 | 44,208 | 1,173 | 853,056 |
| 9 | workspace | 4,255,836 | 4,268,502 | 31,872 | 1,167 | 1,042,576 |
| 10 | workspace | 4,258,208 | 4,270,874 | 38,488 | 1,204 | 1,000,752 |
| 11 | workspace | 4,261,157 | 4,273,823 | 36,704 | 1,160 | 1,016,896 |
| 12 | workspace | 4,264,059 | 4,276,725 | 34,980 | 1,190 | 1,082,528 |
| 13 | workspace | 4,266,982 | 4,279,648 | 29,260 | 1,168 | 1,288,528 |
| 14 | workspace | 4,269,889 | 4,282,555 | 20,267 | 1,183 | 1,180,856 |
| 15 | workspace | 4,272,716 | 4,285,382 | 26,993 | 1,155 | 1,217,720 |
| 16 | workspace | 4,275,559 | 4,288,225 | 44,749 | 1,186 | 1,287,496 |
| 17 | workspace | 4,278,325 | 4,290,991 | 26,366 | 1,136 | 1,348,960 |
| 18 | workspace | 4,281,105 | 4,293,771 | 35,479 | 1,193 | 1,402,208 |
| 19 | workspace | 4,283,818 | 4,296,484 | 18,714 | 1,177 | 1,422,520 |
| 20 | workspace | 4,286,496 | 4,299,162 | 31,774 | 1,147 | 1,480,032 |
| 21 | workspace | 4,289,160 | 4,301,826 | 20,940 | 1,180 | 1,541,544 |

#### M05

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 4,236,336 | 4,249,002 | 165,452 | 306,604 | 1,192,072 |
| 2 | file | 4,238,852 | 4,251,818 | 91,184 | 1,035 | 1,463,992 |
| 3 | file | 4,241,340 | 4,254,306 | 25,161 | 1,145 | 1,805,016 |
| 4 | file | 4,243,836 | 4,256,802 | 25,627 | 1,132 | 1,805,016 |
| 5 | file | 4,246,292 | 4,259,258 | 25,747 | 1,211 | 1,805,016 |
| 6 | file | 4,248,720 | 4,261,686 | 26,187 | 1,137 | 1,960,664 |
| 7 | file | 4,251,116 | 4,264,082 | 26,261 | 1,203 | 1,960,664 |
| 8 | file | 4,253,476 | 4,266,442 | 26,401 | 1,144 | 1,960,664 |
| 9 | file | 4,255,836 | 4,268,802 | 55,283 | 1,194 | 2,144,984 |
| 10 | file | 4,258,208 | 4,271,174 | 35,701 | 1,182 | 2,144,984 |
| 11 | file | 4,261,157 | 4,274,223 | 51,820 | 1,173 | 2,144,984 |
| 12 | file | 4,264,059 | 4,277,125 | 42,576 | 1,188 | 2,321,112 |
| 13 | file | 4,266,982 | 4,280,048 | 39,553 | 1,173 | 2,321,112 |
| 14 | file | 4,269,889 | 4,282,955 | 34,790 | 1,200 | 2,460,376 |
| 15 | file | 4,272,716 | 4,285,782 | 31,818 | 1,163 | 2,460,376 |
| 16 | file | 4,275,559 | 4,288,625 | 46,532 | 1,204 | 2,460,376 |
| 17 | file | 4,278,325 | 4,291,391 | 41,811 | 1,160 | 2,941,240 |
| 18 | file | 4,281,105 | 4,294,171 | 50,321 | 1,210 | 3,229,640 |
| 19 | file | 4,283,818 | 4,296,884 | 30,962 | 1,191 | 3,505,680 |
| 20 | file | 4,286,496 | 4,299,562 | 39,319 | 1,162 | 3,978,352 |
| 21 | file | 4,289,160 | 4,302,226 | 35,450 | 1,199 | 4,266,752 |

#### M06

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 67,108,864 | 67,323,103 | 67,302,889 | 959,471 | 138,815,352 |
| 2 | workspace | 67,108,865 | 7,147 | 1,022 | 968 | 68,285,072 |
| 3 | workspace | 67,108,866 | 44,785 | 4,700 | 4,517 | 68,421,032 |
| 4 | workspace | 67,108,866 | 13,850 | 4,867 | 718 | 68,519,912 |
| 5 | workspace | 68,157,442 | 1,056,519 | 1,052,185 | 2,483 | 69,801,232 |
| 6 | workspace | 68,157,441 | 4,529 | 901 | 901 | 70,907,512 |

#### M08

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 33,542,144 | 33,648,165 | 22,262,076 | 547,348 | 40,724,560 |
| 2 | workspace | 33,542,144 | 4,525,892 | 326,502 | 73,592 | 23,465,880 |
| 3 | workspace | 33,542,144 | 4,528,636 | 167,296 | 81,384 | 24,100,360 |
| 4 | workspace | 33,542,144 | 4,531,528 | 173,343 | 84,529 | 24,870,800 |
| 5 | workspace | 33,542,144 | 4,534,380 | 170,887 | 82,481 | 24,235,232 |
| 6 | workspace | 33,542,144 | 4,537,192 | 174,143 | 85,427 | 24,868,680 |
| 7 | workspace | 33,542,144 | 4,540,044 | 180,877 | 89,685 | 25,233,920 |
| 8 | workspace | 33,542,144 | 4,542,416 | 187,391 | 92,746 | 25,595,112 |
| 9 | workspace | 33,542,144 | 4,544,948 | 180,590 | 86,616 | 25,968,520 |
| 10 | workspace | 33,542,144 | 4,547,360 | 327,218 | 126,079 | 26,469,768 |
| 11 | workspace | 33,542,144 | 4,550,132 | 195,392 | 92,831 | 26,871,200 |
| 12 | workspace | 33,542,144 | 33,649,264 | 1,708,624 | 60,793 | 31,027,200 |

## Observations

- M03 route pre-check: file Σ new_stored_bytes = 708,360 B vs workspace = 708,311 B (diff 0.01%); selected `file` route for M03, M04, M05.
- M04 ran on `workspace` route (POSIX write temp + `os.replace`) because 2.0 `file.apply` `mv` refuses `Exists` on an existing destination.
- M03 (file): Raw 89.50 MB → Stored 2.54 MB (35.28×).
- M04 (workspace): Raw 89.50 MB → Stored 1.28 MB (69.95×).
- M05 (file): Raw 89.50 MB → Stored 3.99 MB (22.42×).
- M06 (64 MiB random, 5 edits): per-edit `new_stored_bytes` = [1022, 4700, 4867, 1052185, 901] B; total Stored 68.96 MB (5.87×).
- M08 (SQLite DB): avg 1%-update Commit `new_stored_bytes` = 208,364 B; `VACUUM` Commit = 1,708,624 B.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Machine: native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)); nothing timed; Store `dedupe` field unused.
- M03 route pre-check: file Σ new_stored_bytes = 708,360 B vs workspace = 708,311 B (diff 0.01%); selected `file` route for M03, M04, M05.
- M04 ran on `workspace` route (POSIX write temp + `os.replace`) because 2.0 `file.apply` `mv` refuses `Exists` on an existing destination.
- Persistence & comparison context: SQLite `normal` profile (`WAL`, `synchronous=NORMAL`), `Durable: NOT_RUN` (disabled by owner until explicit reauthorization), `n=1` per row; part of the 3-arm macOS native NFS comparison (`upstream` `068bba1d61` vs 4-PR `47cbcf6c45` vs archived 14-PR `00e4ede46e`) summarized in [layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423).

## Cleanup

COMPLETE
