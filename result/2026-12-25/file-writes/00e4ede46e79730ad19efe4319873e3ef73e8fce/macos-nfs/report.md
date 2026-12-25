# file-writes — 2026-12-25

**10 of 10 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, archived 14-PR legacy, layerfs-project#423), not the Linux reference host.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row. Each time is one CLI call, start to exit, every page of it for list calls.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-store-calls` / `file-writes`, spec [layerfs-project#222](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/222) |
| LayerFS | `00e4ede46e79730ad19efe4319873e3ef73e8fce`; CLI `a77ed428e7946fe7342bdb495c05e2b3f4334d9d6eadfc637f3f82f2b308d2b6`, daemon `63a010aee1c28f65828d32c916fe8c31da5aaa17d5bdec00d49b39158350d1de`; `release` build; archived 14-PR branch `jiangkoumo/layerfs:mac-nfs-wave1-legacy` ([layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423)) |
| Store | SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) (native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`))) |
| Host load | 1-minute load average 3.06 → 3.11 |
| Free disk | host 89.4 GB → 89.4 GB |
| Wall time | 8.5 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `3b067b9` (`mac/native-runner` native macOS harness); `python3 fs-store-calls/file-writes/src/run.py --env env-legacy.json` |

## Results

| Case | Call | Size | Call ms | Pages |
| --- | --- | --- | ---: | ---: |
| FW1 | `file write s/p lane /new.txt (4 KiB stdin)` | 10k | 17.1 | 1 |
| FW2 | `file edit s/p lane /d000/f001.py --old-string S --new-string S2` | 10k | 14.6 | 1 |
| FW3 | `file edit s/p lane /big.txt --old-string S --new-string S2` | 10k | 558.6 | 1 |
| FW4 | `file rm s/p lane /d000/f001.py` | 10k | 20.0 | 1 |
| FW5 | `file rm s/p lane /bulk --recursive` | 10k | 118.4 | 1 |
| FW6 | `file mkdir s/p lane /p1/.../p50` | 10k | 30.4 | 1 |
| FW7 | `file mv s/p lane /d000/f001.py /d000/f001_moved.py` | 10k | 13.7 | 1 |
| FW8 | `file mv s/p lane /bulk /bulk2` | 10k | 13.5 | 1 |
| FW9 | `file cp s/p lane /bulk /bulk3` | 10k | 169.4 | 1 |
| FW10 | `file apply s/p lane --from changes.json (100 changes)` | 10k | 54.0 | 1 |

### Pairs

| Pair | First | Second | Ratio | What it shows |
| --- | ---: | ---: | ---: | --- |
| FW2 / FW3 | 14.6 | 558.6 | 0.03× | an edit in a 100 MiB file against one in a small file |
| FW4 / FW5 | 20.0 | 118.4 | 0.17× | removing a 1,000-file folder against one file |
| FW7 / FW8 | 13.7 | 13.5 | 1.02× | moving a 1,000-file folder against one file |

## Observations

- FW3 (100 MiB `big.txt` edit) 558.6 ms vs FW2 (small file edit) 14.6 ms (38.26×).
- 1,000-file `bulk/` operations: FW5 (`rm --recursive`) 118.4 ms vs FW4 (single `rm`) 20.0 ms (5.92×); FW8 (`mv`) 13.5 ms vs FW7 13.7 ms (0.98×); FW9 (`cp`) 169.4 ms.
- FW10 (100-change `file apply`): 54.0 ms; FW1 (4 KiB stdin `file write`): 17.1 ms; FW6 (50-level `mkdir`): 30.4 ms.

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
