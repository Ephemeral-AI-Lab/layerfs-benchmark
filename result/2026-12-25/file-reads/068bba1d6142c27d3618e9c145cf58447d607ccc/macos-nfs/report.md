# file-reads — 2026-12-25

**10 of 10 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, upstream main, layerfs-project#423), not the Linux reference host.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row. Each time is one CLI call, start to exit, every page of it for list calls.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-store-calls` / `file-reads`, spec [layerfs-project#222](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/222) |
| LayerFS | `068bba1d6142c27d3618e9c145cf58447d607ccc`; CLI `7f967a00fd08b64c44160d1e19f1d7f8eddca29a1c1b82bf40865014f00860ab`, daemon `ec271a67e0cc2a4ae7625db8948241e4ba1d743b15dc4ed0b5a503fb6bafc63f`; `release` build; `Ephemeral-AI-Lab/layerfs` `main` ([layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423)) |
| Store | SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) (native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`))) |
| Host load | 1-minute load average 3.77 → 4.33 |
| Free disk | host 97.6 GB → 96.5 GB |
| Wall time | 47.2 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `3b067b9` (`mac/native-runner` native macOS harness); `python3 fs-store-calls/file-reads/src/run.py --env env-upstream.json` |

## Results

| Case | Call | Size | Call ms | Pages |
| --- | --- | --- | ---: | ---: |
| FR1 | `file read s/p lane /d000/f001.py` | 10k | 8.7 | 1 |
| FR2 | `file read s/p lane /big.txt` | 10k | 10.5 | 1 |
| FR3 | `file stat s/p lane /d000/f001.py` | 10k | 7.2 | 1 |
| FR4 | `file list s/p lane /d000` | 10k | 7.3 | 1 |
| FR5 | `file glob s/p lane '**/*'` | 1k | 73.5 | 11 |
| FR5 | `file glob s/p lane '**/*'` | 10k | 674.5 | 102 |
| FR5 | `file glob s/p lane '**/*'` | 100k | 6830.3 | 1010 |
| FR6 | `file grep s/p lane <word>` | 1k | 37.4 | 1 |
| FR6 | `file grep s/p lane <word>` | 10k | 522.2 | 4 |
| FR6 | `file grep s/p lane <word>` | 100k | 3319.0 | 40 |

### By size

A time grows with size only when the largest is more than 2× the smallest **and** more than 5 ms slower.

| Case | 1k | 10k | 100k | Grows with size? | Expected |
| --- | ---: | ---: | ---: | --- | --- |
| FR5 | 73.5 | 674.5 | 6830.3 | yes | grows with tree size |
| FR6 | 37.4 | 522.2 | 3319.0 | yes | grows with tree size |

### Pairs

| Pair | First | Second | Ratio | What it shows |
| --- | ---: | ---: | ---: | --- |
| FR1 / FR2 | 8.7 | 10.5 | 0.82× | a window of a 100 MiB file against a small file |

## Observations

- FR2 (`big.txt` 2,000-line window) 10.5 ms vs FR1 (small file) 8.7 ms.
- FR5 across 1k/10k/100k: 73.5 / 674.5 / 6830.3 ms (grows: yes).
- FR6 across 1k/10k/100k: 37.4 / 522.2 / 3319.0 ms (grows: yes).

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Machine: native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)); Store: SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)); all times are diagnostics with uncontrolled caches (INELIGIBLE).
- 100k rows declare up to 300 s Store preparation budget before timed calls.
- Persistence & comparison context: SQLite `normal` profile (`WAL`, `synchronous=NORMAL`), `Durable: NOT_RUN` (disabled by owner until explicit reauthorization), `n=1` per row; part of the 3-arm macOS native NFS comparison (`upstream` `068bba1d61` vs 4-PR `47cbcf6c45` vs archived 14-PR `00e4ede46e`) summarized in [layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423).

## Cleanup

COMPLETE
