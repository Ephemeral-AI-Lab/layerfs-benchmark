# deltas — Store bytes for edits, by how the file is saved
> group: storage · measures: storage

| Item | Value |
| --- | --- |
| Spec | [layerfs-project#221](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/221) (cases and commands) |
| Campaign rules | [layerfs-project#218](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/218) |
| Cases | M03–M06, M08 (5 rows) |
| Image | `layerfs-bench:v2` ([image/](../../image/)) |
| Runner | [shared/](../../shared/) |

Run with:

```bash
python3 fs-storage/deltas/src/run.py --env <env.json>
```

## Past runs

<!-- runs:begin -->
| Date | LayerFS commit | Outcome | Report |
| --- | --- | --- | --- |
| 2026-12-03 | `c85cef5569` (postgresql) | 5 of 5 rows ran; none failed | [report](../../result/2026-12-03/deltas/c85cef5569001736d6292411f3ecbcb5658c1e12/postgresql/report.md) |
| 2026-12-02 | `c85cef5569` | 5 of 5 rows ran; none failed | [report](../../result/2026-12-02/deltas/c85cef5569001736d6292411f3ecbcb5658c1e12/report.md) |
<!-- runs:end -->
