# file-writes — file write, edit, rm, mkdir, mv, cp and apply time, one Commit each
> group: file-calls · measures: speed

| Item | Value |
| --- | --- |
| Spec | [layerfs-project#222](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/222) (cases and commands) |
| Campaign rules | [layerfs-project#218](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/218) |
| Cases | FW1–FW10 (10 rows) |
| Image | `layerfs-bench:v2` ([image/](../../image/)) |
| Runner | [shared/](../../shared/) |

Run with:

```bash
python3 fs-store-calls/file-writes/src/run.py --env <env.json>
```

## Past runs

<!-- runs:begin -->
| Date | LayerFS commit | Outcome | Report |
| --- | --- | --- | --- |
| 2026-12-10 | `8c23ee95ff` (postgresql) | 10 of 10 rows ran; none failed; all times are diagnostics; macOS host (Apple M3 Max, Docker Desktop), not the reference machine | [report](../../result/2026-12-10/file-writes/8c23ee95ffc8d0e1c4387d0da8af2a9364809939/postgresql/report.md) |
| 2026-12-10 | `8c23ee95ff` | 10 of 10 rows ran; none failed; all times are diagnostics; macOS host (Apple M3 Max, Docker Desktop), not the reference machine | [report](../../result/2026-12-10/file-writes/8c23ee95ffc8d0e1c4387d0da8af2a9364809939/report.md) |
| 2026-12-03 | `c85cef5569` (postgresql) | 10 of 10 rows ran; none failed; all times are diagnostics | [report](../../result/2026-12-03/file-writes/c85cef5569001736d6292411f3ecbcb5658c1e12/postgresql/report.md) |
| 2026-12-02 | `c85cef5569` | 10 of 10 rows ran; none failed; all times are diagnostics | [report](../../result/2026-12-02/file-writes/c85cef5569001736d6292411f3ecbcb5658c1e12/report.md) |
<!-- runs:end -->
