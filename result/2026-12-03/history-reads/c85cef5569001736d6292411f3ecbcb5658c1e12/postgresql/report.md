# history-reads — 2026-12-03

**18 of 18 rows ran; none failed; all times are diagnostics.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row. Each time is one CLI call, start to exit, every page of it for list calls.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-store-calls` / `history-reads`, spec [layerfs-project#222](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/222) |
| LayerFS | `c85cef5569001736d6292411f3ecbcb5658c1e12`; CLI `62eac40ac565d84e474cf75abf7a3553feeaa634caae9a556f3783b654bcf256`; daemon `34e8369c2a7d6922dd2bdd76e55a633a2a1a54329f6563faab7098943e61f15a`; bundle `434511dc9bcdead28e96a379042e447c937ee24e36d09ae098894528f5117897`; `release` build |
| Store | PostgreSQL 17.12 (`postgres:17.12`, `sha256:97fb53376be3e4fb1a8a61421daa69dcc3bf2fa39bda3259f5245f9a455af1a9`), `synchronous_commit=local`, server in Docker on `127.0.0.1:54329` (`--cpus 4`, `--memory 4g`) |
| Host load | 1-minute load average 0.76 → 0.79 |
| Free disk | host 1009.4 GB → 1009.5 GB; Docker 940.1 GiB → 940.2 GiB |
| Wall time | 462.0 s for the whole suite: every row's preparation, timed calls and cleanup (batch timer) |
| Runner | `shared/` at `b92beeb`; `python3 fs-store-calls/history-reads/src/run.py --env /bench/campaign-2026-12-02/env.json --store postgresql` |

## Results

| Case | Call | Size | Call ms | Pages |
| --- | --- | --- | ---: | ---: |
| H3 | `commit list s/p lane` | D=10 | 68.9 | 1 |
| H3 | `commit list s/p lane` | D=100 | 185.3 | 2 |
| H3 | `commit list s/p lane` | D=1000 | 1187.6 | 13 |
| H4 | `commit diff s/p lane --from <first>` | D=10 | 199.6 | 1 |
| H4 | `commit diff s/p lane --from <first>` | D=100 | 1639.2 | 4 |
| H4 | `commit diff s/p lane --from <first>` | D=1000 | 7150.1 | 11 |
| H5 | `file history s/p lane <hot file>` | D=10 | 96.5 | 1 |
| H5 | `file history s/p lane <hot file>` | D=100 | 142.5 | 1 |
| H5 | `file history s/p lane <hot file>` | D=1000 | 773.4 | 3 |
| H6 | `file read s/p lane <file> --at <first>` | D=10 | 21.5 | 1 |
| H6 | `file read s/p lane <file> --at <first>` | D=100 | 25.7 | 1 |
| H6 | `file read s/p lane <file> --at <first>` | D=1000 | 26.5 | 1 |
| H7 | `commit get s/p <first>` | D=10 | 65.5 | 1 |
| H7 | `commit get s/p <first>` | D=100 | 75.0 | 1 |
| H7 | `commit get s/p <first>` | D=1000 | 64.7 | 1 |
| H8 | `file blame s/p lane <hot file>` | D=10 | 89.2 | 1 |
| H8 | `file blame s/p lane <hot file>` | D=100 | 134.7 | 1 |
| H8 | `file blame s/p lane <hot file>` | D=1000 | 471.4 | 1 |

### By size

A time grows with size only when the largest is more than 2× the smallest **and** more than 5 ms slower.

| Case | D=10 | D=100 | D=1000 | Grows with size? | Expected |
| --- | ---: | ---: | ---: | --- | --- |
| H3 | 68.9 | 185.3 | 1187.6 | yes | grows with D, no faster |
| H4 | 199.6 | 1639.2 | 7150.1 | yes | grows with files changed, not with D |
| H5 | 96.5 | 142.5 | 773.4 | yes | grows with hot file edits only |
| H6 | 21.5 | 25.7 | 26.5 | no | flat |
| H7 | 65.5 | 75.0 | 64.7 | no | flat |
| H8 | 89.2 | 134.7 | 471.4 | yes | grows with hot file edits only |

## Observations

- H3 across D=10/100/1000: 68.9 / 185.3 / 1187.6 ms (grows: yes; expected: grows with D, no faster).
- H4 across D=10/100/1000: 199.6 / 1639.2 / 7150.1 ms (grows: yes; expected: grows with files changed, not with D).
- H5 across D=10/100/1000: 96.5 / 142.5 / 773.4 ms (grows: yes; expected: grows with hot file edits only).
- H6 across D=10/100/1000: 21.5 / 25.7 / 26.5 ms (grows: no; expected: flat).
- H7 across D=10/100/1000: 65.5 / 75.0 / 64.7 ms (grows: no; expected: flat).
- H8 across D=10/100/1000: 89.2 / 134.7 / 471.4 ms (grows: yes; expected: grows with hot file edits only).

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Machine: built-in `docker` on `x86_64` WSL2, 24 CPUs / 19 GiB host (unthrottled; #218 reference is 8 CPUs / 8 GB); Store: PostgreSQL 17.12 (`postgres:17.12`, `sha256:97fb53376be3e4fb1a8a61421daa69dcc3bf2fa39bda3259f5245f9a455af1a9`), `synchronous_commit=local`, server in Docker on `127.0.0.1:54329` (`--cpus 4`, `--memory 4g`); all times are diagnostics with uncontrolled caches (INELIGIBLE).
- D=1000 rows declare up to 300 s Store preparation budget before timed calls.
- PostgreSQL Store uses `synchronous_commit=local`: each Commit waits for the server's disk sync, whereas a SQLite `normal` Commit does not.
- Direct Store calls (`fs-store-calls`) run in the CLI's own process against the PostgreSQL server; on SQLite they go through the `docker` machine's worker. Those tables compare different routes.

## Cleanup

COMPLETE
