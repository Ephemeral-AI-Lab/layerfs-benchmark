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
| Store | SQLite, `normal` profile, on the `docker` machine |
| Host load | 1-minute load average 7.02 → 6.97 |
| Free disk | host 218.5 GB → 218.3 GB; Docker 203.5 GiB → 203.3 GiB |
| Wall time | 20.2 s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `10b1226`; `python3 fs-workspace-one-shot/large-file-edit/src/run.py --env env.json` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| E1 | 1 MiB | 50.6 | 30.8 | 21.3 | 16.8 |
| E1 | 100 MiB | 48.7 | 25.4 | 23.5 | 18.8 |
| E2 | 1 MiB | 47.5 | 27.6 | 19.0 | 15.8 |
| E2 | 100 MiB | 41.0 | 19.8 | 16.0 | 14.5 |
| E3 | 1 MiB | 46.6 | 59.4 | 24.7 | 18.3 |
| E3 | 100 MiB | 42.3 | 2454.8 | 250.4 | 30.3 |
| E4 | 1 MiB | 47.0 | 57.5 | 24.3 | 19.1 |
| E4 | 100 MiB | 43.5 | 2345.4 | 243.1 | 30.1 |
| E5 | 1 MiB | 41.8 | 22.6 | 17.9 | 15.1 |
| E5 | 100 MiB | 41.2 | 23.4 | 21.8 | 16.3 |

## Observations

- E1 Commit: 1 MiB 21.3 ms vs 100 MiB 23.5 ms (Exec: 30.8 ms vs 25.4 ms).
- E2 Commit: 1 MiB 19.0 ms vs 100 MiB 16.0 ms (Exec: 27.6 ms vs 19.8 ms).
- E5 Commit: 1 MiB 17.9 ms vs 100 MiB 21.8 ms (Exec: 22.6 ms vs 23.4 ms).
- E3 full-file editor save Exec: 1 MiB 59.4 ms vs 100 MiB 2454.8 ms (Commit: 24.7 ms vs 250.4 ms).
- E4 full-file editor save Exec: 1 MiB 57.5 ms vs 100 MiB 2345.4 ms (Commit: 24.3 ms vs 243.1 ms).
- Host: the CLI runs on macOS and the `docker` machine in Docker Desktop's Linux VM on an Apple M3 Max, which other containers shared during the run (load above). The 2026-12-02 and 2026-12-03 reports ran on x86_64 WSL2 with 24 CPUs at load about 1. Compare these times with other runs on this Mac, not with that host.
- Per-call cost on this host: each timed CLI call carries about 9 ms the Linux host did not: about 7 ms to start `layerfs` on macOS (`/usr/bin/true` takes 3 ms) and 1.5–2.5 ms to connect through Docker Desktop's forwarded port, measured with `LAYERFS_TRACE` at this build. Calls that take a few ms on Linux (Commit, Unmount, one-page reads) are 2–5× the reference for this reason alone.
- Small edits differ from the 2026-12-02 SQLite report (`c85cef55`) by the per-call cost only (+4–25 ms per call).
- After rewriting the 100 MiB file, Commit is 1.6× (E3 158 → 250 ms, E4 158 → 243 ms) and Exec 1.1× (E3 2.24 → 2.45 s, E4 2.07 → 2.35 s). Not attributed: telling the code from the host needs `c85cef55` run on this Mac.

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| none | — | — | — |

## Limitations

- Machine: built-in `docker` in Docker Desktop 29.5.2 on an Apple M3 Max Mac (arm64 Linux VM, 14 CPUs / 11.7 GiB, shared with other running containers; the CLI runs on macOS 26.4.1) (`layerfs-bench:v2` image); timings are diagnostics with uncontrolled caches (INELIGIBLE).
- One sample per row, executed serially on independent per-row Stores; read-only input folders (`big` + `patch`) reused before `project init`.
- Host: macOS on Apple silicon with Docker Desktop, not the x86_64 WSL2 reference host; load average 4.0–10.3 during the run from other containers. Comparisons with the 2026-12-02/03 reports are whole-call figures across two hosts, not a same-machine comparison.

## Cleanup

COMPLETE
