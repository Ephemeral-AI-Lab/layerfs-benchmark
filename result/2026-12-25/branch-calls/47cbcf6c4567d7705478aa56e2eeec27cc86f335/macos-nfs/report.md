# branch-calls — 2026-12-25

**15 of 15 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, 4-PR NFS #1483+#1448+#1467+#1466, layerfs-project#423), not the Linux reference host.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row. Each time is one CLI call, start to exit, every page of it for list calls.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-store-calls` / `branch-calls`, spec [layerfs-project#222](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/222) |
| LayerFS | `47cbcf6c4567d7705478aa56e2eeec27cc86f335`; CLI `229729bb007af4109bf3412d1f1f9dc6d0f1271e28e11ac050878aa07815e751`, daemon `158edbbabbbecb440bfd207325751a246645135c364e4e64416a421a7b09eed9`; `release` build; 4-PR NFS evaluation merge of `068bba1d61` + `#1483` (`845fac55f4`) + `#1448` (`4f6902f289`) + `#1467` (`83249e7d71`) + `#1466` (`2198ec9d8b`) ([layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423)) |
| Store | SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) (native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`))) |
| Host load | 1-minute load average 4.08 → 2.77 |
| Free disk | host 94.2 GB → 94.2 GB |
| Wall time | 132.7 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `3b067b9` (`mac/native-runner` native macOS harness); `python3 fs-store-calls/branch-calls/src/run.py --env env-nfs4.json` |

## Results

| Case | Call | Size | Call ms | Pages |
| --- | --- | --- | ---: | ---: |
| B1 | `branch fork s/p new main` | N=1 | 6.5 | 1 |
| B1 | `branch fork s/p new main` | N=100 | 6.0 | 1 |
| B1 | `branch fork s/p new main` | N=1000 | 6.5 | 1 |
| B3 | `branch publish s/p b1` | N=1 | 11.2 | 1 |
| B3 | `branch publish s/p b1` | N=100 | 8.3 | 1 |
| B3 | `branch publish s/p b1` | N=1000 | 8.9 | 1 |
| B5 | `branch list s/p` | N=1 | 7.3 | 1 |
| B5 | `branch list s/p` | N=100 | 13.1 | 2 |
| B5 | `branch list s/p` | N=1000 | 72.5 | 11 |
| B6 | `branch remove s/p b2` | N=1 | 12.8 | 1 |
| B6 | `branch remove s/p b2` | N=100 | 7.8 | 1 |
| B6 | `branch remove s/p b2` | N=1000 | 8.0 | 1 |
| B7 | `branch get s/p b1` | N=1 | 6.2 | 1 |
| B7 | `branch get s/p b1` | N=100 | 6.1 | 1 |
| B7 | `branch get s/p b1` | N=1000 | 6.6 | 1 |

### By size

A time grows with size only when the largest is more than 2× the smallest **and** more than 5 ms slower.

| Case | N=1 | N=100 | N=1000 | Grows with size? | Expected |
| --- | ---: | ---: | ---: | --- | --- |
| B1 | 6.5 | 6.0 | 6.5 | no | flat |
| B3 | 11.2 | 8.3 | 8.9 | no | flat |
| B5 | 7.3 | 13.1 | 72.5 | yes | grows with N only |
| B6 | 12.8 | 7.8 | 8.0 | no | flat |
| B7 | 6.2 | 6.1 | 6.6 | no | flat |

## Observations

- B1 across N=1/100/1000: 6.5 / 6.0 / 6.5 ms (grows: no; expected: flat).
- B3 across N=1/100/1000: 11.2 / 8.3 / 8.9 ms (grows: no; expected: flat).
- B5 across N=1/100/1000: 7.3 / 13.1 / 72.5 ms (grows: yes; expected: grows with N only).
- B6 across N=1/100/1000: 12.8 / 7.8 / 8.0 ms (grows: no; expected: flat).
- B7 across N=1/100/1000: 6.2 / 6.1 / 6.6 ms (grows: no; expected: flat).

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
