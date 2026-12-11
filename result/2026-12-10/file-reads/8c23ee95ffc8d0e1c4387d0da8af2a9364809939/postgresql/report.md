# file-reads — 2026-12-10

**9 of 10 rows ran; 1 failed; all times are diagnostics; macOS host (Apple M3 Max, Docker Desktop), not the reference machine.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row. Each time is one CLI call, start to exit, every page of it for list calls.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-store-calls` / `file-reads`, spec [layerfs-project#222](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/222) |
| LayerFS | `8c23ee95ffc8d0e1c4387d0da8af2a9364809939`; CLI `468b9865ec6e6cf88ecb479c4b0ea54a87eb24fc2b7d33d943e3665000cd5dc4`; daemon `8fad38496c918150c6492fc6022b9962ca532c0d8c420a4eb65c39082301654f`; bundle `4a8b807406468ce03fc760084f21653ea6877754791b66ae553abf55e1201f3d`; `release` build |
| Store | PostgreSQL 17.11 (`postgres:17`, `sha256:ff87138949ad9a46f32ff23bd6852b52ce024a13dffe9b4087be98292cdd3b4f`), `synchronous_commit=local`, server in Docker on port `54329`, reached at the Mac's LAN address from macOS and the `docker` machine (`--cpus 4`, `--memory 4g`) |
| Host load | 1-minute load average 7.61 → 10.30 |
| Free disk | host 215.1 GB → 215.0 GB; Docker 200.4 GiB → 200.2 GiB |
| Wall time | 76.0 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `10b1226`; `python3 fs-store-calls/file-reads/src/run.py --env env.json --store postgresql` |

## Results

| Case | Call | Size | Call ms | Pages |
| --- | --- | --- | ---: | ---: |
| FR1 | `file read s/p lane /d000/f001.py` | 10k | 38.6 | 1 |
| FR2 | `file read s/p lane /big.txt` | 10k | 38.7 | 1 |
| FR3 | `file stat s/p lane /d000/f001.py` | 10k | 38.4 | 1 |
| FR4 | `file list s/p lane /d000` | 10k | 33.6 | 1 |
| FR5 | `file glob s/p lane '**/*'` | 1k | 164.7 | 11 |
| FR5 | `file glob s/p lane '**/*'` | 10k | 1778.7 | 102 |
| FR5 | `file glob s/p lane '**/*'` | 100k | failed | — |
| FR6 | `file grep s/p lane <word>` | 1k | 134.5 | 1 |
| FR6 | `file grep s/p lane <word>` | 10k | 1348.0 | 4 |
| FR6 | `file grep s/p lane <word>` | 100k | 7835.6 | 40 |

### By size

A time grows with size only when the largest is more than 2× the smallest **and** more than 5 ms slower.

| Case | 1k | 10k | 100k | Grows with size? | Expected |
| --- | ---: | ---: | ---: | --- | --- |
| FR5 | 164.7 | 1778.7 | — | yes | grows with tree size |
| FR6 | 134.5 | 1348.0 | 7835.6 | yes | grows with tree size |

### Pairs

| Pair | First | Second | Ratio | What it shows |
| --- | ---: | ---: | ---: | --- |
| FR1 / FR2 | 38.6 | 38.7 | 1.00× | a window of a 100 MiB file against a small file |

## Observations

- FR2 (`big.txt` 2,000-line window) 38.7 ms vs FR1 (small file) 38.6 ms.
- FR5 across 1k/10k/100k: 164.7 / 1778.7 / — ms (grows: yes).
- FR6 across 1k/10k/100k: 134.5 / 1348.0 / 7835.6 ms (grows: yes).
- Host: the CLI runs on macOS and the `docker` machine in Docker Desktop's Linux VM on an Apple M3 Max, which other containers shared during the run (load above). The 2026-12-02 and 2026-12-03 reports ran on x86_64 WSL2 with 24 CPUs at load about 1. Compare these times with other runs on this Mac, not with that host.
- Per-call cost on this host: each timed CLI call carries about 9 ms the Linux host did not: about 7 ms to start `layerfs` on macOS (`/usr/bin/true` takes 3 ms) and 1.5–2.5 ms to connect through Docker Desktop's forwarded port, measured with `LAYERFS_TRACE` at this build. Calls that take a few ms on Linux (Commit, Unmount, one-page reads) are 2–5× the reference for this reason alone.
- Against the 2026-12-03 PostgreSQL report (`c85cef55`): `file glob` at 1k is 1.03 → 0.16 s and `file grep` at 10k 2.92 → 1.35 s; one-page calls are 0.9–1.5× (the per-call cost).
- FR5 at 10k and FR6 at 100k, which failed in the reference run, now run (1.78 s; 7.84 s). FR5 at 100k still exceeds its 15 s budget, now after 631 pages (85 in the reference run).

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| FR5 | 100k | failed: exit -1 | timeout after 15s across 631 page(s) |

## Limitations

- Machine: built-in `docker` in Docker Desktop 29.5.2 on an Apple M3 Max Mac (arm64 Linux VM, 14 CPUs / 11.7 GiB, shared with other running containers; the CLI runs on macOS 26.4.1); Store: PostgreSQL 17.11 (`postgres:17`, `sha256:ff87138949ad9a46f32ff23bd6852b52ce024a13dffe9b4087be98292cdd3b4f`), `synchronous_commit=local`, server in Docker on port `54329`, reached at the Mac's LAN address from macOS and the `docker` machine (`--cpus 4`, `--memory 4g`); all times are diagnostics with uncontrolled caches (INELIGIBLE).
- 100k rows declare up to 300 s Store preparation budget before timed calls.
- PostgreSQL Store uses `synchronous_commit=local`: each Commit waits for the server's disk sync, whereas a SQLite `normal` Commit does not.
- Direct Store calls (`fs-store-calls`) on PostgreSQL go through the host worker on the CLI's computer, which keeps PostgreSQL sessions open between calls; on SQLite they go through the `docker` machine's worker. Those tables compare different routes.
- Host: macOS on Apple silicon with Docker Desktop, not the x86_64 WSL2 reference host; load average 4.0–10.3 during the run from other containers. Comparisons with the 2026-12-02/03 reports are whole-call figures across two hosts, not a same-machine comparison.

## Cleanup

COMPLETE
