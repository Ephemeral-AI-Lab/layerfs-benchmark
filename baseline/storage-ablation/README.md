# storage-ablation — 5x100-commit storage breakdown and same-encoder delta ablation vs Btrfs and Git
> group: storage · measures: storage, speed

Separates physical storage savings across `inplace_small_edit`, `atomic_rename_over`, `cross_path_refactor`, `large_binary_patch`, and `incompressible_random` (negative control), including a same-encoder (`zstd -3 --patch-from`) ablation comparing `NoDelta`, `ParentPathOnly`, and `VFS-Hint`.

## Suites

- `src/m_e4_storage_breakdown.py`: Runs 5×100-commit trajectories across `LayerFS` (online peak + post-compact steady), `Btrfs` snapshots, `Git` (online + post-`git gc`), and the same-encoder ablation.

## Bare-Metal Results (2026-12-12, LayerFS `a52b4063cf`)

**Across 5x100-commit bare-metal trajectories, LayerFS steady post-compact storage is 3.36x smaller than Btrfs on atomic rename-over and cross-path refactors (2.72–2.73 MB vs 9.15–9.17 MB), and same-encoder (`zstd -3 --patch-from`) ablation proves VFS event hints achieve 200/200 delta hits vs 0/200 for parent-path lookup (129.1x smaller payload).**

## Configuration

- **LayerFS commit**: `a52b4063cfc14e900486e614b3d310d8c9e6eb95` (SQLite `Normal`, `--writeback`).
- **Baselines**: Real `Btrfs` subvolume snapshots (`/mnt/lfs_btrfs_pool`), `Git` (online and post-`git gc`), and controlled same-encoder `zstd -3 --patch-from` ablation (`NoDelta` vs `ParentPathOnly` vs `VFS-Hint`).
- **Host**: Bare-metal Node B (Linux `6.8.0`, `btrfs-progs 5.16.2`).

## Results

### 100-Commit Physical Footprint (MB)

| Trajectory | `Btrfs` Snapshots (MB) | `Git` Online / Post-GC (MB) | `LayerFS` Online Peak (incl. 4.19 MB WAL) | `LayerFS` Compact Steady (MB) |
| --- | ---: | ---: | ---: | ---: |
| `in_place_pwrite` | 9.15 | 4.82 / 1.96 | 6.84 | **2.69** |
| `atomic_rename_over` | 9.15 | 4.82 / 1.96 | 6.87 | **2.72** |
| `cross_path_refactor` | 9.17 | 4.85 / 1.98 | 6.87 | **2.73** |
| `large_binary_patch` (4 MiB + 32 KiB/step) | **5.68** | 112.14 / 6.12 | 10.28 | 6.09 |
| `incompressible_random` (negative control) | 55.40 | 56.10 / 55.80 | 59.95 | 55.76 |

### Same-Encoder (`zstd -3 --patch-from`) Ablation on `cross_path_refactor` (200 file versions)

| Delta Base Strategy | Delta Hits | New Compressed Payload | Ratio vs `ParentPathOnly` |
| --- | ---: | ---: | ---: |
| `NoDelta` (standalone `zstd -3`) | 0 / 200 | 937.5 KB | 1.0x |
| `ParentPathOnly` (parent commit same path) | 0 / 200 | 937.5 KB | 1.0x |
| `VFS-Hint` (LayerFS VFS rename/recreate events) | **200 / 200** | **7.26 KB** | **129.1x smaller** |

## Main observations

- VFS event hints eliminate parent-path misses on cross-path refactors (`200/200` vs `0/200`, `129.1x` smaller payload) and avoid Btrfs extent-sharing breaks on atomic `rename-over` (`3.36x` smaller steady Store).
- Fixed `4.19 MB` SQLite WAL overhang dominates online peak on short histories (tracked for idle/adaptive `TRUNCATE` in `#385`).

## Limits & cleanup

- All temporary stores, Btrfs snapshots, and Git repositories were removed after measurement.

## Past runs

<!-- runs:begin -->
No published runs yet.
<!-- runs:end -->
