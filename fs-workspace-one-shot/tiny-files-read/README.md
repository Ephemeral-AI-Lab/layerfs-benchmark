# tiny-files-read — stat, read and walk time on trees of tiny files, and Mount time by tree size
> group: workspace · measures: speed

| Item | Value |
| --- | --- |
| Spec | [layerfs-project#219](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/219) (cases and commands) |
| Campaign rules | [layerfs-project#218](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/218) |
| Cases | T1–T3 × 1k, 10k, 100k files (9 rows) |
| Image | `layerfs-bench:v2` ([image/](../../image/)) |
| Runner | [shared/](../../shared/) |

Run with:

```bash
python3 fs-workspace-one-shot/tiny-files-read/src/run.py --env <env.json>
```

The [Windows read-only adapter](WINDOWS.md) uses the same nine commands and
fixture generator with native Windows NFS, direct NTFS and WSL2 ext4 arms.
It records unavailable cases individually and leaves Commit unrun.

## Past runs

<!-- runs:begin -->
| Date | LayerFS commit | Outcome | Report |
| --- | --- | --- | --- |
| 2026-12-25 | `47cbcf6c45` (macos-nfs) | 8 of 9 rows ran; 1 failed; all times are diagnostics; macOS native NFS (Apple M2, 4-PR NFS #1483+#1448+#1467+#1466, layerfs-project#423), not the Linux reference host | [report](../../result/2026-12-25/tiny-files-read/47cbcf6c4567d7705478aa56e2eeec27cc86f335/macos-nfs/report.md) |
| 2026-12-25 | `068bba1d61` (macos-nfs) | 8 of 9 rows ran; 1 failed; all times are diagnostics; macOS native NFS (Apple M2, upstream main, layerfs-project#423), not the Linux reference host | [report](../../result/2026-12-25/tiny-files-read/068bba1d6142c27d3618e9c145cf58447d607ccc/macos-nfs/report.md) |
| 2026-12-25 | `00e4ede46e` (macos-nfs) | 8 of 9 rows ran; 1 failed; all times are diagnostics; macOS native NFS (Apple M2, archived 14-PR legacy, layerfs-project#423), not the Linux reference host | [report](../../result/2026-12-25/tiny-files-read/00e4ede46e79730ad19efe4319873e3ef73e8fce/macos-nfs/report.md) |
| 2026-12-10 | `8c23ee95ff` (postgresql) | 8 of 9 rows ran; 1 failed; all times are diagnostics; macOS host (Apple M3 Max, Docker Desktop), not the reference machine | [report](../../result/2026-12-10/tiny-files-read/8c23ee95ffc8d0e1c4387d0da8af2a9364809939/postgresql/report.md) |
| 2026-12-10 | `8c23ee95ff` | 9 of 9 rows ran; none failed; all times are diagnostics; macOS host (Apple M3 Max, Docker Desktop), not the reference machine | [report](../../result/2026-12-10/tiny-files-read/8c23ee95ffc8d0e1c4387d0da8af2a9364809939/report.md) |
| 2026-12-03 | `c85cef5569` (postgresql) | 8 of 9 rows ran; 1 failed; all times are diagnostics | [report](../../result/2026-12-03/tiny-files-read/c85cef5569001736d6292411f3ecbcb5658c1e12/postgresql/report.md) |
| 2026-12-02 | `c85cef5569` | 9 of 9 rows ran; none failed; all times are diagnostics | [report](../../result/2026-12-02/tiny-files-read/c85cef5569001736d6292411f3ecbcb5658c1e12/report.md) |
<!-- runs:end -->
