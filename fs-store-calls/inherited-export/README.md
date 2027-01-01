# inherited-export — branch-qualified single-file export of an inherited commit as child depth grows
> group: file-calls · measures: speed

| Item | Value |
| --- | --- |
| Spec | [layerfs-project#407](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/407) |
| Parent | [layerfs-project#483](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/483) |
| Cases | `origin` vs `child` branch-qualified export of inherited 345 B `/timeline` at child depth `1, 10, 100, 1,000` (10 alternating pairs/depth, 80 exports) + `uncle` negative control |
| Runner | [src/run.py](src/run.py) |

Run with:

```bash
python3 fs-store-calls/inherited-export/src/run.py --cli <abs-path-to-layerfs> --layerfs-commit <full-sha> --date YYYY-MM-DD
```

## Past runs

<!-- runs:begin -->
| Date | LayerFS commit | Outcome | Report |
| --- | --- | --- | --- |
| 2027-01-01 | `59a99a4863` | 8 of 8 rows ran (80 of 80 exports byte-identical, SHA-256 `f6ac9b89…`); negative control rejected exit 125 without creating destination; depth 1,000 `child` is 2.62× slower (48.9 ms vs 18.7 ms median wall, 24.1 ms vs 8.7 ms CPU); all times are diagnostics | [report](../../result/2027-01-01/inherited-export/59a99a4863b28532e55f22c8417f93497b3cec94/report.md) |
<!-- runs:end -->
