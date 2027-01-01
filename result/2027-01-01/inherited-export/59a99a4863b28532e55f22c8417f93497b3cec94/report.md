# inherited-export — 2027-01-01

**8 of 8 rows ran (80 of 80 exports byte-identical, SHA-256 `f6ac9b89…`); negative control rejected exit 125 without creating destination; depth 1,000 `child` is 2.62× slower (48.9 ms vs 18.7 ms median wall, 24.1 ms vs 8.7 ms CPU); all times are diagnostics.**

All times are diagnostics: OS page cache was warm (not dropped); each timed invocation is a fresh serial CLI process with an empty in-process LayerFS object cache. No time is a cold-cache claim (INELIGIBLE). Ten alternating paired repetitions per depth (80 total positive exports, no retries).

## Run

| Item | Value |
| --- | --- |
| Suite | `fs-store-calls` / `inherited-export`, spec [layerfs-project#407](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/407) |
| LayerFS | `59a99a4863b28532e55f22c8417f93497b3cec94` (v2.0.2, `dirty: false`); CLI `ae85a59518590ec174dfe106c5c83a2dded3258c3bf234ed85636049fe2d6ae7`; daemon `fc974a0b4be56329984e93d5682568e7ecb3e23fde8d25e7eb300dcf7f021f16`; `release` build |
| Store | SQLite, `normal` profile, isolated `LAYERFS_ROOT` per depth (`linux-host` inside Linux x86_64 Docker sandbox) |
| Workload | 345 B `/timeline`, `origin` commit `T`, `child` forked from `origin` with `1, 10, 100, 1,000` newer commits, plus `uncle` forked from `main` |
| Command | `layerfs project export p/demo <fresh> --branch <arm> --at <T> --path /timeline` |

## Results

### Wall time, CPU time, peak RSS, and Store delta

| Child depth | First wall ms (orig / child) | Median wall ms (orig / child) | Wall range ms (orig / child) | Ratio (child / orig) | Median CPU ms (orig / child) | CPU ratio | Peak RSS KiB (orig / child max) | Store SQLite delta B (orig / child) |
| ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 12.98 / 25.36 | 17.30 / 18.60 | 10.70–34.47 / 10.19–25.36 | 1.08× | 8.71 / 8.75 | 1.00× | 21,492 / 21,796 | 0 / 0 |
| 10 | 22.79 / 18.69 | 15.85 / 11.93 | 9.40–22.79 / 8.96–30.95 | 0.75× | 8.43 / 8.85 | 1.05× | 21,644 / 21,644 | 0 / 0 |
| 100 | 19.67 / 12.10 | 10.13 / 15.54 | 8.02–23.39 / 9.49–27.63 | 1.53× | 8.50 / 10.12 | 1.19× | 21,596 / 21,552 | 0 / 0 |
| 1,000 | 14.55 / 30.46 | 18.66 / 48.93 | 14.20–21.93 / 26.35–50.95 | 2.62× | 8.71 / 24.05 | 2.76× | 21,596 / 22,144 | 0 / 0 |

- **Process block I/O accounting** (`rusage` `inblock` / `oublock`, not physical DB bytes): `0 / 32` median in both arms at all four depths.
- **Store files byte delta** (`store.sqlite` + `-wal` + `-shm`, verified on a dedicated disk-delta probe): `0 / 0` bytes on both `origin` and `child` (read-only export). Final `store.sqlite` size at depth 1,000: `1,605,632` B (`lroot/logs` appends ~292–297 B per CLI call outside the Store DB).
- **Cache**: OS page cache warm (not dropped). Each CLI invocation starts with an empty in-process object cache (size `SDK_CACHE_BYTES` = 16 MiB, lifetime = single CLI invocation).
- **Threads**: single-shot CLI process; no background `linux-host` worker stayed running (`ps` check verified only the sandbox helper/daemon existed).
- **SQLite `commit` lookup counts** (source-derived from `engine/crates/layerfs-store-service/src/history/saved.rs:80-116`, not separately instrumented in the CLI): `origin` matches `record.meta.branch == Some(branch.id)` and exits in `O(1)` (`0` walk hops); `child` walks `H` newer first-parent commits calling `lookup::commit` once per hop (`+1, +10, +100, +1,000` SQLite point lookups). At depth 1,000, `+15.34 ms` CPU / `1,000` hops = `~15.3 µs/hop` CPU (`~30.3 µs/hop` wall).

### Correctness and negative control

- 80/80 positive exports returned exit `0`, length `345` bytes, SHA-256 `f6ac9b8979d300838ce6cba3ea4930fcef08856b6550b5facd25b72f10f50056`.
- Sibling negative control (`--branch uncle --at <T> --path /timeline` at depth 1,000): exit `125`, stderr `error: saved version is not in this branch history  (NotFound)`, destination path not created (`dest_exists: false`), wall `15.00 ms`.

## Observations

- On synced `main` (`59a99a4863`), the `O(H)` scaling of branch-qualified single-file export persists in a release build: at depth 1,000, `child` ranges `26.35–50.95 ms` vs `origin` `14.20–21.93 ms` (zero overlap across all 10 pairs).
- CPU time scales cleanly from `8.75 ms` (depth 1) to `10.12 ms` (depth 100, `+1.62 ms` over `origin`) to `24.05 ms` (depth 1,000, `+15.34 ms` over `origin`).
- A fix PR already exists upstream: [Ephemeral-AI-Lab/layerfs#1559](https://github.com/Ephemeral-AI-Lab/layerfs/pull/1559) (`gh-407-first-parent-within`).

## Limitations

- Single host, single-shot CLI startup included in timer, warm OS page cache, SQLite only (no PostgreSQL or remote-RTT arm run here).
- `LOOKUP_WORK` boundary cases (at and past `10,000`) were not run in this suite.
- SQLite `commit` lookup counts are source-derived from `history/saved.rs`, not separately traced from the release CLI.

## Cleanup

All isolated per-depth `LAYERFS_ROOT` directories under `$HOME/ext4-tmp/bench-407` were removed after completion.
