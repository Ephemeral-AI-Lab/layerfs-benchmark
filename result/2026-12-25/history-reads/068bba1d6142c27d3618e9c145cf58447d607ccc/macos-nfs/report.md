# history-reads — 2026-12-25

**18 of 18 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, upstream main, layerfs-project#423), not the Linux reference host.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row. Each time is one CLI call, start to exit, every page of it for list calls.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-store-calls` / `history-reads`, spec [layerfs-project#222](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/222) |
| LayerFS | `068bba1d6142c27d3618e9c145cf58447d607ccc`; CLI `7f967a00fd08b64c44160d1e19f1d7f8eddca29a1c1b82bf40865014f00860ab`, daemon `ec271a67e0cc2a4ae7625db8948241e4ba1d743b15dc4ed0b5a503fb6bafc63f`; `release` build; `Ephemeral-AI-Lab/layerfs` `main` ([layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423)) |
| Store | SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) (native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`))) |
| Host load | 1-minute load average 3.54 → 2.55 |
| Free disk | host 96.3 GB → 96.3 GB |
| Wall time | 87.6 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `3b067b9` (`mac/native-runner` native macOS harness); `python3 fs-store-calls/history-reads/src/run.py --env env-upstream.json` |

## Results

| Case | Call | Size | Call ms | Pages |
| --- | --- | --- | ---: | ---: |
| H3 | `commit list s/p lane` | D=10 | 6.5 | 1 |
| H3 | `commit list s/p lane` | D=100 | 14.4 | 2 |
| H3 | `commit list s/p lane` | D=1000 | 97.9 | 13 |
| H4 | `commit diff s/p lane --from <first>` | D=10 | 13.1 | 1 |
| H4 | `commit diff s/p lane --from <first>` | D=100 | 60.4 | 4 |
| H4 | `commit diff s/p lane --from <first>` | D=1000 | 150.4 | 11 |
| H5 | `file history s/p lane <hot file>` | D=10 | 10.5 | 1 |
| H5 | `file history s/p lane <hot file>` | D=100 | 42.5 | 1 |
| H5 | `file history s/p lane <hot file>` | D=1000 | 393.9 | 3 |
| H6 | `file read s/p lane <file> --at <first>` | D=10 | 7.4 | 1 |
| H6 | `file read s/p lane <file> --at <first>` | D=100 | 6.6 | 1 |
| H6 | `file read s/p lane <file> --at <first>` | D=1000 | 7.3 | 1 |
| H7 | `commit get s/p <first>` | D=10 | 5.9 | 1 |
| H7 | `commit get s/p <first>` | D=100 | 7.1 | 1 |
| H7 | `commit get s/p <first>` | D=1000 | 6.8 | 1 |
| H8 | `file blame s/p lane <hot file>` | D=10 | 11.0 | 1 |
| H8 | `file blame s/p lane <hot file>` | D=100 | 42.0 | 1 |
| H8 | `file blame s/p lane <hot file>` | D=1000 | 371.2 | 1 |

### By size

A time grows with size only when the largest is more than 2× the smallest **and** more than 5 ms slower.

| Case | D=10 | D=100 | D=1000 | Grows with size? | Expected |
| --- | ---: | ---: | ---: | --- | --- |
| H3 | 6.5 | 14.4 | 97.9 | yes | grows with D, no faster |
| H4 | 13.1 | 60.4 | 150.4 | yes | grows with files changed, not with D |
| H5 | 10.5 | 42.5 | 393.9 | yes | grows with hot file edits only |
| H6 | 7.4 | 6.6 | 7.3 | no | flat |
| H7 | 5.9 | 7.1 | 6.8 | no | flat |
| H8 | 11.0 | 42.0 | 371.2 | yes | grows with hot file edits only |

## Observations

- H3 across D=10/100/1000: 6.5 / 14.4 / 97.9 ms (grows: yes; expected: grows with D, no faster).
- H4 across D=10/100/1000: 13.1 / 60.4 / 150.4 ms (grows: yes; expected: grows with files changed, not with D).
- H5 across D=10/100/1000: 10.5 / 42.5 / 393.9 ms (grows: yes; expected: grows with hot file edits only).
- H6 across D=10/100/1000: 7.4 / 6.6 / 7.3 ms (grows: no; expected: flat).
- H7 across D=10/100/1000: 5.9 / 7.1 / 6.8 ms (grows: no; expected: flat).
- H8 across D=10/100/1000: 11.0 / 42.0 / 371.2 ms (grows: yes; expected: grows with hot file edits only).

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
