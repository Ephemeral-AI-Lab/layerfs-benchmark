# history-reads — 2026-12-10

**18 of 18 rows ran; none failed; all times are diagnostics; macOS host (Apple M3 Max, Docker Desktop), not the reference machine.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row. Each time is one CLI call, start to exit, every page of it for list calls.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-store-calls` / `history-reads`, spec [layerfs-project#222](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/222) |
| LayerFS | `8c23ee95ffc8d0e1c4387d0da8af2a9364809939`; CLI `468b9865ec6e6cf88ecb479c4b0ea54a87eb24fc2b7d33d943e3665000cd5dc4`; daemon `8fad38496c918150c6492fc6022b9962ca532c0d8c420a4eb65c39082301654f`; bundle `4a8b807406468ce03fc760084f21653ea6877754791b66ae553abf55e1201f3d`; `release` build |
| Store | PostgreSQL 17.11 (`postgres:17`, `sha256:ff87138949ad9a46f32ff23bd6852b52ce024a13dffe9b4087be98292cdd3b4f`), `synchronous_commit=local`, server in Docker on port `54329`, reached at the Mac's LAN address from macOS and the `docker` machine (`--cpus 4`, `--memory 4g`) |
| Host load | 1-minute load average 6.39 → 5.98 |
| Free disk | host 214.4 GB → 215.1 GB; Docker 199.7 GiB → 200.3 GiB |
| Wall time | 317.2 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `10b1226`; `python3 fs-store-calls/history-reads/src/run.py --env env.json --store postgresql` |

## Results

| Case | Call | Size | Call ms | Pages |
| --- | --- | --- | ---: | ---: |
| H3 | `commit list s/p lane` | D=10 | 28.5 | 1 |
| H3 | `commit list s/p lane` | D=100 | 48.4 | 2 |
| H3 | `commit list s/p lane` | D=1000 | 237.6 | 14 |
| H4 | `commit diff s/p lane --from <first>` | D=10 | 122.5 | 1 |
| H4 | `commit diff s/p lane --from <first>` | D=100 | 637.6 | 4 |
| H4 | `commit diff s/p lane --from <first>` | D=1000 | 747.8 | 11 |
| H5 | `file history s/p lane <hot file>` | D=10 | 53.4 | 1 |
| H5 | `file history s/p lane <hot file>` | D=100 | 99.2 | 1 |
| H5 | `file history s/p lane <hot file>` | D=1000 | 559.3 | 3 |
| H6 | `file read s/p lane <file> --at <first>` | D=10 | 33.3 | 1 |
| H6 | `file read s/p lane <file> --at <first>` | D=100 | 30.0 | 1 |
| H6 | `file read s/p lane <file> --at <first>` | D=1000 | 38.1 | 1 |
| H7 | `commit get s/p <first>` | D=10 | 28.2 | 1 |
| H7 | `commit get s/p <first>` | D=100 | 28.6 | 1 |
| H7 | `commit get s/p <first>` | D=1000 | 27.5 | 1 |
| H8 | `file blame s/p lane <hot file>` | D=10 | 49.5 | 1 |
| H8 | `file blame s/p lane <hot file>` | D=100 | 95.6 | 1 |
| H8 | `file blame s/p lane <hot file>` | D=1000 | 395.9 | 1 |

### By size

A time grows with size only when the largest is more than 2× the smallest **and** more than 5 ms slower.

| Case | D=10 | D=100 | D=1000 | Grows with size? | Expected |
| --- | ---: | ---: | ---: | --- | --- |
| H3 | 28.5 | 48.4 | 237.6 | yes | grows with D, no faster |
| H4 | 122.5 | 637.6 | 747.8 | yes | grows with files changed, not with D |
| H5 | 53.4 | 99.2 | 559.3 | yes | grows with hot file edits only |
| H6 | 33.3 | 30.0 | 38.1 | no | flat |
| H7 | 28.2 | 28.6 | 27.5 | no | flat |
| H8 | 49.5 | 95.6 | 395.9 | yes | grows with hot file edits only |

## Observations

- H3 across D=10/100/1000: 28.5 / 48.4 / 237.6 ms (grows: yes; expected: grows with D, no faster).
- H4 across D=10/100/1000: 122.5 / 637.6 / 747.8 ms (grows: yes; expected: grows with files changed, not with D).
- H5 across D=10/100/1000: 53.4 / 99.2 / 559.3 ms (grows: yes; expected: grows with hot file edits only).
- H6 across D=10/100/1000: 33.3 / 30.0 / 38.1 ms (grows: no; expected: flat).
- H7 across D=10/100/1000: 28.2 / 28.6 / 27.5 ms (grows: no; expected: flat).
- H8 across D=10/100/1000: 49.5 / 95.6 / 395.9 ms (grows: yes; expected: grows with hot file edits only).
- Host: the CLI runs on macOS and the `docker` machine in Docker Desktop's Linux VM on an Apple M3 Max, which other containers shared during the run (load above). The 2026-12-02 and 2026-12-03 reports ran on x86_64 WSL2 with 24 CPUs at load about 1. Compare these times with other runs on this Mac, not with that host.
- Per-call cost on this host: each timed CLI call carries about 9 ms the Linux host did not: about 7 ms to start `layerfs` on macOS (`/usr/bin/true` takes 3 ms) and 1.5–2.5 ms to connect through Docker Desktop's forwarded port, measured with `LAYERFS_TRACE` at this build. Calls that take a few ms on Linux (Commit, Unmount, one-page reads) are 2–5× the reference for this reason alone.
- Against the 2026-12-03 PostgreSQL report (`c85cef55`), every call except `file read --at` is faster: `commit diff` at D=1000 7.15 → 0.75 s, `commit list` 1.19 → 0.24 s, `commit get` 65–75 → 28 ms, `file history` and `file blame` at D=1000 0.7–0.8×. `file read --at` is 4–12 ms slower, the per-call cost.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Machine: built-in `docker` in Docker Desktop 29.5.2 on an Apple M3 Max Mac (arm64 Linux VM, 14 CPUs / 11.7 GiB, shared with other running containers; the CLI runs on macOS 26.4.1); Store: PostgreSQL 17.11 (`postgres:17`, `sha256:ff87138949ad9a46f32ff23bd6852b52ce024a13dffe9b4087be98292cdd3b4f`), `synchronous_commit=local`, server in Docker on port `54329`, reached at the Mac's LAN address from macOS and the `docker` machine (`--cpus 4`, `--memory 4g`); all times are diagnostics with uncontrolled caches (INELIGIBLE).
- D=1000 rows declare up to 300 s Store preparation budget before timed calls.
- PostgreSQL Store uses `synchronous_commit=local`: each Commit waits for the server's disk sync, whereas a SQLite `normal` Commit does not.
- Direct Store calls (`fs-store-calls`) on PostgreSQL go through the host worker on the CLI's computer, which keeps PostgreSQL sessions open between calls; on SQLite they go through the `docker` machine's worker. Those tables compare different routes.
- Host: macOS on Apple silicon with Docker Desktop, not the x86_64 WSL2 reference host; load average 4.0–10.3 during the run from other containers. Comparisons with the 2026-12-02/03 reports are whole-call figures across two hosts, not a same-machine comparison.

## Cleanup

COMPLETE
