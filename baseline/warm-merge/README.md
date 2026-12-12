# warm-merge — Warm-build correctness and incremental rebuild overhead after branch merge and cross-host handoff
> group: workspace · measures: speed

Verifies that divergent header/source edits merged in both orders (`A<-B` and `B<-A`, plus `+3s` clock skew) never silently accept stale compiled artifacts across `MultiLib-C` (GNU `make`) and `Rust/Cargo` (158 MiB offline workspace).

## Suites

- `src/setup_rust_ws.py`: Generates the reproducible 158 MiB offline Rust/Cargo workspace fixture.
- `src/m_e3_warm_merge.py` + `src/m_e3_worker.py`: 9-scenario (`C0`–`C8`, `N=5` reps) warm-build verification harness.

## Bare-Metal Results (2026-12-12, LayerFS `a52b4063cf`)

**Warm-build merge verification passed 45/45 scenarios (0 stale binaries accepted) on `Rust/Cargo` (158 MiB) and 35/45 on `MultiLib-C` at locked commit `a52b4063cf`, uncovering an asymmetric `A<-B` GNU `make` merge-mtime bug that was subsequently fixed in `Ephemeral-AI-Lab/layerfs#1137`.**

## Configuration

- **LayerFS commit**: `a52b4063cfc14e900486e614b3d310d8c9e6eb95` (evaluated unmodified; bug fix tracked in `Ephemeral-AI-Lab/layerfs#1137`).
- **Workloads**: `MultiLib-C` (34 MiB: `sqlite3 3.47.2 + lua 5.4.7 + zlib + deps/common.h` with GNU `make`) and `Rust/Cargo` (158 MiB offline workspace with vendored `serde`, `serde_json`, `blake3`, `crc32fast` + 5 crates).
- **Scenarios**: 9 scenarios (`C0` negative stale-binary control, `C1a` `A<-B`, `C1b` `B<-A`, `C2` disjoint edits, `C3` same-path conflict refusal, `C4` delete/recreate, `C5` old-branch readback, `C6` `.lww` derived conflict, `C8` `+3s` clock skew), `N=5` repetitions each on bare-metal Node A + Node B.

## Results

| Ecosystem | Negative Stale Control (`C0`) | Total Passed | Stale Binary Accepted | Key Finding |
| --- | ---: | ---: | ---: | --- |
| `Rust/Cargo` (158 MiB) | **100% caught** | **45 / 45** | **0** | All merge orders & `+3s` skew correct; cross-mount path change triggers 24–25 crate rebuilds (`8.2–9.1 s`, tracked in `#383`) |
| `MultiLib-C` (34 MiB, GNU `make`) | **100% caught** | **35 / 45** | **10 / 45** (`C1a` & `C8`) | `B<-A` (`C1b`) passed 5/5; `A<-B` (`C1a`, `C8`) skipped `mod_2.o` (3/4 `.o` rebuilt) because merge only restamped `theirs`, not `base -> ours` non-derived files when `/.lww` artifacts changed |

## Main observations

- Real runtime output fingerprinting (`OUT=HDR_M1_M2_...`) against clean rebuilds caught a real asymmetric merge-mtime bug in `branch_time.rs` that exit-code-only checks miss.
- Fixed symmetrically in `Ephemeral-AI-Lab/layerfs#1137` (`+166` production LOC, 3 new deterministic regression tests).

## Limits & cleanup

- Optional `Ori` (SOSP'13) comparison was gated out due to missing legacy `scons` / `libboost` / `libfuse` build dependencies; single-host comparison against `deltabox-lite v0.5.0` is recorded in `baseline/deltabox-lite/`.
- All temporary workspaces, PG databases, and daemons were cleaned up after each repetition.

## Past runs

<!-- runs:begin -->
No published runs yet.
<!-- runs:end -->
