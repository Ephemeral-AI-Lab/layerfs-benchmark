# large-file-edit — 2026-12-10

**10 of 10 rows ran; none failed; all times are diagnostics; macOS host (Apple M3 Max, Docker Desktop), not the reference machine.**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-workspace-one-shot` / `large-file-edit`, spec [layerfs-project#219](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/219) |
| LayerFS | `8c23ee95ffc8d0e1c4387d0da8af2a9364809939`; CLI `468b9865ec6e6cf88ecb479c4b0ea54a87eb24fc2b7d33d943e3665000cd5dc4`; daemon `8fad38496c918150c6492fc6022b9962ca532c0d8c420a4eb65c39082301654f`; bundle `4a8b807406468ce03fc760084f21653ea6877754791b66ae553abf55e1201f3d`; `release` build |
| Image | `layerfs-bench:v2`, Id `sha256:f05c0ed2ffa1333357bdd6230516a12f4d82122a5d45d5077c6dd9b26d67b3ba`, recipe at `8087786` (unchanged at `10b1226`), built on this Mac for arm64 on 2026-12-05 |
| Machine | built-in `docker` in Docker Desktop 29.5.2 on an Apple M3 Max Mac (arm64 Linux VM, 14 CPUs / 11.7 GiB, shared with other running containers; the CLI runs on macOS 26.4.1) |
| Store | PostgreSQL 17.11 (`postgres:17`, `sha256:ff87138949ad9a46f32ff23bd6852b52ce024a13dffe9b4087be98292cdd3b4f`), `synchronous_commit=local`, server in Docker on port `54329`, reached at the Mac's LAN address from macOS and the `docker` machine (`--cpus 4`, `--memory 4g`) |
| Host load | 1-minute load average 4.03 → 6.26 |
| Free disk | host 216.7 GB → 215.1 GB; Docker 201.8 GiB → 200.3 GiB |
| Wall time | 55.8 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `10b1226`; `python3 fs-workspace-one-shot/large-file-edit/src/run.py --env env.json --store postgresql` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| E1 | 1 MiB | 137.1 | 20.9 | 32.4 | 15.4 |
| E1 | 100 MiB | 177.0 | 27.5 | 43.7 | 14.3 |
| E2 | 1 MiB | 142.3 | 20.0 | 31.0 | 14.1 |
| E2 | 100 MiB | 133.9 | 24.5 | 34.4 | 15.1 |
| E3 | 1 MiB | 122.8 | 53.3 | 39.4 | 15.0 |
| E3 | 100 MiB | 123.3 | 2794.8 | 290.0 | 32.0 |
| E4 | 1 MiB | 131.0 | 54.7 | 42.5 | 17.9 |
| E4 | 100 MiB | 150.6 | 2930.8 | 291.5 | 37.5 |
| E5 | 1 MiB | 145.1 | 24.3 | 38.2 | 17.1 |
| E5 | 100 MiB | 138.6 | 23.3 | 38.7 | 18.2 |

## Observations

- E1 Commit: 1 MiB 32.4 ms vs 100 MiB 43.7 ms (Exec: 20.9 ms vs 27.5 ms).
- E2 Commit: 1 MiB 31.0 ms vs 100 MiB 34.4 ms (Exec: 20.0 ms vs 24.5 ms).
- E5 Commit: 1 MiB 38.2 ms vs 100 MiB 38.7 ms (Exec: 24.3 ms vs 23.3 ms).
- E3 full-file editor save Exec: 1 MiB 53.3 ms vs 100 MiB 2794.8 ms (Commit: 39.4 ms vs 290.0 ms).
- E4 full-file editor save Exec: 1 MiB 54.7 ms vs 100 MiB 2930.8 ms (Commit: 42.5 ms vs 291.5 ms).
- Host: the CLI runs on macOS and the `docker` machine in Docker Desktop's Linux VM on an Apple M3 Max, which other containers shared during the run (load above). The 2026-12-02 and 2026-12-03 reports ran on x86_64 WSL2 with 24 CPUs at load about 1. Compare these times with other runs on this Mac, not with that host.
- Per-call cost on this host: each timed CLI call carries about 9 ms the Linux host did not: about 7 ms to start `layerfs` on macOS (`/usr/bin/true` takes 3 ms) and 1.5–2.5 ms to connect through Docker Desktop's forwarded port, measured with `LAYERFS_TRACE` at this build. Calls that take a few ms on Linux (Commit, Unmount, one-page reads) are 2–5× the reference for this reason alone.
- Small edits differ from the 2026-12-03 PostgreSQL report (`c85cef55`) by the per-call cost or less; E3 1 MiB Exec and Commit are faster (104 → 53 ms, 63 → 39 ms).
- After rewriting the 100 MiB file, Commit is 1.6× (E3 184 → 290 ms, E4 182 → 292 ms) and Exec 1.2× (E3 2.38 → 2.79 s, E4 2.44 → 2.93 s), as on SQLite. Mount ranges 123–177 ms against 94–192 ms. Not attributed: telling the code from the host needs `c85cef55` run on this Mac.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Machine: built-in `docker` in Docker Desktop 29.5.2 on an Apple M3 Max Mac (arm64 Linux VM, 14 CPUs / 11.7 GiB, shared with other running containers; the CLI runs on macOS 26.4.1) (`layerfs-bench:v2` image); timings are diagnostics with uncontrolled caches (INELIGIBLE).
- One sample per row, executed serially on independent per-row Stores; read-only input folders (`big` + `patch`) reused before `project init`.
- PostgreSQL Store uses `synchronous_commit=local`: each Commit waits for the server's disk sync, whereas a SQLite `normal` Commit does not.
- Host: macOS on Apple silicon with Docker Desktop, not the x86_64 WSL2 reference host; load average 4.0–10.3 during the run from other containers. Comparisons with the 2026-12-02/03 reports are whole-call figures across two hosts, not a same-machine comparison.

## Cleanup

COMPLETE
