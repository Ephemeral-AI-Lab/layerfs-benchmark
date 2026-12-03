# branch-count — Mount and Commit time as the number of Branches grows
> group: workspace · measures: speed

| Item | Value |
| --- | --- |
| Spec | [layerfs-project#220](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/220) (cases and commands) |
| Campaign rules | [layerfs-project#218](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/218) |
| Cases | B2, B4 × N = 1, 100, 1,000 (6 rows) |
| Image | `layerfs-bench:v2` ([image/](../../image/)) |
| Runner | [shared/](../../shared/) |

Run with:

```bash
python3 fs-workspace-lifecycle/branch-count/src/run.py --env <env.json>
```

## Past runs

<!-- runs:begin -->
| Date | LayerFS commit | Outcome | Report |
| --- | --- | --- | --- |
| 2026-12-03 | `c85cef5569` (postgresql) | 6 of 6 rows ran; none failed; all times are diagnostics | [report](../../result/2026-12-03/branch-count/c85cef5569001736d6292411f3ecbcb5658c1e12/postgresql/report.md) |
| 2026-12-02 | `c85cef5569` | 6 of 6 rows ran; none failed; all times are diagnostics | [report](../../result/2026-12-02/branch-count/c85cef5569001736d6292411f3ecbcb5658c1e12/report.md) |
<!-- runs:end -->
