# branch-calls — 2026-12-03

**15 of 15 rows ran; none failed; all times are diagnostics.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row. Each time is one CLI call, start to exit, every page of it for list calls.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-store-calls` / `branch-calls`, spec [layerfs-project#222](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/222) |
| LayerFS | `c85cef5569001736d6292411f3ecbcb5658c1e12`; CLI `62eac40ac565d84e474cf75abf7a3553feeaa634caae9a556f3783b654bcf256`; daemon `34e8369c2a7d6922dd2bdd76e55a633a2a1a54329f6563faab7098943e61f15a`; bundle `434511dc9bcdead28e96a379042e447c937ee24e36d09ae098894528f5117897`; `release` build |
| Store | PostgreSQL 17.12 (`postgres:17.12`, `sha256:97fb53376be3e4fb1a8a61421daa69dcc3bf2fa39bda3259f5245f9a455af1a9`), `synchronous_commit=local`, server in Docker on `127.0.0.1:54329` (`--cpus 4`, `--memory 4g`) |
| Host load | 1-minute load average 0.81 → 1.07 |
| Free disk | host 1009.5 GB → 1009.5 GB; Docker 940.2 GiB → 940.2 GiB |
| Wall time | 764.0 s for the whole suite: every row's preparation, timed calls and cleanup (batch timer) |
| Runner | `shared/` at `b92beeb`; `python3 fs-store-calls/branch-calls/src/run.py --env /bench/campaign-2026-12-02/env.json --store postgresql` |

## Results

| Case | Call | Size | Call ms | Pages |
| --- | --- | --- | ---: | ---: |
| B1 | `branch fork s/p new main` | N=1 | 74.5 | 1 |
| B1 | `branch fork s/p new main` | N=100 | 83.7 | 1 |
| B1 | `branch fork s/p new main` | N=1000 | 71.2 | 1 |
| B3 | `branch publish s/p b1` | N=1 | 74.5 | 1 |
| B3 | `branch publish s/p b1` | N=100 | 81.4 | 1 |
| B3 | `branch publish s/p b1` | N=1000 | 97.7 | 1 |
| B5 | `branch list s/p` | N=1 | 73.5 | 1 |
| B5 | `branch list s/p` | N=100 | 166.2 | 2 |
| B5 | `branch list s/p` | N=1000 | 926.7 | 11 |
| B6 | `branch remove s/p b2` | N=1 | 80.7 | 1 |
| B6 | `branch remove s/p b2` | N=100 | 72.4 | 1 |
| B6 | `branch remove s/p b2` | N=1000 | 73.1 | 1 |
| B7 | `branch get s/p b1` | N=1 | 61.2 | 1 |
| B7 | `branch get s/p b1` | N=100 | 77.9 | 1 |
| B7 | `branch get s/p b1` | N=1000 | 76.3 | 1 |

### By size

A time grows with size only when the largest is more than 2× the smallest **and** more than 5 ms slower.

| Case | N=1 | N=100 | N=1000 | Grows with size? | Expected |
| --- | ---: | ---: | ---: | --- | --- |
| B1 | 74.5 | 83.7 | 71.2 | no | flat |
| B3 | 74.5 | 81.4 | 97.7 | no | flat |
| B5 | 73.5 | 166.2 | 926.7 | yes | grows with N only |
| B6 | 80.7 | 72.4 | 73.1 | no | flat |
| B7 | 61.2 | 77.9 | 76.3 | no | flat |

## Observations

- B1 across N=1/100/1000: 74.5 / 83.7 / 71.2 ms (grows: no; expected: flat).
- B3 across N=1/100/1000: 74.5 / 81.4 / 97.7 ms (grows: no; expected: flat).
- B5 across N=1/100/1000: 73.5 / 166.2 / 926.7 ms (grows: yes; expected: grows with N only).
- B6 across N=1/100/1000: 80.7 / 72.4 / 73.1 ms (grows: no; expected: flat).
- B7 across N=1/100/1000: 61.2 / 77.9 / 76.3 ms (grows: no; expected: flat).

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Machine: built-in `docker` on `x86_64` WSL2, 24 CPUs / 19 GiB host (unthrottled; #218 reference is 8 CPUs / 8 GB); Store: PostgreSQL 17.12 (`postgres:17.12`, `sha256:97fb53376be3e4fb1a8a61421daa69dcc3bf2fa39bda3259f5245f9a455af1a9`), `synchronous_commit=local`, server in Docker on `127.0.0.1:54329` (`--cpus 4`, `--memory 4g`); all times are diagnostics with uncontrolled caches (INELIGIBLE).
- At N=1, B6 removes `b1` (only non-main branch present); at N=100 and N=1000, B6 removes `b2`. N=1000 declares up to 300 s preparation budget.
- PostgreSQL Store uses `synchronous_commit=local`: each Commit waits for the server's disk sync, whereas a SQLite `normal` Commit does not.
- Direct Store calls (`fs-store-calls`) run in the CLI's own process against the PostgreSQL server; on SQLite they go through the `docker` machine's worker. Those tables compare different routes.

## Cleanup

COMPLETE
