# file-reads — 2026-12-03

**7 of 10 rows ran; 3 failed; all times are diagnostics.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row. Each time is one CLI call, start to exit, every page of it for list calls.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-store-calls` / `file-reads`, spec [layerfs-project#222](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/222) |
| LayerFS | `c85cef5569001736d6292411f3ecbcb5658c1e12`; CLI `62eac40ac565d84e474cf75abf7a3553feeaa634caae9a556f3783b654bcf256`; daemon `34e8369c2a7d6922dd2bdd76e55a633a2a1a54329f6563faab7098943e61f15a`; bundle `434511dc9bcdead28e96a379042e447c937ee24e36d09ae098894528f5117897`; `release` build |
| Store | PostgreSQL 17.12 (`postgres:17.12`, `sha256:97fb53376be3e4fb1a8a61421daa69dcc3bf2fa39bda3259f5245f9a455af1a9`), `synchronous_commit=local`, server in Docker on `127.0.0.1:54329` (`--cpus 4`, `--memory 4g`) |
| Host load | 1-minute load average 1.07 → 0.96 |
| Free disk | host 1009.5 GB → 1009.4 GB; Docker 940.2 GiB → 940.1 GiB |
| Wall time | 102.0 s for the whole suite: every row's preparation, timed calls and cleanup (batch timer) |
| Runner | `shared/` at `b92beeb`; `python3 fs-store-calls/file-reads/src/run.py --env /bench/campaign-2026-12-02/env.json --store postgresql` |

## Results

| Case | Call | Size | Call ms | Pages |
| --- | --- | --- | ---: | ---: |
| FR1 | `file read s/p lane /d000/f001.py` | 10k | 25.4 | 1 |
| FR2 | `file read s/p lane /big.txt` | 10k | 45.1 | 1 |
| FR3 | `file stat s/p lane /d000/f001.py` | 10k | 25.4 | 1 |
| FR4 | `file list s/p lane /d000` | 10k | 26.4 | 1 |
| FR5 | `file glob s/p lane '**/*'` | 1k | 1031.5 | 11 |
| FR5 | `file glob s/p lane '**/*'` | 10k | failed | — |
| FR5 | `file glob s/p lane '**/*'` | 100k | failed | — |
| FR6 | `file grep s/p lane <word>` | 1k | 117.6 | 1 |
| FR6 | `file grep s/p lane <word>` | 10k | 2924.4 | 4 |
| FR6 | `file grep s/p lane <word>` | 100k | failed | — |

### By size

A time grows with size only when the largest is more than 2× the smallest **and** more than 5 ms slower.

| Case | 1k | 10k | 100k | Grows with size? | Expected |
| --- | ---: | ---: | ---: | --- | --- |
| FR6 | 117.6 | 2924.4 | — | yes | grows with tree size |

### Pairs

| Pair | First | Second | Ratio | What it shows |
| --- | ---: | ---: | ---: | --- |
| FR1 / FR2 | 25.4 | 45.1 | 0.56× | a window of a 100 MiB file against a small file |

## Observations

- FR2 (`big.txt` 2,000-line window) 45.1 ms vs FR1 (small file) 25.4 ms.
- FR5 across 1k/10k/100k: 1031.5 / — / — ms (grows: no).
- FR6 across 1k/10k/100k: 117.6 / 2924.4 / — ms (grows: yes).

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| FR5 | 10k | failed: exit -1 | timeout after 15s across 89 page(s) |
| FR5 | 100k | failed: exit -1 | timeout after 15s across 85 page(s) |
| FR6 | 100k | failed: exit -1 | timeout after 15s across 13 page(s) |

## Limitations

- Machine: built-in `docker` on `x86_64` WSL2, 24 CPUs / 19 GiB host (unthrottled; #218 reference is 8 CPUs / 8 GB); Store: PostgreSQL 17.12 (`postgres:17.12`, `sha256:97fb53376be3e4fb1a8a61421daa69dcc3bf2fa39bda3259f5245f9a455af1a9`), `synchronous_commit=local`, server in Docker on `127.0.0.1:54329` (`--cpus 4`, `--memory 4g`); all times are diagnostics with uncontrolled caches (INELIGIBLE).
- 100k rows declare up to 300 s Store preparation budget before timed calls.
- PostgreSQL Store uses `synchronous_commit=local`: each Commit waits for the server's disk sync, whereas a SQLite `normal` Commit does not.
- Direct Store calls (`fs-store-calls`) run in the CLI's own process against the PostgreSQL server; on SQLite they go through the `docker` machine's worker. Those tables compare different routes.

## Cleanup

COMPLETE
