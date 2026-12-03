# smallfile — two-worker small-file create, read, stat, rename and delete time
> group: workspace · measures: speed

| Item | Value |
| --- | --- |
| Spec | [layerfs-project#223](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/223) (cases and commands) |
| Campaign rules | [layerfs-project#218](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/218) |
| Cases | L01–L05 (5 rows) |
| Image | `layerfs-bench:v2` ([image/](../../image/)) |
| Runner | [shared/](../../shared/) |

Run with:

```bash
python3 fs-basic/smallfile/src/run.py --env <env.json>
```

## Past runs

<!-- runs:begin -->
| Date | LayerFS commit | Outcome | Report |
| --- | --- | --- | --- |
| 2026-12-03 | `c85cef5569` (postgresql) | 5 of 5 rows ran; none failed; all times are diagnostics | [report](../../result/2026-12-03/smallfile/c85cef5569001736d6292411f3ecbcb5658c1e12/postgresql/report.md) |
| 2026-12-02 | `c85cef5569` | 5 of 5 rows ran; none failed; all times are diagnostics | [report](../../result/2026-12-02/smallfile/c85cef5569001736d6292411f3ecbcb5658c1e12/report.md) |
<!-- runs:end -->
