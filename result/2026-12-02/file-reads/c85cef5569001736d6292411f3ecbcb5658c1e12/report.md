# file-reads — 2026-12-02

**8 of 10 rows ran; 2 failed; all times are diagnostics.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row. Each time is one CLI call, start to exit, every page of it for list calls.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-store-calls` / `file-reads`, spec [layerfs-project#222](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/222) |
| LayerFS | `c85cef5569001736d6292411f3ecbcb5658c1e12`; CLI `62eac40ac565d84e`; daemon `34e8369c2a7d6922`; bundle `434511dc9bcdead2`; `release` build |
| Store | SQLite, `normal` profile, on the `docker` machine (x86_64 WSL2) |
| Host load | 1-minute load average 1.05 → 0.99 |
| Free disk | host 1011.9 GB → 1010.6 GB; Docker 942.4 GiB → 941.2 GiB |
| Runner | `shared/` at `8087786`; `python3 fs-store-calls/file-reads/src/run.py --env /bench/campaign-2026-12-02/env.json` |

## Results

| Case | Call | Size | Call ms | Pages |
| --- | --- | --- | ---: | ---: |
| FR1 | `file read s/p lane /d000/f001.py` | 10k | 7.6 | 1 |
| FR2 | `file read s/p lane /big.txt` | 10k | 9.9 | 1 |
| FR3 | `file stat s/p lane /d000/f001.py` | 10k | 7.6 | 1 |
| FR4 | `file list s/p lane /d000` | 10k | 6.4 | 1 |
| FR5 | `file glob s/p lane '**/*'` | 1k | 56.5 | 11 |
| FR5 | `file glob s/p lane '**/*'` | 10k | 1653.3 | 102 |
| FR5 | `file glob s/p lane '**/*'` | 100k | failed | — |
| FR6 | `file grep s/p lane <word>` | 1k | 26.7 | 1 |
| FR6 | `file grep s/p lane <word>` | 10k | 1237.8 | 4 |
| FR6 | `file grep s/p lane <word>` | 100k | failed | — |

### By size

A time grows with size only when the largest is more than 2× the smallest **and** more than 5 ms slower.

| Case | 1k | 10k | 100k | Grows with size? | Expected |
| --- | ---: | ---: | ---: | --- | --- |
| FR5 | 56.5 | 1653.3 | — | yes | grows with tree size |
| FR6 | 26.7 | 1237.8 | — | yes | grows with tree size |

### Pairs

| Pair | First | Second | Ratio | What it shows |
| --- | ---: | ---: | ---: | --- |
| FR1 / FR2 | 7.6 | 9.9 | 0.77× | a window of a 100 MiB file against a small file |

## Observations

- FR2 (`big.txt` 2,000-line window) 9.9 ms vs FR1 (small file) 7.6 ms.
- FR5 across 1k/10k/100k: 56.5 / 1653.3 / — ms (grows: yes).
- FR6 across 1k/10k/100k: 26.7 / 1237.8 / — ms (grows: yes).

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| FR5 | 100k | failed: exit -1 | timeout after 0.0530073s |
| FR6 | 100k | failed: exit -1 | timeout after 0.633253s |

## Limitations

- Run on local x86_64 WSL2 against SQLite Store on built-in `docker` machine; all times are diagnostics with uncontrolled caches (INELIGIBLE).
- 100k rows declare up to 300 s host Store preparation budget before `store move s docker`.

## Cleanup

INCOMPLETE:
- FR5/100k: store `sfilerfr5100k971a70a2` ({"error":"InUse","message":"Store /layerfs/data/store/sfilerfr5100k971a70a2/store.sqlite is active in this process","state":"active"})
- FR6/100k: store `sfilerfr6100k32582f3f` ({"error":"InUse","message":"Store /layerfs/data/store/sfilerfr6100k32582f3f/store.sqlite is active in this process","state":"active"})
