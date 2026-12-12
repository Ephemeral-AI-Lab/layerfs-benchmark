# baseline
> run order: 6

External system baselines and bare-metal paper evaluation suites comparing LayerFS against DeltaBox Lite, DeepSeek DSec (OpenDsec), Btrfs send/receive, NFSv4.2, warm rsync, full tar/TCP, Git, and native ext4 across readiness, builds, storage, concurrency, warm-build merge semantics, and crash/power-loss recovery.

Spec: [layerfs-project#365](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/365)

Each external project or evaluation axis lives in its own folder under `baseline/` so additional external systems can be added side by side:

| Suite | What it compares |
| --- | --- |
| [deltabox-lite](deltabox-lite/) | LayerFS vs `deltabox-lite v0.5.0` (D1–D8: readiness, builds, small-file bursts, 100-commit storage, concurrent writes, RSS scaling, rollback, warm-build semantics, Rust/Cargo, `--durable`) |
| [opendsec](opendsec/) | LayerFS vs DeepSeek DSec via `Kernflux/opendsec` (DS1–DS9: EROFS + OverlayFS + `pack_diff` readiness, builds, 100-commit storage & 44-layer limit, warm-build semantics, concurrency, rollback, Rust/Cargo, `EROFS-over-NFSv4.2`) |
| [crosshost](crosshost/) | Cross-host continuation 2D win/loss boundary (`LayerFS-PG` vs `Btrfs send/receive` vs `NFSv4.2` vs `warm_rsync` vs `full_tar_tcp`) |
| [warm-merge](warm-merge/) | Warm-build semantic verification after divergent branch merge and cross-host handoff (`MultiLib-C` + `Rust/Cargo`) |
| [storage-ablation](storage-ablation/) | 5×100-commit storage mechanism breakdown and same-encoder (`zstd -3 --patch-from`) ablation vs `Btrfs` and `Git` |
| [fault-recovery](fault-recovery/) | Commit-boundary fault injection (`F1`–`F4` wire/process/PG `SIGKILL`) and kernel `dm-flakey` power-loss recovery (`F5`) |
