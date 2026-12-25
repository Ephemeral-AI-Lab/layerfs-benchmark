# file-reads — file read, stat, list, glob and grep time without a Workspace
> group: file-calls · measures: speed

| Item | Value |
| --- | --- |
| Spec | [layerfs-project#222](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/222) (cases and commands) |
| Campaign rules | [layerfs-project#218](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/218) |
| Cases | FR1–FR6 (10 rows) |
| Image | `layerfs-bench:v2` ([image/](../../image/)) |
| Runner | [shared/](../../shared/) |

Run with:

```bash
python3 fs-store-calls/file-reads/src/run.py --env <env.json>
```

## Past runs

<!-- runs:begin -->
| Date | LayerFS commit | Outcome | Report |
| --- | --- | --- | --- |
| 2026-12-25 | `47cbcf6c45` (macos-nfs) | 10 of 10 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, 4-PR NFS #1483+#1448+#1467+#1466, layerfs-project#423), not the Linux reference host | [report](../../result/2026-12-25/file-reads/47cbcf6c4567d7705478aa56e2eeec27cc86f335/macos-nfs/report.md) |
| 2026-12-25 | `068bba1d61` (macos-nfs) | 10 of 10 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, upstream main, layerfs-project#423), not the Linux reference host | [report](../../result/2026-12-25/file-reads/068bba1d6142c27d3618e9c145cf58447d607ccc/macos-nfs/report.md) |
| 2026-12-25 | `00e4ede46e` (macos-nfs) | 10 of 10 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, archived 14-PR legacy, layerfs-project#423), not the Linux reference host | [report](../../result/2026-12-25/file-reads/00e4ede46e79730ad19efe4319873e3ef73e8fce/macos-nfs/report.md) |
| 2026-12-10 | `8c23ee95ff` (postgresql) | 9 of 10 rows ran; 1 failed; all times are diagnostics; macOS host (Apple M3 Max, Docker Desktop), not the reference machine | [report](../../result/2026-12-10/file-reads/8c23ee95ffc8d0e1c4387d0da8af2a9364809939/postgresql/report.md) |
| 2026-12-10 | `8c23ee95ff` | 10 of 10 rows ran; none failed; all times are diagnostics; macOS host (Apple M3 Max, Docker Desktop), not the reference machine | [report](../../result/2026-12-10/file-reads/8c23ee95ffc8d0e1c4387d0da8af2a9364809939/report.md) |
| 2026-12-03 | `c85cef5569` (postgresql) | 7 of 10 rows ran; 3 failed; all times are diagnostics | [report](../../result/2026-12-03/file-reads/c85cef5569001736d6292411f3ecbcb5658c1e12/postgresql/report.md) |
| 2026-12-02 | `c85cef5569` | 8 of 10 rows ran; 2 failed; all times are diagnostics | [report](../../result/2026-12-02/file-reads/c85cef5569001736d6292411f3ecbcb5658c1e12/report.md) |
<!-- runs:end -->
