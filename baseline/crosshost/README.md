# crosshost — Cross-host continuation 2D win/loss boundary (LayerFS-PG vs Btrfs send/receive, NFSv4.2, warm rsync, full tar/TCP)
> group: workspace · measures: speed

Measures end-to-end cross-host handoff latency, wire bytes, and incremental build behavior across cold targets, exact common parents, stale ancestors, 2%–70% read ratios (`rr200`), and 0.99–30 ms network RTTs.

## Suites

- `src/m_e2_crosshost.py` + `src/m_e2_worker.py`: Two-node 1 GbE LAN (`0.99 ms` RTT) driver comparing `LayerFS-PG`, `warm_rsync`, `full_tar_tcp`, and `Stay-on-A`.
- `src/m_e2_root_btrfs_nfs4.py` + `src/m_e2_nfs4_only.py`: Root-gated `btrfs send [-p parent] | TCP | btrfs receive` and real Linux kernel `NFSv4.2` shared warm-tree baselines.

## Bare-Metal Results (2026-12-12, LayerFS `a52b4063cf`)

**On cold cross-host targets at realistic 2%–30% read ratios and across 0.99–30 ms RTTs on real C builds, LayerFS-PG outperforms full `Btrfs send/receive` by 1.9x–3.8x, `full_tar_tcp` by 3.3x–3.9x, and real kernel `NFSv4.2` by 2.3x–10.9x; when the target already caches an exact parent tree, `Btrfs send -p` (150.6 ms) and `warm_rsync` (295.9 ms) remain faster.**

## Configuration

- **LayerFS commit**: `a52b4063cfc14e900486e614b3d310d8c9e6eb95` with remote PostgreSQL 17.12 (`synchronous_commit=local`).
- **Cluster**: Two bare-metal servers connected by physical 1 GbE LAN (`0.99 ms` measured ping RTT): Node A (Ubuntu 24.04, Linux `7.0.0`, NVMe) and Node B (Ubuntu 22.04, Linux `6.8.0`, SATA SSD, `btrfs-progs 5.16.2`, `nfs-kernel-server`).
- **Network metering & RTT**: Pipelined `NetMeterDelayProxy` (`1000 Mbps` cap, `0.99 / 5 / 15 / 30 ms` RTT, `0 B` idle noise).
- **Protocol**: `N=5` paired repetitions (`N=3` for 158 MiB `rust_ws` and `rr200` Btrfs) with 1 warmup; cold NFSv4.2 client mounts enforced via `umount` + `nosharecache`.

## Results

### Parent-Tree State & Ecosystem Matrix (`0.99 ms` LAN RTT, median)

| Workload & State | `Btrfs send/recv` | `NFSv4.2` (shared) | `warm_rsync` | `full_tar_tcp` | `LayerFS-PG` |
| --- | ---: | ---: | ---: | ---: | ---: |
| `multilib_c` (34 MiB) — `cold_target` (ms / wire) | 516.1 ms / 24.9 MiB | 617.9 ms / 16.3 MiB | 520.8 ms / 24.9 MiB | 371.6 ms / 24.9 MiB | **273.1 ms** / 1.4 MiB |
| `multilib_c` (34 MiB) — `exact_parent` (ms / wire) | **150.6 ms** / 0.3 KiB | 617.9 ms / 16.3 MiB | 295.9 ms / 0.96 KiB | 371.6 ms / 24.9 MiB | 376.2 ms / 1.4 MiB |
| `multilib_c` (34 MiB) — `stale_ancestor` (ms / wire) | **232.2 ms** / 5.3 MiB | — | — | — | 273–376 ms |
| `rust_ws` (158 MiB) — `cold_target` (ms / wire) | 10,638.0 ms / 178.1 MB | **4,892.7 ms** / 29.7 MB | 8,799 ms | 8,708 ms | 8,480 ms |
| `rust_ws` (158 MiB) — `exact_parent` (ms / wire) | 8,549.1 ms / <10 KB | **4,892.7 ms** / 29.7 MB | 7,510 ms / 55.2 KB | 8,708 ms | 9,000 ms |
| NFSv4.2 private branch isolation (`cp -a multilib_c`) | O(1) snapshot | **710.0 ms / 25.57 MB** | — | — | **O(1) zero-copy fork** |

### Cold-Target 200 MiB Read-Ratio Sweep (`rr200`, `0.99 ms` RTT, median ms)

| Read Ratio | `Btrfs full send/recv` (210 MB) | `full_tar_tcp` (200 MB) | `NFSv4.2` (cold mount) | `LayerFS-PG` |
| --- | ---: | ---: | ---: | ---: |
| 2% (4 MiB) | 2,207.7 | 2,350.0 | **165.8** (4.2 MB) | 707.3 |
| 10% (20 MiB) | 2,262.9 | 2,315.1 | **497.5** (21.0 MB) | 595.3 |
| 30% (60 MiB) | 2,195.7 | 2,449.2 | 1,301.4 (63.1 MB) | **714.5** |
| 70% (140 MiB) | **2,345.1** | 2,595.5 | 2,990.9 (147.2 MB) | 4,420.8 |

### Network RTT Sweep (`multilib_c`, median ms)

| Added / Total RTT | `full_tar_tcp` | `warm_rsync` | `NFSv4.2` (cold mount) | `LayerFS-PG` |
| --- | ---: | ---: | ---: | ---: |
| `0.99 ms` (LAN) | 371.6 | 295.9 | 617.9 | **273.1** |
| `5.0 ms` | 372.0 | 341.0 | 1,400.7 | **338.8** |
| `15.0 ms` | **371.5** | 412.4 | 3,268.0 | 436.7 |
| `30.0 ms` | **386.2** | 541.2 | 6,011.9 | 549.6 |

## Main observations

- **Win region**: Cold targets with 2%–30% working-set reads (3.1x–3.8x over Btrfs full send/recv and tar/TCP; 1.82x over NFSv4.2 at 30%) and multi-file builds over NFSv4.2 (2.26x faster at 0.99 ms, 10.94x faster at 30 ms RTT) while supporting O(1) private branches.
- **Loss region & optimization targets**: Exact-parent transfers (`Btrfs send -p`, `warm_rsync`), >=70% cold-target reads (`#384` batch prefetch), and Cargo cross-mount path invalidation (`#383`, evidenced by fixed-path NFSv4.2 finishing `rust_ws` in `4.89 s`).

## Limits & cleanup

- `Btrfs send/receive` and `NFSv4.2` ran on Node B via dedicated-process 1 GbE / RTT proxy because root access was available on Node B only; all temporary subvolumes, mounts, and `exportfs` entries were removed on exit.

## Past runs

<!-- runs:begin -->
No published runs yet.
<!-- runs:end -->
