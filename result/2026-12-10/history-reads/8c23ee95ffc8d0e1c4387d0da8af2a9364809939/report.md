# history-reads — 2026-12-10

**18 of 18 rows ran; none failed; all times are diagnostics; macOS host (Apple M3 Max, Docker Desktop), not the reference machine.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row. Each time is one CLI call, start to exit, every page of it for list calls.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-store-calls` / `history-reads`, spec [layerfs-project#222](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/222) |
| LayerFS | `8c23ee95ffc8d0e1c4387d0da8af2a9364809939`; CLI `468b9865ec6e6cf88ecb479c4b0ea54a87eb24fc2b7d33d943e3665000cd5dc4`; daemon `8fad38496c918150c6492fc6022b9962ca532c0d8c420a4eb65c39082301654f`; bundle `4a8b807406468ce03fc760084f21653ea6877754791b66ae553abf55e1201f3d`; `release` build |
| Store | SQLite, `normal` profile, on the `docker` machine (built-in `docker` in Docker Desktop 29.5.2 on an Apple M3 Max Mac (arm64 Linux VM, 14 CPUs / 11.7 GiB, shared with other running containers; the CLI runs on macOS 26.4.1)) |
| Host load | 1-minute load average 6.78 → 7.34 |
| Free disk | host 216.7 GB → 216.7 GB; Docker 201.9 GiB → 201.9 GiB |
| Wall time | 170.7 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `10b1226`; `python3 fs-store-calls/history-reads/src/run.py --env env.json` |

## Results

| Case | Call | Size | Call ms | Pages |
| --- | --- | --- | ---: | ---: |
| H3 | `commit list s/p lane` | D=10 | 18.0 | 1 |
| H3 | `commit list s/p lane` | D=100 | 30.0 | 2 |
| H3 | `commit list s/p lane` | D=1000 | 214.4 | 14 |
| H4 | `commit diff s/p lane --from <first>` | D=10 | 38.4 | 1 |
| H4 | `commit diff s/p lane --from <first>` | D=100 | 119.6 | 4 |
| H4 | `commit diff s/p lane --from <first>` | D=1000 | 314.1 | 11 |
| H5 | `file history s/p lane <hot file>` | D=10 | 24.6 | 1 |
| H5 | `file history s/p lane <hot file>` | D=100 | 79.7 | 1 |
| H5 | `file history s/p lane <hot file>` | D=1000 | 675.5 | 3 |
| H6 | `file read s/p lane <file> --at <first>` | D=10 | 18.0 | 1 |
| H6 | `file read s/p lane <file> --at <first>` | D=100 | 17.6 | 1 |
| H6 | `file read s/p lane <file> --at <first>` | D=1000 | 15.1 | 1 |
| H7 | `commit get s/p <first>` | D=10 | 15.2 | 1 |
| H7 | `commit get s/p <first>` | D=100 | 14.8 | 1 |
| H7 | `commit get s/p <first>` | D=1000 | 12.4 | 1 |
| H8 | `file blame s/p lane <hot file>` | D=10 | 20.5 | 1 |
| H8 | `file blame s/p lane <hot file>` | D=100 | 75.0 | 1 |
| H8 | `file blame s/p lane <hot file>` | D=1000 | 649.1 | 1 |

### By size

A time grows with size only when the largest is more than 2× the smallest **and** more than 5 ms slower.

| Case | D=10 | D=100 | D=1000 | Grows with size? | Expected |
| --- | ---: | ---: | ---: | --- | --- |
| H3 | 18.0 | 30.0 | 214.4 | yes | grows with D, no faster |
| H4 | 38.4 | 119.6 | 314.1 | yes | grows with files changed, not with D |
| H5 | 24.6 | 79.7 | 675.5 | yes | grows with hot file edits only |
| H6 | 18.0 | 17.6 | 15.1 | no | flat |
| H7 | 15.2 | 14.8 | 12.4 | no | flat |
| H8 | 20.5 | 75.0 | 649.1 | yes | grows with hot file edits only |

## Observations

- H3 across D=10/100/1000: 18.0 / 30.0 / 214.4 ms (grows: yes; expected: grows with D, no faster).
- H4 across D=10/100/1000: 38.4 / 119.6 / 314.1 ms (grows: yes; expected: grows with files changed, not with D).
- H5 across D=10/100/1000: 24.6 / 79.7 / 675.5 ms (grows: yes; expected: grows with hot file edits only).
- H6 across D=10/100/1000: 18.0 / 17.6 / 15.1 ms (grows: no; expected: flat).
- H7 across D=10/100/1000: 15.2 / 14.8 / 12.4 ms (grows: no; expected: flat).
- H8 across D=10/100/1000: 20.5 / 75.0 / 649.1 ms (grows: yes; expected: grows with hot file edits only).
- Host: the CLI runs on macOS and the `docker` machine in Docker Desktop's Linux VM on an Apple M3 Max, which other containers shared during the run (load above). The 2026-12-02 and 2026-12-03 reports ran on x86_64 WSL2 with 24 CPUs at load about 1. Compare these times with other runs on this Mac, not with that host.
- Per-call cost on this host: each timed CLI call carries about 9 ms the Linux host did not: about 7 ms to start `layerfs` on macOS (`/usr/bin/true` takes 3 ms) and 1.5–2.5 ms to connect through Docker Desktop's forwarded port, measured with `LAYERFS_TRACE` at this build. Calls that take a few ms on Linux (Commit, Unmount, one-page reads) are 2–5× the reference for this reason alone.
- Paged calls cost 9–14 ms more per page than the 2026-12-02 SQLite report (`c85cef55`) (H3 D=1000, 14 pages: 48.9 → 214.4 ms). Page counts match, except H3 D=1000 (13 → 14).
- `file history` and `file blame` on the hot file at D=1000 are 1.5× (H5 454 → 676 ms, H8 443 → 649 ms), beyond the per-call cost. Not attributed: telling the code from the host needs `c85cef55` run on this Mac.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Machine: built-in `docker` in Docker Desktop 29.5.2 on an Apple M3 Max Mac (arm64 Linux VM, 14 CPUs / 11.7 GiB, shared with other running containers; the CLI runs on macOS 26.4.1); Store: SQLite, `normal` profile, on the `docker` machine; all times are diagnostics with uncontrolled caches (INELIGIBLE).
- D=1000 rows declare up to 300 s Store preparation budget before timed calls.
- Host: macOS on Apple silicon with Docker Desktop, not the x86_64 WSL2 reference host; load average 4.0–10.3 during the run from other containers. Comparisons with the 2026-12-02/03 reports are whole-call figures across two hosts, not a same-machine comparison.

## Cleanup

COMPLETE
