# file-writes — 2026-12-25

**10 of 10 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, upstream main, layerfs-project#423), not the Linux reference host.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row. Each time is one CLI call, start to exit, every page of it for list calls.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-store-calls` / `file-writes`, spec [layerfs-project#222](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/222) |
| LayerFS | `068bba1d6142c27d3618e9c145cf58447d607ccc`; CLI `7f967a00fd08b64c44160d1e19f1d7f8eddca29a1c1b82bf40865014f00860ab`, daemon `ec271a67e0cc2a4ae7625db8948241e4ba1d743b15dc4ed0b5a503fb6bafc63f`; `release` build; `Ephemeral-AI-Lab/layerfs` `main` ([layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423)) |
| Store | SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) (native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`))) |
| Host load | 1-minute load average 3.89 → 4.06 |
| Free disk | host 96.3 GB → 96.3 GB |
| Wall time | 7.6 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `3b067b9` (`mac/native-runner` native macOS harness); `python3 fs-store-calls/file-writes/src/run.py --env env-upstream.json` |

## Results

| Case | Call | Size | Call ms | Pages |
| --- | --- | --- | ---: | ---: |
| FW1 | `file write s/p lane /new.txt (4 KiB stdin)` | 10k | 15.6 | 1 |
| FW2 | `file edit s/p lane /d000/f001.py --old-string S --new-string S2` | 10k | 12.1 | 1 |
| FW3 | `file edit s/p lane /big.txt --old-string S --new-string S2` | 10k | 545.1 | 1 |
| FW4 | `file rm s/p lane /d000/f001.py` | 10k | 16.4 | 1 |
| FW5 | `file rm s/p lane /bulk --recursive` | 10k | 67.1 | 1 |
| FW6 | `file mkdir s/p lane /p1/.../p50` | 10k | 18.6 | 1 |
| FW7 | `file mv s/p lane /d000/f001.py /d000/f001_moved.py` | 10k | 12.1 | 1 |
| FW8 | `file mv s/p lane /bulk /bulk2` | 10k | 11.8 | 1 |
| FW9 | `file cp s/p lane /bulk /bulk3` | 10k | 85.4 | 1 |
| FW10 | `file apply s/p lane --from changes.json (100 changes)` | 10k | 42.7 | 1 |

### Pairs

| Pair | First | Second | Ratio | What it shows |
| --- | ---: | ---: | ---: | --- |
| FW2 / FW3 | 12.1 | 545.1 | 0.02× | an edit in a 100 MiB file against one in a small file |
| FW4 / FW5 | 16.4 | 67.1 | 0.24× | removing a 1,000-file folder against one file |
| FW7 / FW8 | 12.1 | 11.8 | 1.03× | moving a 1,000-file folder against one file |

## Observations

- FW3 (100 MiB `big.txt` edit) 545.1 ms vs FW2 (small file edit) 12.1 ms (44.95×).
- 1,000-file `bulk/` operations: FW5 (`rm --recursive`) 67.1 ms vs FW4 (single `rm`) 16.4 ms (4.10×); FW8 (`mv`) 11.8 ms vs FW7 12.1 ms (0.98×); FW9 (`cp`) 85.4 ms.
- FW10 (100-change `file apply`): 42.7 ms; FW1 (4 KiB stdin `file write`): 15.6 ms; FW6 (50-level `mkdir`): 18.6 ms.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Machine: native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)); Store: SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)); all times are diagnostics with uncontrolled caches (INELIGIBLE).
- Every row starts from its own independent Store (`10k` tree + 100 MiB `big.txt` + 1,000-file `bulk/`) and writes on `lane`.
- Persistence & comparison context: SQLite `normal` profile (`WAL`, `synchronous=NORMAL`), `Durable: NOT_RUN` (disabled by owner until explicit reauthorization), `n=1` per row; part of the 3-arm macOS native NFS comparison (`upstream` `068bba1d61` vs 4-PR `47cbcf6c45` vs archived 14-PR `00e4ede46e`) summarized in [layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423).

## Cleanup

COMPLETE
