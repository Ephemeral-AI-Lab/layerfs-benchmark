# directory-ops — time to rename and delete a large directory and build a deep path
> group: workspace · measures: speed

| Item | Value |
| --- | --- |
| Spec | [layerfs-project#219](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/219) (cases and commands) |
| Campaign rules | [layerfs-project#218](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/218) |
| Cases | N1–N3 (3 rows) |
| Image | `layerfs-bench:v2` ([image/](../../image/)) |
| Runner | [shared/](../../shared/) |

Run with:

```bash
python3 fs-workspace-one-shot/directory-ops/src/run.py --env <env.json>
```

## Past runs

<!-- runs:begin -->
| Date | LayerFS commit | Outcome | Report |
| --- | --- | --- | --- |
| 2026-12-03 | `c85cef5569` (postgresql) | 3 of 3 rows ran; none failed; all times are diagnostics | [report](../../result/2026-12-03/directory-ops/c85cef5569001736d6292411f3ecbcb5658c1e12/postgresql/report.md) |
| 2026-12-02 | `c85cef5569` | 3 of 3 rows ran; none failed; all times are diagnostics | [report](../../result/2026-12-02/directory-ops/c85cef5569001736d6292411f3ecbcb5658c1e12/report.md) |
<!-- runs:end -->
