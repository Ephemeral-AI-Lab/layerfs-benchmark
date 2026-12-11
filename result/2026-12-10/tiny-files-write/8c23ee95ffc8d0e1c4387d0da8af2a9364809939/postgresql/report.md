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
| Store | PostgreSQL 17.11 (`postgres:17`, `sha256:ff87138949ad9a46f32ff23bd6852b52ce024a13dffe9b4087be98292cdd3b4f`), `synchronous_commit=local`, server in Docker on port `54329`, reached at the Mac's LAN address from macOS and the `docker` machine (`--cpus 4`, `--memory 4g`) |
| Host load | 1-minute load average 6.03 → 4.71 |
| Free disk | host 215.1 GB → 214.9 GB; Docker 200.4 GiB → 200.2 GiB |
| Wall time | 83.3 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `10b1226`; `python3 fs-workspace-one-shot/tiny-files-write/src/run.py --env env.json --store postgresql` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| T4 | 1k | 128.9 | 24.7 | 38.2 | 15.8 |
| T4 | 10k | 154.1 | 32.2 | 42.7 | 15.4 |
| T4 | 100k | 151.2 | 46.9 | 85.7 | 17.1 |
| T5 | 1k | 121.8 | 321.7 | 378.3 | 26.2 |
| T5 | 10k | 136.3 | 3320.7 | 1401.0 | 34.2 |
| T6 | 1k | 140.9 | 245.6 | 95.3 | 17.2 |
| T6 | 10k | 144.1 | 2357.0 | 476.5 | 22.9 |
| T6 | 100k | 151.3 | 24997.3 | 5303.9 | 94.1 |

### By size

A time grows with size only when the largest is more than 2× the smallest **and** more than 5 ms slower.

| Case | Phase | 1k | 10k | 100k | Grows with size? |
| --- | --- | ---: | ---: | ---: | --- |
| T4 | Mount | 128.9 | 154.1 | 151.2 | no |
| T4 | Exec | 24.7 | 32.2 | 46.9 | no |
| T4 | Commit | 38.2 | 42.7 | 85.7 | yes |
| T4 | Unmount | 15.8 | 15.4 | 17.1 | no |
| T5 | Mount | 121.8 | 136.3 | — | no |
| T5 | Exec | 321.7 | 3320.7 | — | yes |
| T5 | Commit | 378.3 | 1401.0 | — | yes |
| T5 | Unmount | 26.2 | 34.2 | — | no |
| T6 | Mount | 140.9 | 144.1 | 151.3 | no |
| T6 | Exec | 245.6 | 2357.0 | 24997.3 | yes |
| T6 | Commit | 95.3 | 476.5 | 5303.9 | yes |
| T6 | Unmount | 17.2 | 22.9 | 94.1 | yes |

## Observations

- T4 Commit across 1k/10k/100k: 38.2 / 42.7 / 85.7 ms (grows with size: yes); Mount: 128.9 / 154.1 / 151.2 ms.
- T5 (1k created in empty Workspace): Exec 321.7 ms, Commit 378.3 ms, Unmount 26.2 ms.
- T5 (10k created in empty Workspace): Exec 3320.7 ms, Commit 1401.0 ms, Unmount 34.2 ms.
- T6 (delete all files) Commit across 1k/10k/100k: 95.3 / 476.5 / 5303.9 ms; Unmount: 17.2 / 22.9 / 94.1 ms.
- Host: the CLI runs on macOS and the `docker` machine in Docker Desktop's Linux VM on an Apple M3 Max, which other containers shared during the run (load above). The 2026-12-02 and 2026-12-03 reports ran on x86_64 WSL2 with 24 CPUs at load about 1. Compare these times with other runs on this Mac, not with that host.
- Per-call cost on this host: each timed CLI call carries about 9 ms the Linux host did not: about 7 ms to start `layerfs` on macOS (`/usr/bin/true` takes 3 ms) and 1.5–2.5 ms to connect through Docker Desktop's forwarded port, measured with `LAYERFS_TRACE` at this build. Calls that take a few ms on Linux (Commit, Unmount, one-page reads) are 2–5× the reference for this reason alone.
- Against the 2026-12-03 PostgreSQL report (`c85cef55`): T4 rows differ by the per-call cost, Mount by up to 35 ms.
- T5 and T6 Exec are 0.9–1.1×; Commit is 1.0–1.1× at 10k and 100k (T6 100k 4.72 → 5.30 s) and 1.4× for T5 1k (276 → 378 ms, one sample).

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Machine: built-in `docker` in Docker Desktop 29.5.2 on an Apple M3 Max Mac (arm64 Linux VM, 14 CPUs / 11.7 GiB, shared with other running containers; the CLI runs on macOS 26.4.1) (`layerfs-bench:v2` image); timings are diagnostics with uncontrolled caches (INELIGIBLE).
- T5 10k and all 100k rows declare a 25 s row budget; 100k rows declare up to 300 s Store preparation budget.
- PostgreSQL Store uses `synchronous_commit=local`: each Commit waits for the server's disk sync, whereas a SQLite `normal` Commit does not.
- Host: macOS on Apple silicon with Docker Desktop, not the x86_64 WSL2 reference host; load average 4.0–10.3 during the run from other containers. Comparisons with the 2026-12-02/03 reports are whole-call figures across two hosts, not a same-machine comparison.

## Cleanup

COMPLETE
