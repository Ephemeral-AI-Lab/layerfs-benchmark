# branch-calls — branch fork, get, publish, list and remove time as the number of Branches grows
> group: file-calls · measures: speed

| Item | Value |
| --- | --- |
| Spec | [layerfs-project#222](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/222) (cases and commands) |
| Campaign rules | [layerfs-project#218](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/218) |
| Cases | B1, B3, B5, B6, B7 × N = 1, 100, 1,000 (15 rows) |
| Image | `layerfs-bench:v2` ([image/](../../image/)) |
| Runner | [shared/](../../shared/) |

Run with:

```bash
python3 fs-store-calls/branch-calls/src/run.py --env <env.json>
```

## Past runs

<!-- runs:begin -->
| Date | LayerFS commit | Outcome | Report |
| --- | --- | --- | --- |
| 2026-12-25 | `47cbcf6c45` (macos-nfs) | 15 of 15 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, 4-PR NFS #1483+#1448+#1467+#1466, layerfs-project#423), not the Linux reference host | [report](../../result/2026-12-25/branch-calls/47cbcf6c4567d7705478aa56e2eeec27cc86f335/macos-nfs/report.md) |
| 2026-12-25 | `068bba1d61` (macos-nfs) | 15 of 15 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, upstream main, layerfs-project#423), not the Linux reference host | [report](../../result/2026-12-25/branch-calls/068bba1d6142c27d3618e9c145cf58447d607ccc/macos-nfs/report.md) |
| 2026-12-25 | `00e4ede46e` (macos-nfs) | 15 of 15 rows ran; none failed; all times are diagnostics; macOS native NFS (Apple M2, archived 14-PR legacy, layerfs-project#423), not the Linux reference host | [report](../../result/2026-12-25/branch-calls/00e4ede46e79730ad19efe4319873e3ef73e8fce/macos-nfs/report.md) |
| 2026-12-10 | `8c23ee95ff` (postgresql) | 15 of 15 rows ran; none failed; all times are diagnostics; macOS host (Apple M3 Max, Docker Desktop), not the reference machine | [report](../../result/2026-12-10/branch-calls/8c23ee95ffc8d0e1c4387d0da8af2a9364809939/postgresql/report.md) |
| 2026-12-10 | `8c23ee95ff` | 15 of 15 rows ran; none failed; all times are diagnostics; macOS host (Apple M3 Max, Docker Desktop), not the reference machine | [report](../../result/2026-12-10/branch-calls/8c23ee95ffc8d0e1c4387d0da8af2a9364809939/report.md) |
| 2026-12-03 | `c85cef5569` (postgresql) | 15 of 15 rows ran; none failed; all times are diagnostics | [report](../../result/2026-12-03/branch-calls/c85cef5569001736d6292411f3ecbcb5658c1e12/postgresql/report.md) |
| 2026-12-02 | `c85cef5569` | 15 of 15 rows ran; none failed; all times are diagnostics | [report](../../result/2026-12-02/branch-calls/c85cef5569001736d6292411f3ecbcb5658c1e12/report.md) |
<!-- runs:end -->
