# branch-calls — 2026-12-25

**15 of 15 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, upstream main, layerfs-project#423), not the Linux reference host.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row. Each time is one CLI call, start to exit, every page of it for list calls.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-store-calls` / `branch-calls`, spec [layerfs-project#222](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/222) |
| LayerFS | `068bba1d6142c27d3618e9c145cf58447d607ccc`; CLI `7f967a00fd08b64c44160d1e19f1d7f8eddca29a1c1b82bf40865014f00860ab`, daemon `ec271a67e0cc2a4ae7625db8948241e4ba1d743b15dc4ed0b5a503fb6bafc63f`; `release` build; `Ephemeral-AI-Lab/layerfs` `main` ([layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423)) |
| Store | SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) (native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`))) |
| Host load | 1-minute load average 2.57 → 2.30 |
| Free disk | host 97.7 GB → 97.6 GB |
| Wall time | 132.5 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `3b067b9` (`mac/native-runner` native macOS harness); `python3 fs-store-calls/branch-calls/src/run.py --env env-upstream.json` |

## Results

| Case | Call | Size | Call ms | Pages |
| --- | --- | --- | ---: | ---: |
| B1 | `branch fork s/p new main` | N=1 | 6.4 | 1 |
| B1 | `branch fork s/p new main` | N=100 | 7.4 | 1 |
| B1 | `branch fork s/p new main` | N=1000 | 7.3 | 1 |
| B3 | `branch publish s/p b1` | N=1 | 10.9 | 1 |
| B3 | `branch publish s/p b1` | N=100 | 8.3 | 1 |
| B3 | `branch publish s/p b1` | N=1000 | 11.7 | 1 |
| B5 | `branch list s/p` | N=1 | 7.0 | 1 |
| B5 | `branch list s/p` | N=100 | 12.9 | 2 |
| B5 | `branch list s/p` | N=1000 | 73.7 | 11 |
| B6 | `branch remove s/p b2` | N=1 | 13.1 | 1 |
| B6 | `branch remove s/p b2` | N=100 | 8.0 | 1 |
| B6 | `branch remove s/p b2` | N=1000 | 8.9 | 1 |
| B7 | `branch get s/p b1` | N=1 | 6.4 | 1 |
| B7 | `branch get s/p b1` | N=100 | 6.2 | 1 |
| B7 | `branch get s/p b1` | N=1000 | 6.6 | 1 |

### By size

A time grows with size only when the largest is more than 2× the smallest **and** more than 5 ms slower.

| Case | N=1 | N=100 | N=1000 | Grows with size? | Expected |
| --- | ---: | ---: | ---: | --- | --- |
| B1 | 6.4 | 7.4 | 7.3 | no | flat |
| B3 | 10.9 | 8.3 | 11.7 | no | flat |
| B5 | 7.0 | 12.9 | 73.7 | yes | grows with N only |
| B6 | 13.1 | 8.0 | 8.9 | no | flat |
| B7 | 6.4 | 6.2 | 6.6 | no | flat |

## Observations

- B1 across N=1/100/1000: 6.4 / 7.4 / 7.3 ms (grows: no; expected: flat).
- B3 across N=1/100/1000: 10.9 / 8.3 / 11.7 ms (grows: no; expected: flat).
- B5 across N=1/100/1000: 7.0 / 12.9 / 73.7 ms (grows: yes; expected: grows with N only).
- B6 across N=1/100/1000: 13.1 / 8.0 / 8.9 ms (grows: no; expected: flat).
- B7 across N=1/100/1000: 6.4 / 6.2 / 6.6 ms (grows: no; expected: flat).

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Machine: native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)); Store: SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)); all times are diagnostics with uncontrolled caches (INELIGIBLE).
- At N=1, B6 removes `b1` (only non-main branch present); at N=100 and N=1000, B6 removes `b2`. N=1000 declares up to 300 s preparation budget.
- Persistence & comparison context: SQLite `normal` profile (`WAL`, `synchronous=NORMAL`), `Durable: NOT_RUN` (disabled by owner until explicit reauthorization), `n=1` per row; part of the 3-arm macOS native NFS comparison (`upstream` `068bba1d61` vs 4-PR `47cbcf6c45` vs archived 14-PR `00e4ede46e`) summarized in [layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423).

## Cleanup

COMPLETE
