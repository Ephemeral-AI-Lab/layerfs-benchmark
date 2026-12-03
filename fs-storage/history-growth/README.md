# history-growth — Store bytes as edit history and Branches grow
> group: storage · measures: storage

| Item | Value |
| --- | --- |
| Spec | [layerfs-project#221](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/221) (cases and commands) |
| Campaign rules | [layerfs-project#218](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/218) |
| Cases | H01–H03 (3 rows) |
| Image | `layerfs-bench:v2` ([image/](../../image/)) |
| Runner | [shared/](../../shared/) |

Run with:

```bash
python3 fs-storage/history-growth/src/run.py --env <env.json>
```

## Past runs

<!-- runs:begin -->
| Date | LayerFS commit | Outcome | Report |
| --- | --- | --- | --- |
| 2026-12-03 | `c85cef5569` (postgresql) | 3 of 3 rows ran; none failed | [report](../../result/2026-12-03/history-growth/c85cef5569001736d6292411f3ecbcb5658c1e12/postgresql/report.md) |
| 2026-12-02 | `c85cef5569` | 3 of 3 rows ran; none failed | [report](../../result/2026-12-02/history-growth/c85cef5569001736d6292411f3ecbcb5658c1e12/report.md) |
<!-- runs:end -->
