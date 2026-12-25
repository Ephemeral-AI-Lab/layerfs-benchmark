# mdtest — 2026-12-25

**2 of 2 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, 4-PR NFS #1483+#1448+#1467+#1466, layerfs-project#423), not the Linux reference host.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-basic` / `mdtest`, spec [layerfs-project#223](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/223) |
| LayerFS | `47cbcf6c4567d7705478aa56e2eeec27cc86f335`; CLI `229729bb007af4109bf3412d1f1f9dc6d0f1271e28e11ac050878aa07815e751`, daemon `158edbbabbbecb440bfd207325751a246645135c364e4e64416a421a7b09eed9`; `release` build; 4-PR NFS evaluation merge of `068bba1d61` + `#1483` (`845fac55f4`) + `#1448` (`4f6902f289`) + `#1467` (`83249e7d71`) + `#1466` (`2198ec9d8b`) ([layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423)) |
| Image | none (native `macos-host` host-process Sandbox; no container image) |
| Machine | native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Store | SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Host load | 1-minute load average 1.65 → 1.52 |
| Free disk | host 92.5 GB → 92.5 GB |
| Wall time | 3.4 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `3b067b9` (`mac/native-runner` native macOS harness); `python3 fs-basic/mdtest/src/run.py --env env-nfs4.json` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| M01 | 512 files | 46.7 | 1582.0 | 14.1 | 19.7 |
| M02 | 512 dirs | 43.9 | 1433.1 | 15.3 | 20.9 |

### Tool figures

| Case | Figure | Value |
| --- | --- | ---: |
| M01 | File creation ops/s | 2087.1 ops/s |
| M01 | File stat ops/s | 442142.0 ops/s |
| M01 | File removal ops/s | 3991.2 ops/s |
| M02 | Directory creation ops/s | 2340.2 ops/s |
| M02 | Directory stat ops/s | 404118.1 ops/s |
| M02 | Directory removal ops/s | 4768.1 ops/s |

## Observations

- M01 (512 files): Exec 1582.0 ms, Commit 14.1 ms; File creation ops/s: 2087.1 ops/s, File stat ops/s: 442142.0 ops/s, File removal ops/s: 3991.2 ops/s.
- M02 (512 dirs): Exec 1433.1 ms, Commit 15.3 ms; Directory creation ops/s: 2340.2 ops/s, Directory stat ops/s: 404118.1 ops/s, Directory removal ops/s: 4768.1 ops/s.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Machine: native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)); timings are diagnostics with uncontrolled caches (INELIGIBLE).
- OpenMPI single-rank (`-np 1`) execution on native host.
- Persistence & comparison context: SQLite `normal` profile (`WAL`, `synchronous=NORMAL`), `Durable: NOT_RUN` (disabled by owner until explicit reauthorization), `n=1` per row; part of the 3-arm macOS native NFS comparison (`upstream` `068bba1d61` vs 4-PR `47cbcf6c45` vs archived 14-PR `00e4ede46e`) summarized in [layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423).

## Cleanup

COMPLETE
