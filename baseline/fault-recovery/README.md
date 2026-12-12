# fault-recovery — Commit-boundary fault injection (F1-F4) and kernel dm-flakey power-loss recovery (F5)
> group: workspace · measures: speed

Injects faults across the commit boundary: pre-commit worker kill (`F1`), post-commit pre-ACK TCP drop (`F2`), post-ACK worker kill (`F3`), PostgreSQL 17.12 `SIGKILL` crash recovery (`F4`), and Linux kernel `dm-flakey` (`drop_writes`) power-loss recovery (`F5`).

## Suites

- `src/m_e6_faults.py`: `PgWireFaultProxy` wire/process/PG `SIGKILL` fault injection (`30` verified hits per point).
- `src/m_e6_f5_dm_flakey.py`: Kernel `dm-flakey v1.5.0` block-layer power-loss injection (`SQLite Normal` and `PostgreSQL 17.12 synchronous_commit=on`).

## Bare-Metal Results (2026-12-12, LayerFS `a52b4063cf`)

**Across 150 wire/process/PG `SIGKILL` fault trials (`F1`–`F4`) and 30 Linux kernel `dm-flakey` (`drop_writes`) power-loss trials (`F5`), LayerFS produced 0 corrupted databases, 0 mixed/torn trees, 0 duplicate commits, and 15/15 power-loss retention under PostgreSQL 17.12 (`synchronous_commit=on`, 258.1 ms p50 WAL recovery).**

## Configuration

- **LayerFS commit**: `a52b4063cfc14e900486e614b3d310d8c9e6eb95`.
- **Host**: Bare-metal Node B (Linux `6.8.0-138-generic`, `dm-flakey v1.5.0`, PostgreSQL `17.12`).
- **Injection points**: `F1` pre-commit worker kill, `F2` post-commit pre-ACK TCP RST (`PgWireFaultProxy`), `F3` post-ACK worker kill, `F4` mid-commit PG 17.12 `SIGKILL`, `F5a` SQLite `Normal` (`synchronous=NORMAL`) over `dm-flakey drop_writes`, `F5b` PG 17.12 (`synchronous_commit=on, fsync=on, full_page_writes=on`) over `dm-flakey drop_writes`.

## Results

| Fault Scenario | Verified Trials | ACKed Retained | Atomically Rolled Back | DB Corrupted | Mixed Trees | Recovery p50 (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `control` (no fault, PG 17.12) | 30 | 30 / 30 | 0 | **0** | **0** | — |
| `F1` pre-commit worker kill (PG 17.12) | 30 | — (un-ACKed) | 30 / 30 | **0** | **0** | — |
| `F2` post-commit pre-ACK TCP drop (PG 17.12) | 30 | 30 / 30 (committed) | 0 | **0** | **0** | — |
| `F3` post-ACK worker kill (PG 17.12) | 30 | 30 / 30 | 0 | **0** | **0** | — |
| `F4` mid-commit PG 17.12 `SIGKILL` | 30 | 30 / 30 | 0 | **0** | **0** | **224.80** |
| `F5a` `dm-flakey` power cut — SQLite `Normal` | 15 | 15 / 15 | 0 | **0** | **0** | **99.52** |
| `F5b` `dm-flakey` power cut — PG 17.12 `sync=on` | 15 | **15 / 15** | 0 | **0** | **0** | **258.13** |

## Main observations

- Independent client verification of coupled file pairs (`/state.txt == /mirror.txt` and C probe builds) confirmed atomic commit visibility across all 180 trials (`0` mixed trees, `0` DB corruption).
- Per SQLite's formal durability contract, `SQLite Normal` (`synchronous=NORMAL`) is classified conservatively as process-crash durable and power-loss crash-consistent (atomic), whereas PostgreSQL `synchronous_commit=on` (`F5b`) strictly enforces power-loss zero-loss retention via `fsync()` before ACK.

## Limits & cleanup

- All `dmsetup` devices, loopback files, mounts, and temporary PostgreSQL instances were torn down cleanly (`dmsetup ls`: `No devices found`).

## Past runs

<!-- runs:begin -->
No published runs yet.
<!-- runs:end -->
