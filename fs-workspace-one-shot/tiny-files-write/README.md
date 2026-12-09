# tiny-files-write — change, create and delete time on trees of tiny files, with Commit and Unmount time
> group: workspace · measures: speed

| Item | Value |
| --- | --- |
| Spec | [layerfs-project#219](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/219) (cases and commands) |
| Campaign rules | [layerfs-project#218](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/218) |
| Cases | T4 × 3 sizes, T5 × 1k, 10k, T6 × 3 sizes (8 rows) |
| Image | `layerfs-bench:v2` ([image/](../../image/)) |
| Runner | [shared/](../../shared/) |

Run with:

```bash
python3 fs-workspace-one-shot/tiny-files-write/src/run.py --env <env.json>
```

## Past runs

<!-- runs:begin -->
| Date | LayerFS commit | Outcome | Report |
| --- | --- | --- | --- |
| 2026-12-10 | `8c23ee95ff` (postgresql) | 8 of 8 rows ran; none failed; all times are diagnostics; macOS host (Apple M3 Max, Docker Desktop), not the reference machine | [report](../../result/2026-12-10/tiny-files-write/8c23ee95ffc8d0e1c4387d0da8af2a9364809939/postgresql/report.md) |
| 2026-12-10 | `8c23ee95ff` | 8 of 8 rows ran; none failed; all times are diagnostics; macOS host (Apple M3 Max, Docker Desktop), not the reference machine | [report](../../result/2026-12-10/tiny-files-write/8c23ee95ffc8d0e1c4387d0da8af2a9364809939/report.md) |
| 2026-12-03 | `c85cef5569` (postgresql) | 8 of 8 rows ran; none failed; all times are diagnostics | [report](../../result/2026-12-03/tiny-files-write/c85cef5569001736d6292411f3ecbcb5658c1e12/postgresql/report.md) |
| 2026-12-02 | `c85cef5569` | 8 of 8 rows ran; none failed; all times are diagnostics | [report](../../result/2026-12-02/tiny-files-write/c85cef5569001736d6292411f3ecbcb5658c1e12/report.md) |
<!-- runs:end -->
