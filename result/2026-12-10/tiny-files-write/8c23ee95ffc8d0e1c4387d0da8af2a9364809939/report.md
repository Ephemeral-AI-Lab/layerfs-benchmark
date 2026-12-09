# tiny-files-write — 2026-12-10

**8 of 8 rows ran; none failed; all times are diagnostics; macOS host (Apple M3 Max, Docker Desktop), not the reference machine.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-workspace-one-shot` / `tiny-files-write`, spec [layerfs-project#219](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/219) |
| LayerFS | `8c23ee95ffc8d0e1c4387d0da8af2a9364809939`; CLI `468b9865ec6e6cf88ecb479c4b0ea54a87eb24fc2b7d33d943e3665000cd5dc4`; daemon `8fad38496c918150c6492fc6022b9962ca532c0d8c420a4eb65c39082301654f`; bundle `4a8b807406468ce03fc760084f21653ea6877754791b66ae553abf55e1201f3d`; `release` build |
| Image | `layerfs-bench:v2`, Id `sha256:f05c0ed2ffa1333357bdd6230516a12f4d82122a5d45d5077c6dd9b26d67b3ba`, recipe at `8087786` (unchanged at `10b1226`), built on this Mac for arm64 on 2026-12-05 |
| Machine | built-in `docker` in Docker Desktop 29.5.2 on an Apple M3 Max Mac (arm64 Linux VM, 14 CPUs / 11.7 GiB, shared with other running containers; the CLI runs on macOS 26.4.1) |
| Store | SQLite, `normal` profile, on the `docker` machine |
| Host load | 1-minute load average 6.82 → 7.17 |
| Free disk | host 217.9 GB → 217.9 GB; Docker 202.9 GiB → 202.9 GiB |
| Wall time | 58.5 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `10b1226`; `python3 fs-workspace-one-shot/tiny-files-write/src/run.py --env env.json` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| T4 | 1k | 40.7 | 23.2 | 22.2 | 18.2 |
| T4 | 10k | 48.6 | 30.0 | 24.1 | 16.4 |
| T4 | 100k | 45.7 | 28.9 | 27.2 | 18.4 |
| T5 | 1k | 43.6 | 393.5 | 157.2 | 26.5 |
| T5 | 10k | 44.0 | 3316.0 | 1150.3 | 29.9 |
| T6 | 1k | 42.3 | 227.5 | 66.2 | 21.8 |
| T6 | 10k | 41.7 | 2036.3 | 477.0 | 18.8 |
| T6 | 100k | 42.5 | 20207.9 | 5120.8 | 57.0 |

### By size

A time grows with size only when the largest is more than 2× the smallest **and** more than 5 ms slower.

| Case | Phase | 1k | 10k | 100k | Grows with size? |
| --- | --- | ---: | ---: | ---: | --- |
| T4 | Mount | 40.7 | 48.6 | 45.7 | no |
| T4 | Exec | 23.2 | 30.0 | 28.9 | no |
| T4 | Commit | 22.2 | 24.1 | 27.2 | no |
| T4 | Unmount | 18.2 | 16.4 | 18.4 | no |
| T5 | Mount | 43.6 | 44.0 | — | no |
| T5 | Exec | 393.5 | 3316.0 | — | yes |
| T5 | Commit | 157.2 | 1150.3 | — | yes |
| T5 | Unmount | 26.5 | 29.9 | — | no |
| T6 | Mount | 42.3 | 41.7 | 42.5 | no |
| T6 | Exec | 227.5 | 2036.3 | 20207.9 | yes |
| T6 | Commit | 66.2 | 477.0 | 5120.8 | yes |
| T6 | Unmount | 21.8 | 18.8 | 57.0 | yes |

## Observations

- T4 Commit across 1k/10k/100k: 22.2 / 24.1 / 27.2 ms (grows with size: no); Mount: 40.7 / 48.6 / 45.7 ms.
- T5 (1k created in empty Workspace): Exec 393.5 ms, Commit 157.2 ms, Unmount 26.5 ms.
- T5 (10k created in empty Workspace): Exec 3316.0 ms, Commit 1150.3 ms, Unmount 29.9 ms.
- T6 (delete all files) Commit across 1k/10k/100k: 66.2 / 477.0 / 5120.8 ms; Unmount: 21.8 / 18.8 / 57.0 ms.
- Host: the CLI runs on macOS and the `docker` machine in Docker Desktop's Linux VM on an Apple M3 Max, which other containers shared during the run (load above). The 2026-12-02 and 2026-12-03 reports ran on x86_64 WSL2 with 24 CPUs at load about 1. Compare these times with other runs on this Mac, not with that host.
- Per-call cost on this host: each timed CLI call carries about 9 ms the Linux host did not: about 7 ms to start `layerfs` on macOS (`/usr/bin/true` takes 3 ms) and 1.5–2.5 ms to connect through Docker Desktop's forwarded port, measured with `LAYERFS_TRACE` at this build. Calls that take a few ms on Linux (Commit, Unmount, one-page reads) are 2–5× the reference for this reason alone.
- T4 rows differ from the 2026-12-02 SQLite report (`c85cef55`) by the per-call cost only (+6–19 ms per call).
- T5 and T6 Exec are flat or faster at 10k and 100k (T6 100k 24.5 → 20.2 s); T5 1k Exec and Commit are about 40 ms slower (one sample; within 4% at 10k).

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Machine: built-in `docker` in Docker Desktop 29.5.2 on an Apple M3 Max Mac (arm64 Linux VM, 14 CPUs / 11.7 GiB, shared with other running containers; the CLI runs on macOS 26.4.1) (`layerfs-bench:v2` image); timings are diagnostics with uncontrolled caches (INELIGIBLE).
- T5 10k and all 100k rows declare a 25 s row budget; 100k rows declare up to 300 s Store preparation budget.
- Host: macOS on Apple silicon with Docker Desktop, not the x86_64 WSL2 reference host; load average 4.0–10.3 during the run from other containers. Comparisons with the 2026-12-02/03 reports are whole-call figures across two hosts, not a same-machine comparison.

## Cleanup

COMPLETE
