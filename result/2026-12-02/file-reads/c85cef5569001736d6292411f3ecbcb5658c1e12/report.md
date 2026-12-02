# file-reads — 2026-12-02

**8 of 10 rows ran; 2 failed; all times are diagnostics.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row. Each time is one CLI call, start to exit, every page of it for list calls.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-store-calls` / `file-reads`, spec [layerfs-project#222](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/222) |
| LayerFS | `c85cef5569001736d6292411f3ecbcb5658c1e12`; CLI `62eac40ac565d84e474cf75abf7a3553feeaa634caae9a556f3783b654bcf256`; daemon `34e8369c2a7d6922dd2bdd76e55a633a2a1a54329f6563faab7098943e61f15a`; bundle `434511dc9bcdead28e96a379042e447c937ee24e36d09ae098894528f5117897`; `release` build |
| Store | SQLite, `normal` profile, on the `docker` machine (built-in `docker` on `x86_64` WSL2, 24 CPUs / 19 GiB host (unthrottled; #218 reference is 8 CPUs / 8 GB)) |
| Host load | 1-minute load average 1.64 → 1.35 |
| Free disk | host 1010.8 GB → 1010.8 GB; Docker 941.3 GiB → 941.3 GiB |
| Runner | `shared/` at `cbce6dc`; `python3 fs-store-calls/file-reads/src/run.py --env /bench/campaign-2026-12-02/env.json` |

## Results

| Case | Call | Size | Call ms | Pages |
| --- | --- | --- | ---: | ---: |
| FR1 | `file read s/p lane /d000/f001.py` | 10k | 15.9 | 1 |
| FR2 | `file read s/p lane /big.txt` | 10k | 12.5 | 1 |
| FR3 | `file stat s/p lane /d000/f001.py` | 10k | 7.4 | 1 |
| FR4 | `file list s/p lane /d000` | 10k | 11.3 | 1 |
| FR5 | `file glob s/p lane '**/*'` | 1k | 81.0 | 11 |
| FR5 | `file glob s/p lane '**/*'` | 10k | 2100.0 | 102 |
| FR5 | `file glob s/p lane '**/*'` | 100k | failed | — |
| FR6 | `file grep s/p lane <word>` | 1k | 36.1 | 1 |
| FR6 | `file grep s/p lane <word>` | 10k | 1929.8 | 4 |
| FR6 | `file grep s/p lane <word>` | 100k | failed | — |

### By size

A time grows with size only when the largest is more than 2× the smallest **and** more than 5 ms slower.

| Case | 1k | 10k | 100k | Grows with size? | Expected |
| --- | ---: | ---: | ---: | --- | --- |
| FR5 | 81.0 | 2100.0 | — | yes | grows with tree size |
| FR6 | 36.1 | 1929.8 | — | yes | grows with tree size |

### Pairs

| Pair | First | Second | Ratio | What it shows |
| --- | ---: | ---: | ---: | --- |
| FR1 / FR2 | 15.9 | 12.5 | 1.27× | a window of a 100 MiB file against a small file |

## Observations

- FR2 (`big.txt` 2,000-line window) 12.5 ms vs FR1 (small file) 15.9 ms.
- FR5 across 1k/10k/100k: 81.0 / 2100.0 / — ms (grows: yes).
- FR6 across 1k/10k/100k: 36.1 / 1929.8 / — ms (grows: yes).

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| FR5 | 100k | failed: exit -1 | timeout after 15s across 288 page(s) |
| FR6 | 100k | failed: exit -1 | timeout after 15s across 18 page(s) |

## Limitations

- Run on local x86_64 WSL2 against SQLite Store on built-in `docker` machine; all times are diagnostics with uncontrolled caches (INELIGIBLE).
- 100k rows declare up to 300 s host Store preparation budget before `store move s docker`.

## Cleanup

COMPLETE
