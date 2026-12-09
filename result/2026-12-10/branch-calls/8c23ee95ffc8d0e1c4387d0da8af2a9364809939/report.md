# branch-calls — 2026-12-10

**15 of 15 rows ran; none failed; all times are diagnostics; macOS host (Apple M3 Max, Docker Desktop), not the reference machine.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row. Each time is one CLI call, start to exit, every page of it for list calls.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-store-calls` / `branch-calls`, spec [layerfs-project#222](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/222) |
| LayerFS | `8c23ee95ffc8d0e1c4387d0da8af2a9364809939`; CLI `468b9865ec6e6cf88ecb479c4b0ea54a87eb24fc2b7d33d943e3665000cd5dc4`; daemon `8fad38496c918150c6492fc6022b9962ca532c0d8c420a4eb65c39082301654f`; bundle `4a8b807406468ce03fc760084f21653ea6877754791b66ae553abf55e1201f3d`; `release` build |
| Store | SQLite, `normal` profile, on the `docker` machine (built-in `docker` in Docker Desktop 29.5.2 on an Apple M3 Max Mac (arm64 Linux VM, 14 CPUs / 11.7 GiB, shared with other running containers; the CLI runs on macOS 26.4.1)) |
| Host load | 1-minute load average 7.07 → 7.55 |
| Free disk | host 216.7 GB → 216.7 GB; Docker 201.9 GiB → 201.8 GiB |
| Wall time | 223.7 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `10b1226`; `python3 fs-store-calls/branch-calls/src/run.py --env env.json` |

## Results

| Case | Call | Size | Call ms | Pages |
| --- | --- | --- | ---: | ---: |
| B1 | `branch fork s/p new main` | N=1 | 19.0 | 1 |
| B1 | `branch fork s/p new main` | N=100 | 21.2 | 1 |
| B1 | `branch fork s/p new main` | N=1000 | 19.2 | 1 |
| B3 | `branch publish s/p b1` | N=1 | 27.9 | 1 |
| B3 | `branch publish s/p b1` | N=100 | 23.8 | 1 |
| B3 | `branch publish s/p b1` | N=1000 | 22.2 | 1 |
| B5 | `branch list s/p` | N=1 | 11.2 | 1 |
| B5 | `branch list s/p` | N=100 | 35.0 | 2 |
| B5 | `branch list s/p` | N=1000 | 142.2 | 11 |
| B6 | `branch remove s/p b2` | N=1 | 29.1 | 1 |
| B6 | `branch remove s/p b2` | N=100 | 19.9 | 1 |
| B6 | `branch remove s/p b2` | N=1000 | 26.0 | 1 |
| B7 | `branch get s/p b1` | N=1 | 13.6 | 1 |
| B7 | `branch get s/p b1` | N=100 | 13.0 | 1 |
| B7 | `branch get s/p b1` | N=1000 | 14.6 | 1 |

### By size

A time grows with size only when the largest is more than 2× the smallest **and** more than 5 ms slower.

| Case | N=1 | N=100 | N=1000 | Grows with size? | Expected |
| --- | ---: | ---: | ---: | --- | --- |
| B1 | 19.0 | 21.2 | 19.2 | no | flat |
| B3 | 27.9 | 23.8 | 22.2 | no | flat |
| B5 | 11.2 | 35.0 | 142.2 | yes | grows with N only |
| B6 | 29.1 | 19.9 | 26.0 | no | flat |
| B7 | 13.6 | 13.0 | 14.6 | no | flat |

## Observations

- B1 across N=1/100/1000: 19.0 / 21.2 / 19.2 ms (grows: no; expected: flat).
- B3 across N=1/100/1000: 27.9 / 23.8 / 22.2 ms (grows: no; expected: flat).
- B5 across N=1/100/1000: 11.2 / 35.0 / 142.2 ms (grows: yes; expected: grows with N only).
- B6 across N=1/100/1000: 29.1 / 19.9 / 26.0 ms (grows: no; expected: flat).
- B7 across N=1/100/1000: 13.6 / 13.0 / 14.6 ms (grows: no; expected: flat).
- Host: the CLI runs on macOS and the `docker` machine in Docker Desktop's Linux VM on an Apple M3 Max, which other containers shared during the run (load above). The 2026-12-02 and 2026-12-03 reports ran on x86_64 WSL2 with 24 CPUs at load about 1. Compare these times with other runs on this Mac, not with that host.
- Per-call cost on this host: each timed CLI call carries about 9 ms the Linux host did not: about 7 ms to start `layerfs` on macOS (`/usr/bin/true` takes 3 ms) and 1.5–2.5 ms to connect through Docker Desktop's forwarded port, measured with `LAYERFS_TRACE` at this build. Calls that take a few ms on Linux (Commit, Unmount, one-page reads) are 2–5× the reference for this reason alone.
- Every row differs from the 2026-12-02 SQLite report (`c85cef55`) by the per-call or per-page cost only: single calls are 3–21 ms slower, and `branch list` at N=1000 (11 pages) is 65 → 142 ms. Page counts match.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Machine: built-in `docker` in Docker Desktop 29.5.2 on an Apple M3 Max Mac (arm64 Linux VM, 14 CPUs / 11.7 GiB, shared with other running containers; the CLI runs on macOS 26.4.1); Store: SQLite, `normal` profile, on the `docker` machine; all times are diagnostics with uncontrolled caches (INELIGIBLE).
- At N=1, B6 removes `b1` (only non-main branch present); at N=100 and N=1000, B6 removes `b2`. N=1000 declares up to 300 s preparation budget.
- Host: macOS on Apple silicon with Docker Desktop, not the x86_64 WSL2 reference host; load average 4.0–10.3 during the run from other containers. Comparisons with the 2026-12-02/03 reports are whole-call figures across two hosts, not a same-machine comparison.

## Cleanup

COMPLETE
