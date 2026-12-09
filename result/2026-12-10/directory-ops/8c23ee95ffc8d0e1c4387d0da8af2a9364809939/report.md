# directory-ops — 2026-12-10

**3 of 3 rows ran; none failed; all times are diagnostics; macOS host (Apple M3 Max, Docker Desktop), not the reference machine.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-workspace-one-shot` / `directory-ops`, spec [layerfs-project#219](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/219) |
| LayerFS | `8c23ee95ffc8d0e1c4387d0da8af2a9364809939`; CLI `468b9865ec6e6cf88ecb479c4b0ea54a87eb24fc2b7d33d943e3665000cd5dc4`; daemon `8fad38496c918150c6492fc6022b9962ca532c0d8c420a4eb65c39082301654f`; bundle `4a8b807406468ce03fc760084f21653ea6877754791b66ae553abf55e1201f3d`; `release` build |
| Image | `layerfs-bench:v2`, Id `sha256:f05c0ed2ffa1333357bdd6230516a12f4d82122a5d45d5077c6dd9b26d67b3ba`, recipe at `8087786` (unchanged at `10b1226`), built on this Mac for arm64 on 2026-12-05 |
| Machine | built-in `docker` in Docker Desktop 29.5.2 on an Apple M3 Max Mac (arm64 Linux VM, 14 CPUs / 11.7 GiB, shared with other running containers; the CLI runs on macOS 26.4.1) |
| Store | SQLite, `normal` profile, on the `docker` machine |
| Host load | 1-minute load average 7.20 → 6.78 |
| Free disk | host 216.6 GB → 216.8 GB; Docker 201.8 GiB → 201.9 GiB |
| Wall time | 7.2 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `10b1226`; `python3 fs-workspace-one-shot/directory-ops/src/run.py --env env.json` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| N1 | 10k files | 48.7 | 23.6 | 21.4 | 16.1 |
| N2 | 10k files | 43.8 | 2120.3 | 502.5 | 16.9 |
| N3 | 50 levels | 41.2 | 34.8 | 29.3 | 18.2 |

## Observations

- N1 (`mv tree tree2`, 10k files): Exec 23.6 ms, Commit 21.4 ms, Unmount 16.1 ms.
- N2 (`rm -rf tree`, 10k files): Exec 2120.3 ms, Commit 502.5 ms, Unmount 16.9 ms.
- N3 (50-level `mkdir -p` + 4 KiB leaf): Exec 34.8 ms, Commit 29.3 ms, Unmount 18.2 ms.
- Host: the CLI runs on macOS and the `docker` machine in Docker Desktop's Linux VM on an Apple M3 Max, which other containers shared during the run (load above). The 2026-12-02 and 2026-12-03 reports ran on x86_64 WSL2 with 24 CPUs at load about 1. Compare these times with other runs on this Mac, not with that host.
- Per-call cost on this host: each timed CLI call carries about 9 ms the Linux host did not: about 7 ms to start `layerfs` on macOS (`/usr/bin/true` takes 3 ms) and 1.5–2.5 ms to connect through Docker Desktop's forwarded port, measured with `LAYERFS_TRACE` at this build. Calls that take a few ms on Linux (Commit, Unmount, one-page reads) are 2–5× the reference for this reason alone.
- N1 and N3 differ from the 2026-12-02 SQLite report (`c85cef55`) by the per-call cost only. N2 (delete a 10k-file directory) Exec is 0.9× (2.36 → 2.12 s) and Commit 1.0× (493 → 503 ms).

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Machine: built-in `docker` in Docker Desktop 29.5.2 on an Apple M3 Max Mac (arm64 Linux VM, 14 CPUs / 11.7 GiB, shared with other running containers; the CLI runs on macOS 26.4.1) (`layerfs-bench:v2` image); timings are diagnostics with uncontrolled caches (INELIGIBLE).
- One sample per row on independent Stores; no plain-directory reference rows per #219.
- Host: macOS on Apple silicon with Docker Desktop, not the x86_64 WSL2 reference host; load average 4.0–10.3 during the run from other containers. Comparisons with the 2026-12-02/03 reports are whole-call figures across two hosts, not a same-machine comparison.

## Cleanup

COMPLETE
