# branch-calls — 2026-12-10

**15 of 15 rows ran; none failed; all times are diagnostics; macOS host (Apple M3 Max, Docker Desktop), not the reference machine.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row. Each time is one CLI call, start to exit, every page of it for list calls.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-store-calls` / `branch-calls`, spec [layerfs-project#222](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/222) |
| LayerFS | `8c23ee95ffc8d0e1c4387d0da8af2a9364809939`; CLI `468b9865ec6e6cf88ecb479c4b0ea54a87eb24fc2b7d33d943e3665000cd5dc4`; daemon `8fad38496c918150c6492fc6022b9962ca532c0d8c420a4eb65c39082301654f`; bundle `4a8b807406468ce03fc760084f21653ea6877754791b66ae553abf55e1201f3d`; `release` build |
| Store | PostgreSQL 17.11 (`postgres:17`, `sha256:ff87138949ad9a46f32ff23bd6852b52ce024a13dffe9b4087be98292cdd3b4f`), `synchronous_commit=local`, server in Docker on port `54329`, reached at the Mac's LAN address from macOS and the `docker` machine (`--cpus 4`, `--memory 4g`) |
| Host load | 1-minute load average 5.98 → 7.61 |
| Free disk | host 215.1 GB → 215.1 GB; Docker 200.3 GiB → 200.4 GiB |
| Wall time | 351.3 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `10b1226`; `python3 fs-store-calls/branch-calls/src/run.py --env env.json --store postgresql` |

## Results

| Case | Call | Size | Call ms | Pages |
| --- | --- | --- | ---: | ---: |
| B1 | `branch fork s/p new main` | N=1 | 19.2 | 1 |
| B1 | `branch fork s/p new main` | N=100 | 17.4 | 1 |
| B1 | `branch fork s/p new main` | N=1000 | 16.1 | 1 |
| B3 | `branch publish s/p b1` | N=1 | 65.9 | 1 |
| B3 | `branch publish s/p b1` | N=100 | 64.0 | 1 |
| B3 | `branch publish s/p b1` | N=1000 | 63.4 | 1 |
| B5 | `branch list s/p` | N=1 | 27.2 | 1 |
| B5 | `branch list s/p` | N=100 | 49.1 | 2 |
| B5 | `branch list s/p` | N=1000 | 192.3 | 11 |
| B6 | `branch remove s/p b2` | N=1 | 42.1 | 1 |
| B6 | `branch remove s/p b2` | N=100 | 28.0 | 1 |
| B6 | `branch remove s/p b2` | N=1000 | 31.8 | 1 |
| B7 | `branch get s/p b1` | N=1 | 28.3 | 1 |
| B7 | `branch get s/p b1` | N=100 | 33.0 | 1 |
| B7 | `branch get s/p b1` | N=1000 | 29.1 | 1 |

### By size

A time grows with size only when the largest is more than 2× the smallest **and** more than 5 ms slower.

| Case | N=1 | N=100 | N=1000 | Grows with size? | Expected |
| --- | ---: | ---: | ---: | --- | --- |
| B1 | 19.2 | 17.4 | 16.1 | no | flat |
| B3 | 65.9 | 64.0 | 63.4 | no | flat |
| B5 | 27.2 | 49.1 | 192.3 | yes | grows with N only |
| B6 | 42.1 | 28.0 | 31.8 | no | flat |
| B7 | 28.3 | 33.0 | 29.1 | no | flat |

## Observations

- B1 across N=1/100/1000: 19.2 / 17.4 / 16.1 ms (grows: no; expected: flat).
- B3 across N=1/100/1000: 65.9 / 64.0 / 63.4 ms (grows: no; expected: flat).
- B5 across N=1/100/1000: 27.2 / 49.1 / 192.3 ms (grows: yes; expected: grows with N only).
- B6 across N=1/100/1000: 42.1 / 28.0 / 31.8 ms (grows: no; expected: flat).
- B7 across N=1/100/1000: 28.3 / 33.0 / 29.1 ms (grows: no; expected: flat).
- Host: the CLI runs on macOS and the `docker` machine in Docker Desktop's Linux VM on an Apple M3 Max, which other containers shared during the run (load above). The 2026-12-02 and 2026-12-03 reports ran on x86_64 WSL2 with 24 CPUs at load about 1. Compare these times with other runs on this Mac, not with that host.
- Per-call cost on this host: each timed CLI call carries about 9 ms the Linux host did not: about 7 ms to start `layerfs` on macOS (`/usr/bin/true` takes 3 ms) and 1.5–2.5 ms to connect through Docker Desktop's forwarded port, measured with `LAYERFS_TRACE` at this build. Calls that take a few ms on Linux (Commit, Unmount, one-page reads) are 2–5× the reference for this reason alone.
- Against the 2026-12-03 PostgreSQL report (`c85cef55`), every call is faster: `branch fork` 71–84 → 16–19 ms, `branch get` 61–78 → 28–33 ms, `branch remove` 72–81 → 28–42 ms, `branch list` at N=1000 0.93 → 0.19 s, `branch publish` 0.6–0.9×.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Machine: built-in `docker` in Docker Desktop 29.5.2 on an Apple M3 Max Mac (arm64 Linux VM, 14 CPUs / 11.7 GiB, shared with other running containers; the CLI runs on macOS 26.4.1); Store: PostgreSQL 17.11 (`postgres:17`, `sha256:ff87138949ad9a46f32ff23bd6852b52ce024a13dffe9b4087be98292cdd3b4f`), `synchronous_commit=local`, server in Docker on port `54329`, reached at the Mac's LAN address from macOS and the `docker` machine (`--cpus 4`, `--memory 4g`); all times are diagnostics with uncontrolled caches (INELIGIBLE).
- At N=1, B6 removes `b1` (only non-main branch present); at N=100 and N=1000, B6 removes `b2`. N=1000 declares up to 300 s preparation budget.
- PostgreSQL Store uses `synchronous_commit=local`: each Commit waits for the server's disk sync, whereas a SQLite `normal` Commit does not.
- Direct Store calls (`fs-store-calls`) on PostgreSQL go through the host worker on the CLI's computer, which keeps PostgreSQL sessions open between calls; on SQLite they go through the `docker` machine's worker. Those tables compare different routes.
- Host: macOS on Apple silicon with Docker Desktop, not the x86_64 WSL2 reference host; load average 4.0–10.3 during the run from other containers. Comparisons with the 2026-12-02/03 reports are whole-call figures across two hosts, not a same-machine comparison.

## Cleanup

COMPLETE
