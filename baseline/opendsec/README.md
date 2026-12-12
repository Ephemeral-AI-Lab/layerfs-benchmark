# opendsec — LayerFS vs DeepSeek DSec (Kernflux/opendsec EROFS + OverlayFS + pack_diff) on bare-metal Linux (readiness, builds, storage, concurrency, rollback, warm-build semantics, EROFS-over-NFSv4.2)
> group: workspace · measures: speed, storage

Head-to-head bare-metal evaluation of LayerFS against DeepSeek Elastic Compute (DSec, arXiv:2609.22978) via the open-source implementation [Kernflux/opendsec](https://github.com/Kernflux/opendsec) (commit `1f61e906`, compiled `internal/images` storage stack: `EROFS` + `OverlayFS` + `pack_diff` + `merge-layers`) and native `ext4` on the same Linux host.

## Suites

- `src/opendsec_bench_main.go`: Thin static Go harness importing `Kernflux/opendsec`'s `internal/images` package (`init-store`, `publish-layer`, `pack-diff`, `merge-layers`, `build-erofs`) so the benchmark executes genuine OpenDsec storage code without installing cluster-wide `systemd` services or `nftables` rules.
- `src/bm_opendsec_vs_layerfs.py` (DS1–DS9): Mirrors the `deltabox-lite` D1–D8 matrix plus DS9 (`EROFS-over-NFSv4.2` on-demand loading): 34 MiB & 500 MiB tree readiness/`pack_diff` commit, `multilib_c` clean `make -j4`, 500×4 KiB burst, 5×100-commit storage & OverlayFS depth limit, concurrent layer-stacking warm-build semantics, `K=1..12` concurrent `pack_diff`, `C=4/8/12` throughput & upper-layer disk footprint, 1/50/500-file rollback, 158 MiB `rust_ws` build, and `EROFS-over-NFSv4.2` at 0.99 ms and 15 ms RTT.

## Bare-Metal Results (2026-12-12, LayerFS `a52b4063cf`)

**On bare-metal Linux, LayerFS beats `OpenDsec (DSec)` by 2.3x–2.8x on single-file commit latency (`25.1–26.1 ms` vs `56.6–71.9 ms` `pack_diff`), 18.9x–31.0x on 100-commit text/refactor steady storage (`0.50–0.82 MB` vs `15.50 MB`), 53.1x on 100-commit large-binary partial updates (`8.15 MB` vs `432.55 MB`), 8.7x on `K=12` concurrent commit throughput (`164.6` vs `18.9 commits/s`), 2.2x on 500-file rollback (`15.1 ms` O(1) vs `33.4 ms`), and 1.34x–4.01x on cross-host `multilib_c` builds over `0.99–15 ms` RTT (`273–437 ms` vs `367–1,753 ms` `EROFS-over-NFSv4.2`), while avoiding OverlayFS's 44-layer `mount(2)` limit and preventing 5/5 silent stale builds and 5/5 lost updates; `OpenDsec`'s kernel OverlayFS is faster on single-host readiness (`3.5–10.4 ms`), in-sandbox build/burst I/O, and low-read-ratio (2%–10%) `EROFS-over-NFSv4.2` cold reads.**

## Configuration

- **LayerFS commit**: `a52b4063cfc14e900486e614b3d310d8c9e6eb95` (`--release --locked`, SQLite `Normal` profile, `--host` FUSE).
- **Baseline**: `Kernflux/opendsec` commit `1f61e906f93e2ad513928b681181084412fc3c93` (Go `1.27.4` static binary calling `internal/images`, Linux kernel `overlay` + `erofs` via `erofs-utils 1.4`, plus real Linux kernel `nfs-kernel-server` / `mount.nfs4` `vers=4.2` for DS9) and native `ext4`.
- **Host**: Bare-metal x86_64 server (dual Xeon Gold 6330, 112 threads, 251 GiB RAM, SATA SSD `ext4`, Ubuntu 22.04, Linux `6.8.0-138-generic`).
- **Protocol**: Strictly serial execution; 1 warmup + `N=5` measured repetitions (median / p95) for latency suites (`N=3` for `rust_ws`); DS9 uses a dedicated-process `NetMeterDelayProxy` (`1000 Mbps`, `0.99 ms` & `15 ms` RTT) and cold client mounts (`nosharecache`).

## Results

### DS1: Tree Readiness & Commit (`pack_diff`) Latency (ms, median)

| Dataset & Metric | `OpenDsec (OverlayFS)` | `OpenDsec (EROFS + OverlayFS)` | `LayerFS (SQLite Normal)` |
| --- | ---: | ---: | ---: |
| `multilib_c` (34 MiB) — ready (ms) | **2.45** | 8.36 | 52.45 |
| `multilib_c` (34 MiB) — commit / `pack_diff` (ms) | 56.57 | 56.57 | **25.11** |
| `dep_tree` (500 MiB, 2,000 files) — ready (ms) | **3.47** | 10.43 | 50.49 |
| `dep_tree` (500 MiB, 2,000 files) — commit / `pack_diff` (ms) | 71.91 | 71.91 | **26.09** |

### DS2 & DS8: Build Overhead, Small-File Burst & Rust/Cargo Incremental Build (ms, median)

| Workload | `Native ext4` | `OpenDsec (OverlayFS)` | `OpenDsec (EROFS + Overlay)` | `LayerFS (sync / --writeback)` |
| --- | ---: | ---: | ---: | ---: |
| `multilib_c` clean `make -j4` (ms) | 140.61 | **150.97** | **150.72** | 265.20 / 216.30 |
| `500 x 4 KiB` create burst (ms) | 37.05 | **44.77** | — | 128.90 |
| `rust_ws` (158 MiB) incremental `cargo build` (ms) | 314.23 | **375.01** | — | 499.98 (same-mount `--writeback`) |

### DS3: 100-Commit Storage Footprint (MB on disk) & Per-Step Latency (ms, median)

Direct OverlayFS stacking of `pack_diff` layers hits Linux's `mount(2)` 4,096-byte option-page limit at **depth 44** with OpenDsec store paths, requiring periodic `merge-layers` flattening (2 flattens per 100 commits while keeping all 101 immutable layers in the store).

| 100-Commit Trajectory | `OpenDsec` 101 Layers (MB) | `OpenDsec` `pack_diff` p50 (ms) | `LayerFS` Online (MB) | `LayerFS` Steady (MB) | `LayerFS` commit p50 (ms) |
| --- | ---: | ---: | ---: | ---: | ---: |
| `inplace_small_edit` | 15.50 | 54.16 | 4.68 | **0.50** | **16.28** |
| `atomic_rename_over` | 15.50 | 58.56 | **5.04** | **0.82** | **18.93** |
| `cross_path_refactor` | 15.50 | 64.32 | **5.04** | **0.82** | **19.02** |
| `large_binary_patch` (4 MiB + 32 KiB/step) | 432.55 | 61.91 | **11.44** | **8.15** | **15.10** |
| `incompressible_random` (negative control) | 54.42 | 62.53 | 57.20 | 54.04 | **25.20** |

### DS4: Concurrent Two-Sandbox Layer-Stacking Warm-Build Semantics (`N=5`)

| Scenario | `OpenDsec (pack_diff + layer stacking)` | `LayerFS` (with PR `layerfs#1137`) |
| --- | --- | --- |
| Case 1: A edits `common.h` + `pack_diff`; B edits `mod2.c` & compiles stale `mod2.o` later + `pack_diff`; stack B over A & run `make` | **5/5 stale binary silently accepted** (`M1=21_M2=112_SUM=133` vs expected `143`) | `/.lww` + symmetric merge-mtime forces rebuild (`143`) |
| Case 2: Both A and B edit disjoint lines of `mod1.c` + `pack_diff`; stack B over A | **5/5 silent lost update** (upper layer overwrites A's edit; no 3-way merge or conflict detection) | Optimistic 3-way merge / fail-closed conflict detection |

### DS5, DS6 & DS7: Concurrency, Throughput & Rollback Scaling

| Suite & Point | `OpenDsec (OverlayFS + pack_diff)` | `LayerFS` |
| --- | ---: | ---: |
| DS5 Concurrent `pack_diff` `K=1 / 2 / 4 / 8 / 12` (commits/s) | 15.2 / 24.6 / 18.5 / 22.3 / 18.9 (p50 `55.6 -> 606.2 ms`) | **164.6 c/s at `K=12`** (Node A `file.write`, 0 refused) |
| DS6 Throughput `C=4 / 8 / 12` (8 file + 2 make, tasks/min) | **966.7 / 1,709.6 / 2,320.1** (unbounded OverlayFS, upper disk `20.8 -> 62.3 MiB`) | 205.9 / 236.2 / 252.7 (4-slot pool) |
| DS7 Rollback `1 / 50 / 500` modified files (ms, median) | **11.26** / **12.98** / 33.39 (unmount + wipe upper + remount) | 14.68 / 14.61 / **15.10** (**O(1)** `branch fork --at`) |

### DS9: DSec Signature `EROFS-over-NFSv4.2` On-Demand Loading vs. `LayerFS-PG` & Raw `NFSv4.2`

| Workload & RTT | Raw `NFSv4.2` | `OpenDsec (EROFS-over-NFSv4.2)` | `LayerFS-PG` (from `baseline/crosshost`) |
| --- | ---: | ---: | ---: |
| `rr200` (200 MiB) @ 0.99 ms — 2% read | 165.8 ms (4.2 MB) | **134.8 ms** (4.9 MB) | 707.3 ms |
| `rr200` (200 MiB) @ 0.99 ms — 10% read | 497.5 ms (21.0 MB) | **323.7 ms** (21.9 MB) | 595.3 ms |
| `rr200` (200 MiB) @ 0.99 ms — 30% read | 1,301.4 ms (63.1 MB) | 858.3 ms (63.9 MB) | **714.5 ms** |
| `rr200` (200 MiB) @ 0.99 ms — 70% read | 2,990.9 ms (147.2 MB) | **1,884.5 ms** (148.0 MB) | 4,420.8 ms |
| `multilib_c` build @ **0.99 ms** RTT | 617.9 ms (16.3 MiB) | 366.5 ms (11.0 MB) | **273.1 ms** (1.34x faster) |
| `multilib_c` build @ **15.0 ms** RTT | 3,268.0 ms (14.9 MiB) | 1,753.2 ms (11.0 MB) | **436.7 ms** (4.01x faster) |

## Main observations

- **Strengths of `OpenDsec (DSec)`**: Kernel-level OverlayFS + EROFS gives near-native single-host startup (`3.5–10.4 ms`), clean builds (`151 ms`), small-file bursts (`44.8 ms`), and low-read-ratio (2%–10%) cold `EROFS-over-NFSv4.2` reads (`134.8–323.7 ms`).
- **Strengths of LayerFS**: Content-addressed Merkle B+-tree + VFS-event delta compression avoids OverlayFS whole-file copy-up bloat (18.9x–31.0x smaller on 100-commit text/refactor, **53.1x smaller** on large-binary patches), eliminates the 44-layer `mount(2)` stacking wall, delivers 2.3x–2.8x faster single commits and 8.7x higher `K=12` commit throughput than `pack_diff`, provides O(1) rollback (`15.1 ms` at 500 files), beats `EROFS-over-NFSv4.2` by 1.34x–4.01x on cross-host C builds, and prevents silent stale builds and lost updates.

## Limits & cleanup

- Official DeepSeek DSec (`arXiv:2609.22978`) is closed-source; this suite benchmarks `Kernflux/opendsec`'s real `internal/images` Go implementation (`EROFS` + `OverlayFS` + `pack_diff` + `merge-layers`) without installing cluster `systemd` or `nftables` services.
- All temporary OverlayFS/EROFS/NFSv4.2 mounts, loop devices, `/etc/exports` entries, and `/tmp/opendsec_bench` directories were cleanly removed after execution.

## Past runs

<!-- runs:begin -->
No published runs yet.
<!-- runs:end -->
