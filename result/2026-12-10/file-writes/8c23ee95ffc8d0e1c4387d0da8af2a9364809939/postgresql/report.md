# file-writes — 2026-12-10

**10 of 10 rows ran; none failed; all times are diagnostics; macOS host (Apple M3 Max, Docker Desktop), not the reference machine.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row. Each time is one CLI call, start to exit, every page of it for list calls.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-store-calls` / `file-writes`, spec [layerfs-project#222](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/222) |
| LayerFS | `8c23ee95ffc8d0e1c4387d0da8af2a9364809939`; CLI `468b9865ec6e6cf88ecb479c4b0ea54a87eb24fc2b7d33d943e3665000cd5dc4`; daemon `8fad38496c918150c6492fc6022b9962ca532c0d8c420a4eb65c39082301654f`; bundle `4a8b807406468ce03fc760084f21653ea6877754791b66ae553abf55e1201f3d`; `release` build |
| Store | PostgreSQL 17.11 (`postgres:17`, `sha256:ff87138949ad9a46f32ff23bd6852b52ce024a13dffe9b4087be98292cdd3b4f`), `synchronous_commit=local`, server in Docker on port `54329`, reached at the Mac's LAN address from macOS and the `docker` machine (`--cpus 4`, `--memory 4g`) |
| Host load | 1-minute load average 9.72 → 7.73 |
| Free disk | host 215.0 GB → 215.0 GB; Docker 200.2 GiB → 200.2 GiB |
| Wall time | 28.2 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `10b1226`; `python3 fs-store-calls/file-writes/src/run.py --env env.json --store postgresql` |

## Results

| Case | Call | Size | Call ms | Pages |
| --- | --- | --- | ---: | ---: |
| FW1 | `file write s/p lane /new.txt (4 KiB stdin)` | 10k | 78.2 | 1 |
| FW2 | `file edit s/p lane /d000/f001.py --old-string S --new-string S2` | 10k | 70.4 | 1 |
| FW3 | `file edit s/p lane /big.txt --old-string S --new-string S2` | 10k | 1843.3 | 1 |
| FW4 | `file rm s/p lane /d000/f001.py` | 10k | 93.3 | 1 |
| FW5 | `file rm s/p lane /bulk --recursive` | 10k | 216.4 | 1 |
| FW6 | `file mkdir s/p lane /p1/.../p50` | 10k | 87.7 | 1 |
| FW7 | `file mv s/p lane /d000/f001.py /d000/f001_moved.py` | 10k | 67.0 | 1 |
| FW8 | `file mv s/p lane /bulk /bulk2` | 10k | 78.5 | 1 |
| FW9 | `file cp s/p lane /bulk /bulk3` | 10k | 696.0 | 1 |
| FW10 | `file apply s/p lane --from changes.json (100 changes)` | 10k | 132.7 | 1 |

### Pairs

| Pair | First | Second | Ratio | What it shows |
| --- | ---: | ---: | ---: | --- |
| FW2 / FW3 | 70.4 | 1843.3 | 0.04× | an edit in a 100 MiB file against one in a small file |
| FW4 / FW5 | 93.3 | 216.4 | 0.43× | removing a 1,000-file folder against one file |
| FW7 / FW8 | 67.0 | 78.5 | 0.85× | moving a 1,000-file folder against one file |

## Observations

- FW3 (100 MiB `big.txt` edit) 1843.3 ms vs FW2 (small file edit) 70.4 ms (26.18×).
- 1,000-file `bulk/` operations: FW5 (`rm --recursive`) 216.4 ms vs FW4 (single `rm`) 93.3 ms (2.32×); FW8 (`mv`) 78.5 ms vs FW7 67.0 ms (1.17×); FW9 (`cp`) 696.0 ms.
- FW10 (100-change `file apply`): 132.7 ms; FW1 (4 KiB stdin `file write`): 78.2 ms; FW6 (50-level `mkdir`): 87.7 ms.
- Host: the CLI runs on macOS and the `docker` machine in Docker Desktop's Linux VM on an Apple M3 Max, which other containers shared during the run (load above). The 2026-12-02 and 2026-12-03 reports ran on x86_64 WSL2 with 24 CPUs at load about 1. Compare these times with other runs on this Mac, not with that host.
- Per-call cost on this host: each timed CLI call carries about 9 ms the Linux host did not: about 7 ms to start `layerfs` on macOS (`/usr/bin/true` takes 3 ms) and 1.5–2.5 ms to connect through Docker Desktop's forwarded port, measured with `LAYERFS_TRACE` at this build. Calls that take a few ms on Linux (Commit, Unmount, one-page reads) are 2–5× the reference for this reason alone.
- Against the 2026-12-03 PostgreSQL report (`c85cef55`), every call is as fast or faster: `file edit` on the 100 MiB file 5.64 → 1.84 s, `file write` 184 → 78 ms, `file cp` of 10k files 1.05 → 0.70 s, the rest 0.7–1.0×.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Machine: built-in `docker` in Docker Desktop 29.5.2 on an Apple M3 Max Mac (arm64 Linux VM, 14 CPUs / 11.7 GiB, shared with other running containers; the CLI runs on macOS 26.4.1); Store: PostgreSQL 17.11 (`postgres:17`, `sha256:ff87138949ad9a46f32ff23bd6852b52ce024a13dffe9b4087be98292cdd3b4f`), `synchronous_commit=local`, server in Docker on port `54329`, reached at the Mac's LAN address from macOS and the `docker` machine (`--cpus 4`, `--memory 4g`); all times are diagnostics with uncontrolled caches (INELIGIBLE).
- Every row starts from its own independent Store (`10k` tree + 100 MiB `big.txt` + 1,000-file `bulk/`) and writes on `lane`.
- PostgreSQL Store uses `synchronous_commit=local`: each Commit waits for the server's disk sync, whereas a SQLite `normal` Commit does not.
- Direct Store calls (`fs-store-calls`) on PostgreSQL go through the host worker on the CLI's computer, which keeps PostgreSQL sessions open between calls; on SQLite they go through the `docker` machine's worker. Those tables compare different routes.
- Host: macOS on Apple silicon with Docker Desktop, not the x86_64 WSL2 reference host; load average 4.0–10.3 during the run from other containers. Comparisons with the 2026-12-02/03 reports are whole-call figures across two hosts, not a same-machine comparison.

## Cleanup

COMPLETE
