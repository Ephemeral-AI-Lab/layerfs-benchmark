# deltas — 2026-12-03

**5 of 5 rows ran; none failed.**

Nothing is timed. Bytes come from `pg_database_size` (Store `size`), `store get --with stats`, and `commit list --detail`; the Store's own `dedupe` field is not used.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-storage` / `deltas`, spec [layerfs-project#221](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/221) |
| LayerFS | `c85cef5569001736d6292411f3ecbcb5658c1e12`; CLI `62eac40ac565d84e474cf75abf7a3553feeaa634caae9a556f3783b654bcf256`; daemon `34e8369c2a7d6922dd2bdd76e55a633a2a1a54329f6563faab7098943e61f15a`; bundle `434511dc9bcdead28e96a379042e447c937ee24e36d09ae098894528f5117897`; `release` build |
| Image | `layerfs-bench:v2`, Id `sha256:aac5da5477513dc5fcb8ef45d2b364d8e694cc709c541732627f3d83986854e7`, recipe at `8087786`; `bin/fio` `5ce1f84164580e8e1a46cb04d2e0578191d882694a0338a46d06ead5ea36e205`; `bin/mdtest` `12373d6ef02e40d6400ccec9ee6b4014c20446aee483120359096dd3593178b5c`; `PACKAGES` 603 pkgs; `S1_BYTES` 501,697,419 B |
| Machine | built-in `docker` on `x86_64` WSL2, 24 CPUs / 19 GiB host (unthrottled; #218 reference is 8 CPUs / 8 GB) |
| Store | PostgreSQL 17.12 (`postgres:17.12`, `sha256:97fb53376be3e4fb1a8a61421daa69dcc3bf2fa39bda3259f5245f9a455af1a9`), `synchronous_commit=local`, server in Docker on `127.0.0.1:54329` (`--cpus 4`, `--memory 4g`) |
| Host load | 1-minute load average 0.96 → 1.45 |
| Free disk | host 1009.3 GB → 1009.3 GB; Docker 940.0 GiB → 940.0 GiB |
| Wall time | 68.0 s for the whole suite: every row's preparation, timed calls and cleanup (batch timer) |
| Runner | `shared/` at `b92beeb`; `python3 fs-storage/deltas/src/run.py --env /bench/campaign-2026-12-02/env.json --store postgresql` |

## Headline

| Case | Route | Commits | Raw MB | Stored MB | Raw ÷ stored | Dedup × | Compression × | Whole-file unique B |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| M03 | file | 21 | 89.50 | 1.60 | 56.03× | 1.00× | 126.98× | 89,503,278 |
| M04 | workspace | 21 | 89.50 | 1.77 | 50.58× | 1.00× | 125.29× | 89,503,278 |
| M05 | file | 21 | 89.50 | 2.28 | 39.30× | 1.00× | 94.38× | 89,503,278 |
| M06 | workspace | 6 | 404.75 | 71.94 | 5.63× | 5.91× | 1.00× | 404,750,336 |
| M08 | workspace | 12 | 402.51 | 28.38 | 14.18× | 3.73× | 4.30× | 402,505,728 |

- Raw = Σ Commit `size`. Stored = final Store `size` − empty-Store `size` (PostgreSQL `pg_database_size`).
- Dedup = Raw ÷ Σ `new_canonical_bytes`. Compression = Σ `new_canonical_bytes` ÷ Σ `new_stored_bytes`.
- Whole-file unique = what an overlayfs or Docker-layer copy-up would store.

### Per Commit

#### M03

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 4,236,336 | 4,249,002 | 165,039 | 941,898 | 9,615,027 |
| 2 | file | 4,238,852 | 4,249,674 | 18,279 | 753 | 9,729,715 |
| 3 | file | 4,241,340 | 4,252,162 | 17,909 | 787 | 9,754,291 |
| 4 | file | 4,243,836 | 4,254,658 | 18,000 | 758 | 9,803,443 |
| 5 | file | 4,246,292 | 4,257,114 | 17,735 | 818 | 9,844,403 |
| 6 | file | 4,248,720 | 4,259,542 | 17,809 | 752 | 9,877,171 |
| 7 | file | 4,251,116 | 4,261,938 | 17,640 | 822 | 9,942,707 |
| 8 | file | 4,253,476 | 4,264,298 | 40,777 | 778 | 10,008,243 |
| 9 | file | 4,255,836 | 4,266,658 | 29,062 | 824 | 10,057,395 |
| 10 | file | 4,258,208 | 4,269,030 | 44,192 | 755 | 10,163,891 |
| 11 | file | 4,261,157 | 4,271,979 | 35,044 | 801 | 10,213,043 |
| 12 | file | 4,264,059 | 4,274,881 | 34,564 | 774 | 10,270,387 |
| 13 | file | 4,266,982 | 4,277,804 | 26,534 | 803 | 10,303,155 |
| 14 | file | 4,269,889 | 4,280,711 | 20,603 | 815 | 10,360,499 |
| 15 | file | 4,272,716 | 4,283,538 | 24,596 | 775 | 10,401,459 |
| 16 | file | 4,275,559 | 4,286,381 | 46,721 | 817 | 10,466,995 |
| 17 | file | 4,278,325 | 4,289,147 | 28,587 | 774 | 10,524,339 |
| 18 | file | 4,281,105 | 4,291,927 | 34,406 | 813 | 10,573,491 |
| 19 | file | 4,283,818 | 4,294,640 | 18,301 | 764 | 10,614,451 |
| 20 | file | 4,286,496 | 4,297,318 | 30,272 | 796 | 10,671,795 |
| 21 | file | 4,289,160 | 4,299,982 | 20,584 | 824 | 10,712,755 |

#### M04

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 4,236,336 | 4,249,002 | 166,990 | 931,754 | 9,606,835 |
| 2 | workspace | 4,238,852 | 4,251,518 | 18,550 | 1,024 | 9,729,715 |
| 3 | workspace | 4,241,340 | 4,254,006 | 18,200 | 1,078 | 9,762,483 |
| 4 | workspace | 4,243,836 | 4,256,502 | 18,371 | 1,129 | 9,811,635 |
| 5 | workspace | 4,246,292 | 4,258,958 | 18,073 | 1,156 | 9,860,787 |
| 6 | workspace | 4,248,720 | 4,261,386 | 18,194 | 1,137 | 9,934,515 |
| 7 | workspace | 4,251,116 | 4,263,782 | 17,967 | 1,149 | 9,975,475 |
| 8 | workspace | 4,253,476 | 4,266,142 | 47,605 | 1,169 | 10,081,971 |
| 9 | workspace | 4,255,836 | 4,268,502 | 27,986 | 1,177 | 10,139,315 |
| 10 | workspace | 4,258,208 | 4,270,874 | 39,204 | 1,201 | 10,237,619 |
| 11 | workspace | 4,261,157 | 4,273,823 | 34,186 | 1,156 | 10,294,963 |
| 12 | workspace | 4,264,059 | 4,276,725 | 37,439 | 1,185 | 10,360,499 |
| 13 | workspace | 4,266,982 | 4,279,648 | 29,257 | 1,165 | 10,409,651 |
| 14 | workspace | 4,269,889 | 4,282,555 | 20,272 | 1,188 | 10,450,611 |
| 15 | workspace | 4,272,716 | 4,285,382 | 24,393 | 1,151 | 10,499,763 |
| 16 | workspace | 4,275,559 | 4,288,225 | 44,703 | 1,187 | 10,581,683 |
| 17 | workspace | 4,278,325 | 4,290,991 | 28,835 | 1,137 | 10,647,219 |
| 18 | workspace | 4,281,105 | 4,293,771 | 35,477 | 1,189 | 10,712,755 |
| 19 | workspace | 4,283,818 | 4,296,484 | 18,714 | 1,177 | 10,761,907 |
| 20 | workspace | 4,286,496 | 4,299,162 | 31,601 | 1,144 | 10,835,635 |
| 21 | workspace | 4,289,160 | 4,301,826 | 20,498 | 1,178 | 10,884,787 |

#### M05

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 4,236,336 | 4,249,002 | 164,662 | 942,278 | 9,615,027 |
| 2 | file | 4,238,852 | 4,251,818 | 98,019 | 1,037 | 9,852,595 |
| 3 | file | 4,241,340 | 4,254,306 | 25,161 | 1,145 | 9,901,747 |
| 4 | file | 4,243,836 | 4,256,802 | 25,627 | 1,132 | 9,975,475 |
| 5 | file | 4,246,292 | 4,259,258 | 25,752 | 1,216 | 10,090,163 |
| 6 | file | 4,248,720 | 4,261,686 | 26,186 | 1,136 | 10,139,315 |
| 7 | file | 4,251,116 | 4,264,082 | 26,263 | 1,205 | 10,237,619 |
| 8 | file | 4,253,476 | 4,266,442 | 26,404 | 1,147 | 10,294,963 |
| 9 | file | 4,255,836 | 4,268,802 | 54,699 | 1,197 | 10,409,651 |
| 10 | file | 4,258,208 | 4,271,174 | 37,083 | 1,181 | 10,483,379 |
| 11 | file | 4,261,157 | 4,274,223 | 45,407 | 1,170 | 10,565,299 |
| 12 | file | 4,264,059 | 4,277,125 | 47,801 | 1,187 | 10,663,603 |
| 13 | file | 4,266,982 | 4,280,048 | 39,553 | 1,173 | 10,729,139 |
| 14 | file | 4,269,889 | 4,282,955 | 34,789 | 1,199 | 10,811,059 |
| 15 | file | 4,272,716 | 4,285,782 | 30,556 | 1,166 | 10,868,403 |
| 16 | file | 4,275,559 | 4,288,625 | 47,078 | 1,205 | 10,966,707 |
| 17 | file | 4,278,325 | 4,291,391 | 41,146 | 1,161 | 11,065,011 |
| 18 | file | 4,281,105 | 4,294,171 | 52,841 | 1,213 | 11,171,507 |
| 19 | file | 4,283,818 | 4,296,884 | 30,648 | 1,188 | 11,237,043 |
| 20 | file | 4,286,496 | 4,299,562 | 37,327 | 1,166 | 11,327,155 |
| 21 | file | 4,289,160 | 4,302,226 | 34,214 | 1,197 | 11,392,691 |

#### M06

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 67,108,864 | 67,323,103 | 67,302,889 | 4,211,695 | 79,902,387 |
| 2 | workspace | 67,108,865 | 7,147 | 1,022 | 968 | 79,959,731 |
| 3 | workspace | 67,108,866 | 44,785 | 4,702 | 4,519 | 79,959,731 |
| 4 | workspace | 67,108,866 | 13,850 | 4,856 | 707 | 79,967,923 |
| 5 | workspace | 68,157,442 | 1,056,519 | 1,052,185 | 2,483 | 81,057,459 |
| 6 | workspace | 68,157,441 | 4,529 | 883 | 883 | 81,057,459 |

#### M08

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | init | 33,542,144 | 33,648,165 | 22,252,828 | 2,080,279 | 32,782,003 |
| 2 | workspace | 33,542,144 | 4,525,892 | 326,496 | 73,590 | 33,314,483 |
| 3 | workspace | 33,542,144 | 4,528,636 | 167,302 | 81,390 | 33,633,971 |
| 4 | workspace | 33,542,144 | 4,531,528 | 173,396 | 84,582 | 33,961,651 |
| 5 | workspace | 33,542,144 | 4,534,380 | 170,914 | 82,508 | 34,281,139 |
| 6 | workspace | 33,542,144 | 4,537,192 | 174,131 | 85,415 | 34,625,203 |
| 7 | workspace | 33,542,144 | 4,540,044 | 180,885 | 89,693 | 35,018,419 |
| 8 | workspace | 33,542,144 | 4,542,416 | 187,371 | 92,726 | 35,370,675 |
| 9 | workspace | 33,542,144 | 4,544,948 | 180,562 | 86,588 | 35,722,931 |
| 10 | workspace | 33,542,144 | 4,547,360 | 327,211 | 126,076 | 36,214,451 |
| 11 | workspace | 33,542,144 | 4,550,132 | 195,388 | 92,827 | 36,542,131 |
| 12 | workspace | 33,542,144 | 28,774,381 | 749,583 | 59,950 | 37,492,403 |

## Observations

- M03 route pre-check: file Σ new_stored_bytes = 708,267 B vs workspace = 710,004 B (diff 0.24%); selected `file` route for M03, M04, M05.
- M04 ran on `workspace` route (POSIX write temp + `os.replace`) because 2.0 `file.apply` `mv` refuses `Exists` on an existing destination.
- M03 (file): Raw 89.50 MB → Stored 1.60 MB (56.03×).
- M04 (workspace): Raw 89.50 MB → Stored 1.77 MB (50.58×).
- M05 (file): Raw 89.50 MB → Stored 2.28 MB (39.30×).
- M06 (64 MiB random, 5 edits): per-edit `new_stored_bytes` = [1022, 4702, 4856, 1052185, 883] B; total Stored 71.94 MB (5.63×).
- M08 (SQLite DB): avg 1%-update Commit `new_stored_bytes` = 208,366 B; `VACUUM` Commit = 749,583 B.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Machine: built-in `docker` on `x86_64` WSL2, 24 CPUs / 19 GiB host (unthrottled; #218 reference is 8 CPUs / 8 GB); nothing timed; Store `dedupe` field unused.
- M03 route pre-check: file Σ new_stored_bytes = 708,267 B vs workspace = 710,004 B (diff 0.24%); selected `file` route for M03, M04, M05.
- M04 ran on `workspace` route (POSIX write temp + `os.replace`) because 2.0 `file.apply` `mv` refuses `Exists` on an existing destination.
- PostgreSQL Store uses `synchronous_commit=local`: each Commit waits for the server's disk sync, whereas a SQLite `normal` Commit does not.
- Store bytes are PostgreSQL database pages (`pg_database_size`) against a SQLite file: compare them as a direction only.

## Cleanup

COMPLETE
