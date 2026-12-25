# smallfile — 2026-12-25

**5 of 5 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, upstream main, layerfs-project#423), not the Linux reference host.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-basic` / `smallfile`, spec [layerfs-project#223](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/223) |
| LayerFS | `068bba1d6142c27d3618e9c145cf58447d607ccc`; CLI `7f967a00fd08b64c44160d1e19f1d7f8eddca29a1c1b82bf40865014f00860ab`, daemon `ec271a67e0cc2a4ae7625db8948241e4ba1d743b15dc4ed0b5a503fb6bafc63f`; `release` build; `Ephemeral-AI-Lab/layerfs` `main` ([layerfs-project#423](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/423)) |
| Image | none (native `macos-host` host-process Sandbox; no container image) |
| Machine | native `macos-host` (Apple M2, 8 CPUs / 16 GiB, macOS 27.2.1 (26B131), arm64; NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Store | SQLite, `normal` profile, on `macos-host` (NFS fallback route (`LAYERFS_MACOS_ROUTE=nfs`)) |
| Host load | 1-minute load average 2.42 → 3.14 |
| Free disk | host 96.0 GB → 96.0 GB |
| Wall time | 20.2 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `3b067b9` (`mac/native-runner` native macOS harness); `python3 fs-basic/smallfile/src/run.py --env env-upstream.json` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| L01 | create | 66.1 | 3835.7 | 39.9 | 30.0 |
| L02 | read | 58.6 | 3706.6 | 19.8 | 29.4 |
| L03 | stat | 57.2 | 3670.2 | 20.1 | 26.6 |
| L04 | rename | 59.0 | 3843.2 | 26.1 | 27.9 |
| L05 | delete | 61.2 | 3728.4 | 25.7 | 20.4 |

### Tool figures

| Case | Figure | Value |
| --- | --- | ---: |
| L01 | smallfile files/s | 2488.6 files/s |
| L02 | smallfile files/s | 6482.0 files/s |
| L03 | smallfile files/s | 14318.1 files/s |
| L04 | smallfile files/s | 2292.6 files/s |
| L05 | smallfile files/s | 5073.8 files/s |

## Observations

- L01 (create): Exec 3835.7 ms, Commit 39.9 ms, 2488.6 files/s.
- L02 (read): Exec 3706.6 ms, Commit 19.8 ms, 6482.0 files/s.
- L03 (stat): Exec 3670.2 ms, Commit 20.1 ms, 14318.1 files/s.
- L04 (rename): Exec 3843.2 ms, Commit 26.1 ms, 2292.6 files/s.
- L05 (delete): Exec 3728.4 ms, Commit 25.7 ms, 5073.8 files/s.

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
