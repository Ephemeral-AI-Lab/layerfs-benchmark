# history-reads — 2026-12-25

**18 of 18 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, 4-PR NFS #1483+#1448+#1467+#1466, layerfs-project#423), not the Linux reference host.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row. Each time is one CLI call, start to exit, every page of it for list calls.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-store-calls` / `history-reads`, spec [layerfs-project#222](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/222) |
| LayerFS | `47cbcf6c4567d7705478aa56e2eeec27cc86f335`; CLI `229729bb007af4109bf3412d1f1f9dc6d0f1271e28e11ac050878aa07815e751`, daemon `158edbbabbbecb440bfd207325751a246645135c364e4e64416a421a7b09eed9`; `release` build; 4-PR NFS evaluation merge of `068bba1d61` + `#1483` (`845fac55f4`) + `#1448` (`4f6902f289`) + `#1467` (`83249e7d71`) + `#1466` (`2198ec9d8b`) ([layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423)) |
| Store | SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) (native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`))) |
| Host load | 1-minute load average 2.63 → 3.25 |
| Free disk | host 92.9 GB → 92.9 GB |
| Wall time | 87.5 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `3b067b9` (`mac/native-runner` native macOS harness); `python3 fs-store-calls/history-reads/src/run.py --env env-nfs4.json` |

## Results

| Case | Call | Size | Call ms | Pages |
| --- | --- | --- | ---: | ---: |
| H3 | `commit list s/p lane` | D=10 | 6.8 | 1 |
| H3 | `commit list s/p lane` | D=100 | 16.7 | 2 |
| H3 | `commit list s/p lane` | D=1000 | 97.9 | 13 |
| H4 | `commit diff s/p lane --from <first>` | D=10 | 12.5 | 1 |
| H4 | `commit diff s/p lane --from <first>` | D=100 | 60.0 | 4 |
| H4 | `commit diff s/p lane --from <first>` | D=1000 | 148.1 | 11 |
| H5 | `file history s/p lane <hot file>` | D=10 | 10.5 | 1 |
| H5 | `file history s/p lane <hot file>` | D=100 | 41.8 | 1 |
| H5 | `file history s/p lane <hot file>` | D=1000 | 428.7 | 3 |
| H6 | `file read s/p lane <file> --at <first>` | D=10 | 6.6 | 1 |
| H6 | `file read s/p lane <file> --at <first>` | D=100 | 6.9 | 1 |
| H6 | `file read s/p lane <file> --at <first>` | D=1000 | 7.1 | 1 |
| H7 | `commit get s/p <first>` | D=10 | 6.4 | 1 |
| H7 | `commit get s/p <first>` | D=100 | 6.4 | 1 |
| H7 | `commit get s/p <first>` | D=1000 | 6.6 | 1 |
| H8 | `file blame s/p lane <hot file>` | D=10 | 10.7 | 1 |
| H8 | `file blame s/p lane <hot file>` | D=100 | 42.0 | 1 |
| H8 | `file blame s/p lane <hot file>` | D=1000 | 379.3 | 1 |

### By size

A time grows with size only when the largest is more than 2× the smallest **and** more than 5 ms slower.

| Case | D=10 | D=100 | D=1000 | Grows with size? | Expected |
| --- | ---: | ---: | ---: | --- | --- |
| H3 | 6.8 | 16.7 | 97.9 | yes | grows with D, no faster |
| H4 | 12.5 | 60.0 | 148.1 | yes | grows with files changed, not with D |
| H5 | 10.5 | 41.8 | 428.7 | yes | grows with hot file edits only |
| H6 | 6.6 | 6.9 | 7.1 | no | flat |
| H7 | 6.4 | 6.4 | 6.6 | no | flat |
| H8 | 10.7 | 42.0 | 379.3 | yes | grows with hot file edits only |

## Observations

- H3 across D=10/100/1000: 6.8 / 16.7 / 97.9 ms (grows: yes; expected: grows with D, no faster).
- H4 across D=10/100/1000: 12.5 / 60.0 / 148.1 ms (grows: yes; expected: grows with files changed, not with D).
- H5 across D=10/100/1000: 10.5 / 41.8 / 428.7 ms (grows: yes; expected: grows with hot file edits only).
- H6 across D=10/100/1000: 6.6 / 6.9 / 7.1 ms (grows: no; expected: flat).
- H7 across D=10/100/1000: 6.4 / 6.4 / 6.6 ms (grows: no; expected: flat).
- H8 across D=10/100/1000: 10.7 / 42.0 / 379.3 ms (grows: yes; expected: grows with hot file edits only).

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Machine: native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)); Store: SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)); all times are diagnostics with uncontrolled caches (INELIGIBLE).
- D=1000 rows declare up to 300 s Store preparation budget before timed calls.
- Persistence & comparison context: SQLite `normal` profile (`WAL`, `synchronous=NORMAL`), `Durable: NOT_RUN` (disabled by owner until explicit reauthorization), `n=1` per row; part of the 3-arm macOS native NFS comparison (`upstream` `068bba1d61` vs 4-PR `47cbcf6c45` vs archived 14-PR `00e4ede46e`) summarized in [layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423).

## Cleanup

COMPLETE
