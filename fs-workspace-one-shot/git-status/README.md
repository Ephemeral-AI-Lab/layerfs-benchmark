# git-status — git status time on a Git checkout of the tiny-file tree
> group: workspace · measures: speed

| Item | Value |
| --- | --- |
| Spec | [layerfs-project#219](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/219) (cases and commands) |
| Campaign rules | [layerfs-project#218](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/218) |
| Cases | T7 × 1k, 10k, 100k files (3 rows) |
| Image | `layerfs-bench:v2` ([image/](../../image/)) |
| Runner | [shared/](../../shared/) |

Run with:

```bash
python3 fs-workspace-one-shot/git-status/src/run.py --env <env.json>
```

## Past runs

<!-- runs:begin -->
| Date | LayerFS commit | Outcome | Report |
| --- | --- | --- | --- |
| 2026-12-25 | `47cbcf6c45` (macos-nfs) | 3 of 3 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, 4-PR NFS #1483+#1448+#1467+#1466, layerfs-project#423), not the Linux reference host | [report](../../result/2026-12-25/git-status/47cbcf6c4567d7705478aa56e2eeec27cc86f335/macos-nfs/report.md) |
| 2026-12-25 | `068bba1d61` (macos-nfs) | 3 of 3 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, upstream main, layerfs-project#423), not the Linux reference host | [report](../../result/2026-12-25/git-status/068bba1d6142c27d3618e9c145cf58447d607ccc/macos-nfs/report.md) |
| 2026-12-25 | `00e4ede46e` (macos-nfs) | 3 of 3 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, archived 14-PR legacy, layerfs-project#423), not the Linux reference host | [report](../../result/2026-12-25/git-status/00e4ede46e79730ad19efe4319873e3ef73e8fce/macos-nfs/report.md) |
| 2026-12-10 | `8c23ee95ff` (postgresql) | 2 of 3 rows ran; 1 failed; all times are diagnostics; macOS host (Apple M3 Max, Docker Desktop), not the reference machine | [report](../../result/2026-12-10/git-status/8c23ee95ffc8d0e1c4387d0da8af2a9364809939/postgresql/report.md) |
| 2026-12-10 | `8c23ee95ff` | 3 of 3 rows ran; none failed; all times are diagnostics; macOS host (Apple M3 Max, Docker Desktop), not the reference machine | [report](../../result/2026-12-10/git-status/8c23ee95ffc8d0e1c4387d0da8af2a9364809939/report.md) |
| 2026-12-03 | `c85cef5569` (postgresql) | 2 of 3 rows ran; 1 failed; all times are diagnostics | [report](../../result/2026-12-03/git-status/c85cef5569001736d6292411f3ecbcb5658c1e12/postgresql/report.md) |
| 2026-12-02 | `c85cef5569` | 2 of 3 rows ran; 1 failed; all times are diagnostics | [report](../../result/2026-12-02/git-status/c85cef5569001736d6292411f3ecbcb5658c1e12/report.md) |
<!-- runs:end -->
