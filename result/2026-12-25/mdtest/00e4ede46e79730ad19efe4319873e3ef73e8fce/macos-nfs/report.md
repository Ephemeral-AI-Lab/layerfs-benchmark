# mdtest — 2026-12-25

**2 of 2 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, archived 14-PR legacy, layerfs-project#423), not the Linux reference host.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-basic` / `mdtest`, spec [layerfs-project#223](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/223) |
| LayerFS | `00e4ede46e79730ad19efe4319873e3ef73e8fce`; CLI `a77ed428e7946fe7342bdb495c05e2b3f4334d9d6eadfc637f3f82f2b308d2b6`, daemon `63a010aee1c28f65828d32c916fe8c31da5aaa17d5bdec00d49b39158350d1de`; `release` build; archived 14-PR branch `jiangkoumo/layerfs:mac-nfs-wave1-legacy` ([layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423)) |
| Image | none (native `macos-host` host-process Sandbox; no container image) |
| Machine | native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Store | SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Host load | 1-minute load average 1.97 → 2.05 |
| Free disk | host 89.1 GB → 89.1 GB |
| Wall time | 3.5 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `3b067b9` (`mac/native-runner` native macOS harness); `python3 fs-basic/mdtest/src/run.py --env env-legacy.json` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| M01 | 512 files | 41.8 | 1648.0 | 12.7 | 18.2 |
| M02 | 512 dirs | 43.4 | 1467.7 | 12.2 | 18.7 |

### Tool figures

| Case | Figure | Value |
| --- | --- | ---: |
| M01 | File creation ops/s | 1940.1 ops/s |
| M01 | File stat ops/s | 442597.6 ops/s |
| M01 | File removal ops/s | 3368.8 ops/s |
| M02 | Directory creation ops/s | 2201.6 ops/s |
| M02 | Directory stat ops/s | 470526.7 ops/s |
| M02 | Directory removal ops/s | 4061.1 ops/s |

## Observations

- M01 (512 files): Exec 1648.0 ms, Commit 12.7 ms; File creation ops/s: 1940.1 ops/s, File stat ops/s: 442597.6 ops/s, File removal ops/s: 3368.8 ops/s.
- M02 (512 dirs): Exec 1467.7 ms, Commit 12.2 ms; Directory creation ops/s: 2201.6 ops/s, Directory stat ops/s: 470526.7 ops/s, Directory removal ops/s: 4061.1 ops/s.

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
