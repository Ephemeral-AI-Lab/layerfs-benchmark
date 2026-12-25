# smallfile — 2026-12-25

**5 of 5 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, 4-PR NFS #1483+#1448+#1467+#1466, layerfs-project#423), not the Linux reference host.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-basic` / `smallfile`, spec [layerfs-project#223](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/223) |
| LayerFS | `47cbcf6c4567d7705478aa56e2eeec27cc86f335`; CLI `229729bb007af4109bf3412d1f1f9dc6d0f1271e28e11ac050878aa07815e751`, daemon `158edbbabbbecb440bfd207325751a246645135c364e4e64416a421a7b09eed9`; `release` build; 4-PR NFS evaluation merge of `068bba1d61` + `#1483` (`845fac55f4`) + `#1448` (`4f6902f289`) + `#1467` (`83249e7d71`) + `#1466` (`2198ec9d8b`) ([layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423)) |
| Image | none (native `macos-host` host-process Sandbox; no container image) |
| Machine | native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Store | SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Host load | 1-minute load average 1.48 → 1.83 |
| Free disk | host 92.5 GB → 92.5 GB |
| Wall time | 19.9 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `3b067b9` (`mac/native-runner` native macOS harness); `python3 fs-basic/smallfile/src/run.py --env env-nfs4.json` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| L01 | create | 43.2 | 3839.9 | 38.4 | 25.7 |
| L02 | read | 43.7 | 3706.6 | 16.4 | 20.2 |
| L03 | stat | 45.7 | 3667.2 | 21.2 | 19.4 |
| L04 | rename | 45.0 | 3841.5 | 27.1 | 21.8 |
| L05 | delete | 45.1 | 3729.8 | 24.8 | 16.8 |

### Tool figures

| Case | Figure | Value |
| --- | --- | ---: |
| L01 | smallfile files/s | 2445.4 files/s |
| L02 | smallfile files/s | 6771.5 files/s |
| L03 | smallfile files/s | 16848.8 files/s |
| L04 | smallfile files/s | 2381.9 files/s |
| L05 | smallfile files/s | 4962.5 files/s |

## Observations

- L01 (create): Exec 3839.9 ms, Commit 38.4 ms, 2445.4 files/s.
- L02 (read): Exec 3706.6 ms, Commit 16.4 ms, 6771.5 files/s.
- L03 (stat): Exec 3667.2 ms, Commit 21.2 ms, 16848.8 files/s.
- L04 (rename): Exec 3841.5 ms, Commit 27.1 ms, 2381.9 files/s.
- L05 (delete): Exec 3729.8 ms, Commit 24.8 ms, 4962.5 files/s.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Machine: native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)); timings are diagnostics with uncontrolled caches (INELIGIBLE).
- L02–L05 starting state generated once with the exact L01 `smallfile` create parameters and imported into each row's own fresh Store.
- Persistence & comparison context: SQLite `normal` profile (`WAL`, `synchronous=NORMAL`), `Durable: NOT_RUN` (disabled by owner until explicit reauthorization), `n=1` per row; part of the 3-arm macOS native NFS comparison (`upstream` `068bba1d61` vs 4-PR `47cbcf6c45` vs archived 14-PR `00e4ede46e`) summarized in [layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423).

## Cleanup

COMPLETE
