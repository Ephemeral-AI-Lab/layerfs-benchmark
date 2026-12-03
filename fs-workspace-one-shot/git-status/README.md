# git-status — git status time on a Git checkout of the tiny-file tree
> group: workspace · measures: speed

| Item | Value |
| --- | --- |
| Spec | [layerfs-project#219](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/219) (cases and commands) |
| Campaign rules | [layerfs-project#218](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/218) |
| Cases | T7 × 1k, 10k, 100k files (3 rows) |
| Image | `layerfs-bench:v2` ([image/](../../image/)) |
| Runner | [shared/](../../shared/) |

Run with:

```bash
python3 fs-workspace-one-shot/git-status/src/run.py --env <env.json>
```

## Past runs

<!-- runs:begin -->
| Date | LayerFS commit | Outcome | Report |
| --- | --- | --- | --- |
| 2026-12-03 | `c85cef5569` (postgresql) | 2 of 3 rows ran; 1 failed; all times are diagnostics | [report](../../result/2026-12-03/git-status/c85cef5569001736d6292411f3ecbcb5658c1e12/postgresql/report.md) |
| 2026-12-02 | `c85cef5569` | 2 of 3 rows ran; 1 failed; all times are diagnostics | [report](../../result/2026-12-02/git-status/c85cef5569001736d6292411f3ecbcb5658c1e12/report.md) |
<!-- runs:end -->
