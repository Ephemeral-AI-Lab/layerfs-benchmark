# tiny-files-read — 2026-12-10

**8 of 9 rows ran; 1 failed; all times are diagnostics; macOS host (Apple M3 Max, Docker Desktop), not the reference machine.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-workspace-one-shot` / `tiny-files-read`, spec [layerfs-project#219](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/219) |
| LayerFS | `8c23ee95ffc8d0e1c4387d0da8af2a9364809939`; CLI `468b9865ec6e6cf88ecb479c4b0ea54a87eb24fc2b7d33d943e3665000cd5dc4`; daemon `8fad38496c918150c6492fc6022b9962ca532c0d8c420a4eb65c39082301654f`; bundle `4a8b807406468ce03fc760084f21653ea6877754791b66ae553abf55e1201f3d`; `release` build |
| Image | `layerfs-bench:v2`, Id `sha256:f05c0ed2ffa1333357bdd6230516a12f4d82122a5d45d5077c6dd9b26d67b3ba`, recipe at `8087786` (unchanged at `10b1226`), built on this Mac for arm64 on 2026-12-05 |
| Machine | built-in `docker` in Docker Desktop 29.5.2 on an Apple M3 Max Mac (arm64 Linux VM, 14 CPUs / 11.7 GiB, shared with other running containers; the CLI runs on macOS 26.4.1) |
| Store | PostgreSQL 17.11 (`postgres:17`, `sha256:ff87138949ad9a46f32ff23bd6852b52ce024a13dffe9b4087be98292cdd3b4f`), `synchronous_commit=local`, server in Docker on port `54329`, reached at the Mac's LAN address from macOS and the `docker` machine (`--cpus 4`, `--memory 4g`) |
| Host load | 1-minute load average 6.26 → 6.03 |
| Free disk | host 215.1 GB → 215.0 GB; Docker 200.3 GiB → 200.3 GiB |
| Wall time | 121.5 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `10b1226`; `python3 fs-workspace-one-shot/tiny-files-read/src/run.py --env env.json --store postgresql` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| T1 | 1k | 146.1 | 166.4 | 14.7 | 18.6 |
| T1 | 10k | 131.4 | 1400.1 | 21.9 | 33.4 |
| T1 | 100k | 150.2 | 11437.5 | 25.9 | 171.5 |
| T2 | 1k | 135.1 | 277.9 | 15.4 | 18.6 |
| T2 | 10k | 217.2 | 2480.2 | 18.7 | 34.1 |
| T2 | 100k | failed | — | — | — |
| T3 | 1k | 158.3 | 140.6 | 23.7 | 22.5 |
| T3 | 10k | 147.1 | 1062.7 | 20.5 | 35.5 |
| T3 | 100k | 137.1 | 11343.3 | 25.3 | 184.0 |

### By size

A time grows with size only when the largest is more than 2× the smallest **and** more than 5 ms slower.

| Case | Phase | 1k | 10k | 100k | Grows with size? |
| --- | --- | ---: | ---: | ---: | --- |
| T1 | Mount | 146.1 | 131.4 | 150.2 | no |
| T1 | Exec | 166.4 | 1400.1 | 11437.5 | yes |
| T1 | Commit | 14.7 | 21.9 | 25.9 | no |
| T1 | Unmount | 18.6 | 33.4 | 171.5 | yes |
| T2 | Mount | 135.1 | 217.2 | — | no |
| T2 | Exec | 277.9 | 2480.2 | — | yes |
| T2 | Commit | 15.4 | 18.7 | — | no |
| T2 | Unmount | 18.6 | 34.1 | — | no |
| T3 | Mount | 158.3 | 147.1 | 137.1 | no |
| T3 | Exec | 140.6 | 1062.7 | 11343.3 | yes |
| T3 | Commit | 23.7 | 20.5 | 25.3 | no |
| T3 | Unmount | 22.5 | 35.5 | 184.0 | yes |

## Observations

- T1 Mount across 1k/10k/100k: 146.1 / 131.4 / 150.2 ms (grows with size: no); Exec: 166.4 / 1400.1 / 11437.5 ms.
- T2 Mount across 1k/10k/100k: 135.1 / 217.2 / — ms (grows with size: no); Exec: 277.9 / 2480.2 / — ms.
- T3 Mount across 1k/10k/100k: 158.3 / 147.1 / 137.1 ms (grows with size: no); Exec: 140.6 / 1062.7 / 11343.3 ms.
- Host: the CLI runs on macOS and the `docker` machine in Docker Desktop's Linux VM on an Apple M3 Max, which other containers shared during the run (load above). The 2026-12-02 and 2026-12-03 reports ran on x86_64 WSL2 with 24 CPUs at load about 1. Compare these times with other runs on this Mac, not with that host.
- Per-call cost on this host: each timed CLI call carries about 9 ms the Linux host did not: about 7 ms to start `layerfs` on macOS (`/usr/bin/true` takes 3 ms) and 1.5–2.5 ms to connect through Docker Desktop's forwarded port, measured with `LAYERFS_TRACE` at this build. Calls that take a few ms on Linux (Commit, Unmount, one-page reads) are 2–5× the reference for this reason alone.
- Against the 2026-12-03 PostgreSQL report (`c85cef55`): T2 Exec is flat (10k 2.53 → 2.48 s); T2 at 100k exceeded its 25 s budget in both runs.
- T1 Exec is 1.3× (10k 1.11 → 1.40 s, 100k 8.9 → 11.4 s), T3 Exec 1.1–1.3×, and Unmount after T1 and T3 at 100k 2.0–2.5× (69–93 → 172–184 ms), as on SQLite. Mount is 131–217 ms against 90–137 ms. Not attributed: telling the code from the host needs `c85cef55` run on this Mac.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| T2 | 100k | failed: exit -1 | workspace exec: timeout after 25s |

## Limitations

- Machine: built-in `docker` in Docker Desktop 29.5.2 on an Apple M3 Max Mac (arm64 Linux VM, 14 CPUs / 11.7 GiB, shared with other running containers; the CLI runs on macOS 26.4.1) (`layerfs-bench:v2` image); timings are diagnostics with uncontrolled caches (INELIGIBLE).
- 100k rows declare up to 300 s Store preparation budget and 25 s row execution budget; read-only host input trees reused across independent per-row Stores.
- PostgreSQL Store uses `synchronous_commit=local`: each Commit waits for the server's disk sync, whereas a SQLite `normal` Commit does not.
- Host: macOS on Apple silicon with Docker Desktop, not the x86_64 WSL2 reference host; load average 4.0–10.3 during the run from other containers. Comparisons with the 2026-12-02/03 reports are whole-call figures across two hosts, not a same-machine comparison.

## Cleanup

COMPLETE
