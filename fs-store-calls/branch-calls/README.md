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
| 2026-12-03 | `c85cef5569` (postgresql) | 15 of 15 rows ran; none failed; all times are diagnostics | [report](../../result/2026-12-03/branch-calls/c85cef5569001736d6292411f3ecbcb5658c1e12/postgresql/report.md) |
| 2026-12-02 | `c85cef5569` | 15 of 15 rows ran; none failed; all times are diagnostics | [report](../../result/2026-12-02/branch-calls/c85cef5569001736d6292411f3ecbcb5658c1e12/report.md) |
<!-- runs:end -->
