# concurrent-commits — Commit time when K Workspaces on K Branches commit at once
> group: workspace · measures: speed

| Item | Value |
| --- | --- |
| Spec | [layerfs-project#220](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/220) (cases and commands) |
| Campaign rules | [layerfs-project#218](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/218) |
| Cases | W3 × K = 2, 4, 8 (3 rows) |
| Image | `layerfs-bench:v2` ([image/](../../image/)) |
| Runner | [shared/](../../shared/) |

Run with:

```bash
python3 fs-workspace-lifecycle/concurrent-commits/src/run.py --env <env.json>
```

## Past runs

<!-- runs:begin -->
| Date | LayerFS commit | Outcome | Report |
| --- | --- | --- | --- |
| 2026-12-03 | `c85cef5569` (postgresql) | 3 of 3 rows ran; none failed; all times are diagnostics | [report](../../result/2026-12-03/concurrent-commits/c85cef5569001736d6292411f3ecbcb5658c1e12/postgresql/report.md) |
| 2026-12-02 | `c85cef5569` | 3 of 3 rows ran; none failed; all times are diagnostics | [report](../../result/2026-12-02/concurrent-commits/c85cef5569001736d6292411f3ecbcb5658c1e12/report.md) |
<!-- runs:end -->
