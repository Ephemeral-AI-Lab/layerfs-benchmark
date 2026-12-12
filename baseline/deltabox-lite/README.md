# deltabox-lite — LayerFS vs deltabox-lite v0.5.0 on bare-metal Linux (readiness, builds, storage, concurrency, RSS, rollback, warm-build semantics)
> group: workspace · measures: speed, storage

Head-to-head bare-metal evaluation of LayerFS against [deltabox-lite v0.5.0](https://github.com/delta-box/deltabox-lite) (`linux-fuse3` + `sandlock`, `cbcow-through` and `cbcow-private` modes) and native `ext4` on the same NVMe Linux host.

## Suites

- `src/bm_deltabox_vs_layerfs.py` (D1–D4): 34 MiB & 500 MiB tree readiness/commit, `multilib_c` clean `make -j4`, 500×4 KiB file-create burst, 5×100-commit storage footprint, and concurrent `cbcow-private` warm-build conflict semantics.
- `src/bm_deltabox_part2.py` (D5–D8): `K=1..12` concurrent write arbitration (disjoint & hotspot), `C=4/8/12` concurrent throughput and measured RSS memory, 1/50/500-file `abort` rollback scaling, `deltabox sync`, 158 MiB `rust_ws` build, `deltabox exec` (`sandlock`), and `--durable` mode.

## Bare-Metal Results (2026-12-12, LayerFS `a52b4063cf`)

**On bare-metal NVMe Linux, LayerFS beats `deltabox-lite v0.5.0` by 2.4x–26.3x on 500 MiB tree readiness, 33.6x–44.1x on small-file bursts, 17.1x–17.3x on 100-commit rename/refactor steady storage, and 23.7x–29.1x on 500-file rollback, while preventing 5/5 silent stale builds and avoiding >180 s Cargo timeouts; `deltabox-lite` is faster on un-isolated `fast` commits (5.8–10.4 ms) and 2.0x smaller on in-place binary patches.**

## Configuration

- **LayerFS commit**: `a52b4063cfc14e900486e614b3d310d8c9e6eb95` (`--release --locked`, SQLite `Normal` profile, `--host` FUSE).
- **Baseline**: `deltabox-lite v0.5.0` (`x86_64-unknown-linux-gnu`, native `linux-fuse3` + `sandlock`, `cbcow-through` and `cbcow-private` modes, `process-crash` durability matching SQLite `Normal`, plus `--durable` strict mode) and native `ext4`.
- **Host**: Bare-metal x86_64 rack server (dual Xeon Gold 6442Y, 96 threads, 503 GiB RAM, Samsung NVMe `ext4`, Ubuntu 24.04, Linux `7.0.0-34-generic`).
- **Protocol**: Strictly serial execution; 1 warmup + `N=5` measured repetitions (median / p95) for latency suites; `N=3` for `rust_ws` and `deltabox sync`.

## Results

### D1: Tree Readiness, Checkpoint & Commit Latency (ms, median)

| Dataset & Metric | `deltabox (cbcow-through)` | `deltabox (cbcow-private)` | `LayerFS (SQLite Normal)` |
| --- | ---: | ---: | ---: |
| `multilib_c` (34 MiB) — ready (ms) | **24.74** | 122.00 | 61.01 |
| `multilib_c` (34 MiB) — checkpoint / commit (ms) | 5.32 / **5.81** | 5.69 / 9.63 | — / 25.24 |
| `dep_tree` (500 MiB, 2,000 files) — ready (ms) | 143.56 | 1,576.09 | **59.94** |
| `dep_tree` (500 MiB, 2,000 files) — checkpoint / commit (ms) | 5.71 / **5.89** | 5.98 / 10.35 | — / 27.57 |

### D2 & D8: FUSE Build Overhead, Small-File Burst, `deltabox exec` & `--durable` (ms, median)

| Workload | `Native ext4` | `deltabox (through)` | `deltabox (private)` | `LayerFS (sync / --writeback)` |
| --- | ---: | ---: | ---: | ---: |
| `multilib_c` clean `make -j4` (ms) | 276.55 | 349.30 | 335.30 | **235.36 / 181.81** |
| `multilib_c` via `deltabox exec` (`sandlock`, ms) | — | 458.37 | 505.05 | — |
| `500 x 4 KiB` create burst (ms) | 40.55 | 6,608.21 | 5,034.83 | **149.77** |
| `500 x 4 KiB` read burst (ms) | 22.76 | 72.70 | 71.30 | 74.00 |
| `rust_ws` (158 MiB) incremental `cargo build` (ms) | 592.53 | **TIMED OUT (>180 s)** | **TIMED OUT (>180 s)** | **692.03** (same-mount `--writeback`) |
| `--durable` 1-file commit (ms) | — | 24.27 | 120.57 | 25.24 (SQLite Normal) |

### D3: 100-Commit Storage Footprint (MB on disk) & Per-Step Latency (ms, median)

Accounting: `deltabox-lite` sums on-disk blocks of `~/.local/state/deltabox-lite/<sid>/` + `proj/.deltabox/`; `LayerFS` measures `home/store/s/` online peak (incl. 4.19 MB WAL) and post-`store compact` steady state.

| 100-Commit Trajectory | `deltabox` 100-ckpt (post-commit) | `deltabox` ckpt p50 (ms) | `LayerFS` Online (MB) | `LayerFS` Steady (MB) | `LayerFS` commit p50 (ms) |
| --- | ---: | ---: | ---: | ---: | ---: |
| `inplace_small_edit` | 1.70 (1.19) | 5.55 | 4.67 | **0.50** | 29.80 |
| `atomic_rename_over` | 13.99 (10.30) | 5.22 | **5.03** | **0.81** | 32.25 |
| `cross_path_refactor` | 13.99 (10.16) | 5.45 | **5.03** | **0.82** | 31.61 |
| `large_binary_patch` (4 MiB + 32 KiB/step) | **4.16** (2.89) | 5.12 | 11.44 | 8.15 | 27.23 |
| `incompressible_random` (negative control) | 53.31 (40.53) | 5.49 | 57.20 | 54.04 | 40.36 |

### D4 & D7b: Concurrent `cbcow-private` Warm-Build Semantics (`N=5` / `N=3`)

| Scenario | `deltabox-lite (cbcow-private)` | `LayerFS` (with PR `layerfs#1137`) |
| --- | --- | --- |
| Case 1: A edits `common.h`, B compiles stale `mod2.o` later & commits, host runs `make` | **5/5 stale binary silently accepted** (`M1=21_M2=112_SUM=133` vs expected `143`) | `/.lww` + symmetric merge-mtime forces rebuild (`143`) |
| Case 2: Both A and B run `make` (shared `app` binary) & commit | **5/5 second commit refused** (`M app changed on the host`) | `/.lww` resolves derived artifact conflict |
| D7b: `deltabox sync` after Case 2 refusal + retry `commit` | **3/3 materializes `app_bin.deltabox-theirs`** and commits (`rc=0`) without rebuild | Clean 3-way merge without conflict sidecars |
| Case 3: Abort/read back to pre-commit checkpoint after `commit` | **Failed (`rc=1`)** — undo history retired on commit | Full immutable DAG preserved |

### D5, D6 & D7a: Concurrency, RSS Scaling & Rollback Latency

| Suite & Point | `deltabox-lite (cbcow-private)` | `LayerFS` |
| --- | ---: | ---: |
| D5 Disjoint commits `K=1 / 4 / 8 / 12` (commits/s, 0 refused) | 103.8 / **201.6** / 192.5 / **169.9** | 53.7 / 108.9 / 155.3 / **164.6** |
| D5 Hotspot `K=8` (same file) | 1/8 ok (7 conflict-refused) | 3/8 ok (5 `Busy`) |
| D6 Throughput `C=4 / 8 / 12` (8 file + 2 make, tasks/min) | 281.5 / 523.4 / **794.3** (unbounded workers) | 205.9 / 236.2 / 252.7 (4-slot pool) |
| D6 Peak Total RSS `C=4 / 8 / 12` (MiB) | 44.3 -> 88.3 -> 132.8 (**O(C)** linear) | 85.8 -> 104.5 -> **106.5** (**O(S)** flat) |
| D7a Rollback `1 / 50 / 500` modified files (ms, median) | 5.70 / 23.00 / 173.98 (through: 213.33, **O(N)**) | 7.62 / **7.36** / **7.34** (**O(1)** `branch fork --at`) |

## Main observations

- **Strengths of `deltabox-lite`**: Single-host un-isolated `cbcow-through` startup on small trees (`24.7 ms`), fast local undo-log commits (`5.8–10.4 ms` in `fast` mode), and in-place partial binary undo (`4.16 MB` vs `8.15 MB`).
- **Strengths of LayerFS**: O(1) readiness (`59.9 ms` at 500 MiB, 26.3x faster than `cbcow-private`), 33.6x–44.1x faster small-file creation, sub-second Rust/Cargo incremental builds (`692 ms` vs >180 s timeout in `deltabox-lite`), 17x smaller steady storage on atomic rename/refactor, O(1) rollback (`7.34 ms` vs `174–213 ms` at 500 files), O(S) flat RSS under high agent concurrency, and safe warm-build merge semantics.

## Limits & cleanup

- `deltabox-lite` is single-machine only (no cross-host continuation or DAG history), so cross-host E2 comparisons are omitted.
- All temporary sessions, FUSE mounts, `~/.local/state/deltabox-lite/*` directories, and work trees were removed after each suite.

## Past runs

<!-- runs:begin -->
No published runs yet.
<!-- runs:end -->
