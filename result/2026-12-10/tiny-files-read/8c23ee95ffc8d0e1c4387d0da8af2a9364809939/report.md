# tiny-files-read — 2026-12-10

**9 of 9 rows ran; none failed; all times are diagnostics; macOS host (Apple M3 Max, Docker Desktop), not the reference machine.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-workspace-one-shot` / `tiny-files-read`, spec [layerfs-project#219](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/219) |
| LayerFS | `8c23ee95ffc8d0e1c4387d0da8af2a9364809939`; CLI `468b9865ec6e6cf88ecb479c4b0ea54a87eb24fc2b7d33d943e3665000cd5dc4`; daemon `8fad38496c918150c6492fc6022b9962ca532c0d8c420a4eb65c39082301654f`; bundle `4a8b807406468ce03fc760084f21653ea6877754791b66ae553abf55e1201f3d`; `release` build |
| Image | `layerfs-bench:v2`, Id `sha256:f05c0ed2ffa1333357bdd6230516a12f4d82122a5d45d5077c6dd9b26d67b3ba`, recipe at `8087786` (unchanged at `10b1226`), built on this Mac for arm64 on 2026-12-05 |
| Machine | built-in `docker` in Docker Desktop 29.5.2 on an Apple M3 Max Mac (arm64 Linux VM, 14 CPUs / 11.7 GiB, shared with other running containers; the CLI runs on macOS 26.4.1) |
| Store | SQLite, `normal` profile, on the `docker` machine |
| Host load | 1-minute load average 6.97 → 6.82 |
| Free disk | host 218.3 GB → 217.9 GB; Docker 203.3 GiB → 202.9 GiB |
| Wall time | 89.0 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `10b1226`; `python3 fs-workspace-one-shot/tiny-files-read/src/run.py --env env.json` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| T1 | 1k | 43.4 | 131.5 | 20.6 | 14.6 |
| T1 | 10k | 46.4 | 1013.0 | 15.8 | 31.2 |
| T1 | 100k | 45.1 | 9278.8 | 15.9 | 154.1 |
| T2 | 1k | 40.3 | 236.3 | 20.5 | 19.7 |
| T2 | 10k | 36.1 | 2117.6 | 19.4 | 35.7 |
| T2 | 100k | 40.7 | 21253.5 | 17.0 | 120.2 |
| T3 | 1k | 37.9 | 96.4 | 10.3 | 13.3 |
| T3 | 10k | 43.6 | 728.6 | 21.0 | 34.1 |
| T3 | 100k | 44.4 | 7667.2 | 17.8 | 153.5 |

### By size

A time grows with size only when the largest is more than 2× the smallest **and** more than 5 ms slower.

| Case | Phase | 1k | 10k | 100k | Grows with size? |
| --- | --- | ---: | ---: | ---: | --- |
| T1 | Mount | 43.4 | 46.4 | 45.1 | no |
| T1 | Exec | 131.5 | 1013.0 | 9278.8 | yes |
| T1 | Commit | 20.6 | 15.8 | 15.9 | no |
| T1 | Unmount | 14.6 | 31.2 | 154.1 | yes |
| T2 | Mount | 40.3 | 36.1 | 40.7 | no |
| T2 | Exec | 236.3 | 2117.6 | 21253.5 | yes |
| T2 | Commit | 20.5 | 19.4 | 17.0 | no |
| T2 | Unmount | 19.7 | 35.7 | 120.2 | yes |
| T3 | Mount | 37.9 | 43.6 | 44.4 | no |
| T3 | Exec | 96.4 | 728.6 | 7667.2 | yes |
| T3 | Commit | 10.3 | 21.0 | 17.8 | yes |
| T3 | Unmount | 13.3 | 34.1 | 153.5 | yes |

## Observations

- T1 Mount across 1k/10k/100k: 43.4 / 46.4 / 45.1 ms (grows with size: no); Exec: 131.5 / 1013.0 / 9278.8 ms.
- T2 Mount across 1k/10k/100k: 40.3 / 36.1 / 40.7 ms (grows with size: no); Exec: 236.3 / 2117.6 / 21253.5 ms.
- T3 Mount across 1k/10k/100k: 37.9 / 43.6 / 44.4 ms (grows with size: no); Exec: 96.4 / 728.6 / 7667.2 ms.
- Host: the CLI runs on macOS and the `docker` machine in Docker Desktop's Linux VM on an Apple M3 Max, which other containers shared during the run (load above). The 2026-12-02 and 2026-12-03 reports ran on x86_64 WSL2 with 24 CPUs at load about 1. Compare these times with other runs on this Mac, not with that host.
- Per-call cost on this host: each timed CLI call carries about 9 ms the Linux host did not: about 7 ms to start `layerfs` on macOS (`/usr/bin/true` takes 3 ms) and 1.5–2.5 ms to connect through Docker Desktop's forwarded port, measured with `LAYERFS_TRACE` at this build. Calls that take a few ms on Linux (Commit, Unmount, one-page reads) are 2–5× the reference for this reason alone.
- Against the 2026-12-02 SQLite report (`c85cef55`): T2 Exec (read every file) is faster (10k 2.29 → 2.12 s, 100k 23.7 → 21.3 s).
- T1 Exec (stat every file) is 1.2× (10k 0.81 → 1.01 s, 100k 7.6 → 9.3 s), and Unmount after T1 and T3 at 100k is 2.2–2.3× (68–69 → 154 ms); T3 Exec is 1.0–1.1×. Not attributed: telling the code from the host needs `c85cef55` run on this Mac.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Machine: built-in `docker` in Docker Desktop 29.5.2 on an Apple M3 Max Mac (arm64 Linux VM, 14 CPUs / 11.7 GiB, shared with other running containers; the CLI runs on macOS 26.4.1) (`layerfs-bench:v2` image); timings are diagnostics with uncontrolled caches (INELIGIBLE).
- 100k rows declare up to 300 s Store preparation budget and 25 s row execution budget; read-only host input trees reused across independent per-row Stores.
- Host: macOS on Apple silicon with Docker Desktop, not the x86_64 WSL2 reference host; load average 4.0–10.3 during the run from other containers. Comparisons with the 2026-12-02/03 reports are whole-call figures across two hosts, not a same-machine comparison.

## Cleanup

COMPLETE
