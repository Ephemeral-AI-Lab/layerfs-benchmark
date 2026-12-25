# history-reads — 2026-12-25

**18 of 18 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, archived 14-PR legacy, layerfs-project#423), not the Linux reference host.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row. Each time is one CLI call, start to exit, every page of it for list calls.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-store-calls` / `history-reads`, spec [layerfs-project#222](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/222) |
| LayerFS | `00e4ede46e79730ad19efe4319873e3ef73e8fce`; CLI `a77ed428e7946fe7342bdb495c05e2b3f4334d9d6eadfc637f3f82f2b308d2b6`, daemon `63a010aee1c28f65828d32c916fe8c31da5aaa17d5bdec00d49b39158350d1de`; `release` build; archived 14-PR branch `jiangkoumo/layerfs:mac-nfs-wave1-legacy` ([layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423)) |
| Store | SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) (native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`))) |
| Host load | 1-minute load average 2.80 → 4.74 |
| Free disk | host 89.4 GB → 89.4 GB |
| Wall time | 112.0 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `3b067b9` (`mac/native-runner` native macOS harness); `python3 fs-store-calls/history-reads/src/run.py --env env-legacy.json` |

## Results

| Case | Call | Size | Call ms | Pages |
| --- | --- | --- | ---: | ---: |
| H3 | `commit list s/p lane` | D=10 | 7.3 | 1 |
| H3 | `commit list s/p lane` | D=100 | 14.2 | 2 |
| H3 | `commit list s/p lane` | D=1000 | 97.6 | 13 |
| H4 | `commit diff s/p lane --from <first>` | D=10 | 15.9 | 1 |
| H4 | `commit diff s/p lane --from <first>` | D=100 | 70.5 | 4 |
| H4 | `commit diff s/p lane --from <first>` | D=1000 | 177.4 | 11 |
| H5 | `file history s/p lane <hot file>` | D=10 | 12.6 | 1 |
| H5 | `file history s/p lane <hot file>` | D=100 | 54.0 | 1 |
| H5 | `file history s/p lane <hot file>` | D=1000 | 495.6 | 3 |
| H6 | `file read s/p lane <file> --at <first>` | D=10 | 7.0 | 1 |
| H6 | `file read s/p lane <file> --at <first>` | D=100 | 7.0 | 1 |
| H6 | `file read s/p lane <file> --at <first>` | D=1000 | 7.4 | 1 |
| H7 | `commit get s/p <first>` | D=10 | 6.2 | 1 |
| H7 | `commit get s/p <first>` | D=100 | 6.3 | 1 |
| H7 | `commit get s/p <first>` | D=1000 | 6.7 | 1 |
| H8 | `file blame s/p lane <hot file>` | D=10 | 11.6 | 1 |
| H8 | `file blame s/p lane <hot file>` | D=100 | 51.6 | 1 |
| H8 | `file blame s/p lane <hot file>` | D=1000 | 464.6 | 1 |

### By size

A time grows with size only when the largest is more than 2× the smallest **and** more than 5 ms slower.

| Case | D=10 | D=100 | D=1000 | Grows with size? | Expected |
| --- | ---: | ---: | ---: | --- | --- |
| H3 | 7.3 | 14.2 | 97.6 | yes | grows with D, no faster |
| H4 | 15.9 | 70.5 | 177.4 | yes | grows with files changed, not with D |
| H5 | 12.6 | 54.0 | 495.6 | yes | grows with hot file edits only |
| H6 | 7.0 | 7.0 | 7.4 | no | flat |
| H7 | 6.2 | 6.3 | 6.7 | no | flat |
| H8 | 11.6 | 51.6 | 464.6 | yes | grows with hot file edits only |

## Observations

- H3 across D=10/100/1000: 7.3 / 14.2 / 97.6 ms (grows: yes; expected: grows with D, no faster).
- H4 across D=10/100/1000: 15.9 / 70.5 / 177.4 ms (grows: yes; expected: grows with files changed, not with D).
- H5 across D=10/100/1000: 12.6 / 54.0 / 495.6 ms (grows: yes; expected: grows with hot file edits only).
- H6 across D=10/100/1000: 7.0 / 7.0 / 7.4 ms (grows: no; expected: flat).
- H7 across D=10/100/1000: 6.2 / 6.3 / 6.7 ms (grows: no; expected: flat).
- H8 across D=10/100/1000: 11.6 / 51.6 / 464.6 ms (grows: yes; expected: grows with hot file edits only).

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
