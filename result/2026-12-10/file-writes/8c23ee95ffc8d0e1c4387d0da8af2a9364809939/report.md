# file-writes — 2026-12-10

**10 of 10 rows ran; none failed; all times are diagnostics; macOS host (Apple M3 Max, Docker Desktop), not the reference machine.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row. Each time is one CLI call, start to exit, every page of it for list calls.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-store-calls` / `file-writes`, spec [layerfs-project#222](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/222) |
| LayerFS | `8c23ee95ffc8d0e1c4387d0da8af2a9364809939`; CLI `468b9865ec6e6cf88ecb479c4b0ea54a87eb24fc2b7d33d943e3665000cd5dc4`; daemon `8fad38496c918150c6492fc6022b9962ca532c0d8c420a4eb65c39082301654f`; bundle `4a8b807406468ce03fc760084f21653ea6877754791b66ae553abf55e1201f3d`; `release` build |
| Store | SQLite, `normal` profile, on the `docker` machine (built-in `docker` in Docker Desktop 29.5.2 on an Apple M3 Max Mac (arm64 Linux VM, 14 CPUs / 11.7 GiB, shared with other running containers; the CLI runs on macOS 26.4.1)) |
| Host load | 1-minute load average 5.76 → 5.05 |
| Free disk | host 215.5 GB → 215.4 GB; Docker 200.7 GiB → 200.7 GiB |
| Wall time | 15.3 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `10b1226`; `python3 fs-store-calls/file-writes/src/run.py --env env.json` |

## Results

| Case | Call | Size | Call ms | Pages |
| --- | --- | --- | ---: | ---: |
| FW1 | `file write s/p lane /new.txt (4 KiB stdin)` | 10k | 32.2 | 1 |
| FW2 | `file edit s/p lane /d000/f001.py --old-string S --new-string S2` | 10k | 22.9 | 1 |
| FW3 | `file edit s/p lane /big.txt --old-string S --new-string S2` | 10k | 1068.1 | 1 |
| FW4 | `file rm s/p lane /d000/f001.py` | 10k | 33.2 | 1 |
| FW5 | `file rm s/p lane /bulk --recursive` | 10k | 127.7 | 1 |
| FW6 | `file mkdir s/p lane /p1/.../p50` | 10k | 52.3 | 1 |
| FW7 | `file mv s/p lane /d000/f001.py /d000/f001_moved.py` | 10k | 24.2 | 1 |
| FW8 | `file mv s/p lane /bulk /bulk2` | 10k | 23.8 | 1 |
| FW9 | `file cp s/p lane /bulk /bulk3` | 10k | 212.1 | 1 |
| FW10 | `file apply s/p lane --from changes.json (100 changes)` | 10k | 87.1 | 1 |

### Pairs

| Pair | First | Second | Ratio | What it shows |
| --- | ---: | ---: | ---: | --- |
| FW2 / FW3 | 22.9 | 1068.1 | 0.02× | an edit in a 100 MiB file against one in a small file |
| FW4 / FW5 | 33.2 | 127.7 | 0.26× | removing a 1,000-file folder against one file |
| FW7 / FW8 | 24.2 | 23.8 | 1.02× | moving a 1,000-file folder against one file |

## Observations

- FW3 (100 MiB `big.txt` edit) 1068.1 ms vs FW2 (small file edit) 22.9 ms (46.63×).
- 1,000-file `bulk/` operations: FW5 (`rm --recursive`) 127.7 ms vs FW4 (single `rm`) 33.2 ms (3.84×); FW8 (`mv`) 23.8 ms vs FW7 24.2 ms (0.98×); FW9 (`cp`) 212.1 ms.
- FW10 (100-change `file apply`): 87.1 ms; FW1 (4 KiB stdin `file write`): 32.2 ms; FW6 (50-level `mkdir`): 52.3 ms.
- Host: the CLI runs on macOS and the `docker` machine in Docker Desktop's Linux VM on an Apple M3 Max, which other containers shared during the run (load above). The 2026-12-02 and 2026-12-03 reports ran on x86_64 WSL2 with 24 CPUs at load about 1. Compare these times with other runs on this Mac, not with that host.
- Per-call cost on this host: each timed CLI call carries about 9 ms the Linux host did not: about 7 ms to start `layerfs` on macOS (`/usr/bin/true` takes 3 ms) and 1.5–2.5 ms to connect through Docker Desktop's forwarded port, measured with `LAYERFS_TRACE` at this build. Calls that take a few ms on Linux (Commit, Unmount, one-page reads) are 2–5× the reference for this reason alone.
- Small writes are 4–12 ms slower than the 2026-12-02 SQLite report (`c85cef55`), the per-call cost. Large ones are faster: `file edit` on the 100 MiB file 1.57 → 1.07 s, `file rm --recursive` 182 → 128 ms; `file cp` of 10k files 215 → 212 ms.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Machine: built-in `docker` in Docker Desktop 29.5.2 on an Apple M3 Max Mac (arm64 Linux VM, 14 CPUs / 11.7 GiB, shared with other running containers; the CLI runs on macOS 26.4.1); Store: SQLite, `normal` profile, on the `docker` machine; all times are diagnostics with uncontrolled caches (INELIGIBLE).
- Every row starts from its own independent Store (`10k` tree + 100 MiB `big.txt` + 1,000-file `bulk/`) and writes on `lane`.
- Host: macOS on Apple silicon with Docker Desktop, not the x86_64 WSL2 reference host; load average 4.0–10.3 during the run from other containers. Comparisons with the 2026-12-02/03 reports are whole-call figures across two hosts, not a same-machine comparison.

## Cleanup

COMPLETE
