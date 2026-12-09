# file-reads — 2026-12-10

**10 of 10 rows ran; none failed; all times are diagnostics; macOS host (Apple M3 Max, Docker Desktop), not the reference machine.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row. Each time is one CLI call, start to exit, every page of it for list calls.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-store-calls` / `file-reads`, spec [layerfs-project#222](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/222) |
| LayerFS | `8c23ee95ffc8d0e1c4387d0da8af2a9364809939`; CLI `468b9865ec6e6cf88ecb479c4b0ea54a87eb24fc2b7d33d943e3665000cd5dc4`; daemon `8fad38496c918150c6492fc6022b9962ca532c0d8c420a4eb65c39082301654f`; bundle `4a8b807406468ce03fc760084f21653ea6877754791b66ae553abf55e1201f3d`; `release` build |
| Store | SQLite, `normal` profile, on the `docker` machine (built-in `docker` in Docker Desktop 29.5.2 on an Apple M3 Max Mac (arm64 Linux VM, 14 CPUs / 11.7 GiB, shared with other running containers; the CLI runs on macOS 26.4.1)) |
| Host load | 1-minute load average 7.55 → 5.76 |
| Free disk | host 216.7 GB → 215.6 GB; Docker 201.8 GiB → 200.8 GiB |
| Wall time | 75.4 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `10b1226`; `python3 fs-store-calls/file-reads/src/run.py --env env.json` |

## Results

| Case | Call | Size | Call ms | Pages |
| --- | --- | --- | ---: | ---: |
| FR1 | `file read s/p lane /d000/f001.py` | 10k | 20.1 | 1 |
| FR2 | `file read s/p lane /big.txt` | 10k | 23.1 | 1 |
| FR3 | `file stat s/p lane /d000/f001.py` | 10k | 20.3 | 1 |
| FR4 | `file list s/p lane /d000` | 10k | 17.7 | 1 |
| FR5 | `file glob s/p lane '**/*'` | 1k | 156.3 | 11 |
| FR5 | `file glob s/p lane '**/*'` | 10k | 1411.7 | 102 |
| FR5 | `file glob s/p lane '**/*'` | 100k | 14364.3 | 1010 |
| FR6 | `file grep s/p lane <word>` | 1k | 61.4 | 1 |
| FR6 | `file grep s/p lane <word>` | 10k | 752.7 | 4 |
| FR6 | `file grep s/p lane <word>` | 100k | 4732.3 | 40 |

### By size

A time grows with size only when the largest is more than 2× the smallest **and** more than 5 ms slower.

| Case | 1k | 10k | 100k | Grows with size? | Expected |
| --- | ---: | ---: | ---: | --- | --- |
| FR5 | 156.3 | 1411.7 | 14364.3 | yes | grows with tree size |
| FR6 | 61.4 | 752.7 | 4732.3 | yes | grows with tree size |

### Pairs

| Pair | First | Second | Ratio | What it shows |
| --- | ---: | ---: | ---: | --- |
| FR1 / FR2 | 20.1 | 23.1 | 0.87× | a window of a 100 MiB file against a small file |

## Observations

- FR2 (`big.txt` 2,000-line window) 23.1 ms vs FR1 (small file) 20.1 ms.
- FR5 across 1k/10k/100k: 156.3 / 1411.7 / 14364.3 ms (grows: yes).
- FR6 across 1k/10k/100k: 61.4 / 752.7 / 4732.3 ms (grows: yes).
- Host: the CLI runs on macOS and the `docker` machine in Docker Desktop's Linux VM on an Apple M3 Max, which other containers shared during the run (load above). The 2026-12-02 and 2026-12-03 reports ran on x86_64 WSL2 with 24 CPUs at load about 1. Compare these times with other runs on this Mac, not with that host.
- Per-call cost on this host: each timed CLI call carries about 9 ms the Linux host did not: about 7 ms to start `layerfs` on macOS (`/usr/bin/true` takes 3 ms) and 1.5–2.5 ms to connect through Docker Desktop's forwarded port, measured with `LAYERFS_TRACE` at this build. Calls that take a few ms on Linux (Commit, Unmount, one-page reads) are 2–5× the reference for this reason alone.
- One-page calls are 4–13 ms slower than the 2026-12-02 SQLite report (`c85cef55`), the per-call cost. Multi-page reads are faster: `file glob` at 10k 2.10 → 1.41 s (102 pages), `file grep` at 10k 1.93 → 0.75 s.
- FR5 and FR6 at 100k, which failed in the reference run, now run (14.4 s across 1,010 pages; 4.7 s).

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Machine: built-in `docker` in Docker Desktop 29.5.2 on an Apple M3 Max Mac (arm64 Linux VM, 14 CPUs / 11.7 GiB, shared with other running containers; the CLI runs on macOS 26.4.1); Store: SQLite, `normal` profile, on the `docker` machine; all times are diagnostics with uncontrolled caches (INELIGIBLE).
- 100k rows declare up to 300 s Store preparation budget before timed calls.
- Host: macOS on Apple silicon with Docker Desktop, not the x86_64 WSL2 reference host; load average 4.0–10.3 during the run from other containers. Comparisons with the 2026-12-02/03 reports are whole-call figures across two hosts, not a same-machine comparison.

## Cleanup

COMPLETE
