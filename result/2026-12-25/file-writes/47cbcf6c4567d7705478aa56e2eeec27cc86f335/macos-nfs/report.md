# file-writes — 2026-12-25

**10 of 10 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, 4-PR NFS #1483+#1448+#1467+#1466, layerfs-project#423), not the Linux reference host.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row. Each time is one CLI call, start to exit, every page of it for list calls.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-store-calls` / `file-writes`, spec [layerfs-project#222](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/222) |
| LayerFS | `47cbcf6c4567d7705478aa56e2eeec27cc86f335`; CLI `229729bb007af4109bf3412d1f1f9dc6d0f1271e28e11ac050878aa07815e751`, daemon `158edbbabbbecb440bfd207325751a246645135c364e4e64416a421a7b09eed9`; `release` build; 4-PR NFS evaluation merge of `068bba1d61` + `#1483` (`845fac55f4`) + `#1448` (`4f6902f289`) + `#1467` (`83249e7d71`) + `#1466` (`2198ec9d8b`) ([layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423)) |
| Store | SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) (native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`))) |
| Host load | 1-minute load average 2.94 → 2.86 |
| Free disk | host 92.9 GB → 92.9 GB |
| Wall time | 7.8 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `3b067b9` (`mac/native-runner` native macOS harness); `python3 fs-store-calls/file-writes/src/run.py --env env-nfs4.json` |

## Results

| Case | Call | Size | Call ms | Pages |
| --- | --- | --- | ---: | ---: |
| FW1 | `file write s/p lane /new.txt (4 KiB stdin)` | 10k | 15.4 | 1 |
| FW2 | `file edit s/p lane /d000/f001.py --old-string S --new-string S2` | 10k | 11.8 | 1 |
| FW3 | `file edit s/p lane /big.txt --old-string S --new-string S2` | 10k | 630.7 | 1 |
| FW4 | `file rm s/p lane /d000/f001.py` | 10k | 16.5 | 1 |
| FW5 | `file rm s/p lane /bulk --recursive` | 10k | 69.6 | 1 |
| FW6 | `file mkdir s/p lane /p1/.../p50` | 10k | 19.5 | 1 |
| FW7 | `file mv s/p lane /d000/f001.py /d000/f001_moved.py` | 10k | 11.3 | 1 |
| FW8 | `file mv s/p lane /bulk /bulk2` | 10k | 11.1 | 1 |
| FW9 | `file cp s/p lane /bulk /bulk3` | 10k | 85.0 | 1 |
| FW10 | `file apply s/p lane --from changes.json (100 changes)` | 10k | 45.4 | 1 |

### Pairs

| Pair | First | Second | Ratio | What it shows |
| --- | ---: | ---: | ---: | --- |
| FW2 / FW3 | 11.8 | 630.7 | 0.02× | an edit in a 100 MiB file against one in a small file |
| FW4 / FW5 | 16.5 | 69.6 | 0.24× | removing a 1,000-file folder against one file |
| FW7 / FW8 | 11.3 | 11.1 | 1.01× | moving a 1,000-file folder against one file |

## Observations

- FW3 (100 MiB `big.txt` edit) 630.7 ms vs FW2 (small file edit) 11.8 ms (53.39×).
- 1,000-file `bulk/` operations: FW5 (`rm --recursive`) 69.6 ms vs FW4 (single `rm`) 16.5 ms (4.22×); FW8 (`mv`) 11.1 ms vs FW7 11.3 ms (0.99×); FW9 (`cp`) 85.0 ms.
- FW10 (100-change `file apply`): 45.4 ms; FW1 (4 KiB stdin `file write`): 15.4 ms; FW6 (50-level `mkdir`): 19.5 ms.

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
