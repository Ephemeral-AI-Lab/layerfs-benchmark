# fio — sequential and random file I/O time
> group: workspace · measures: speed

| Item | Value |
| --- | --- |
| Spec | [layerfs-project#223](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/223) (cases and commands) |
| Campaign rules | [layerfs-project#218](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/218) |
| Cases | F01–F04 (4 rows) |
| Image | `layerfs-bench:v2` ([image/](../../image/)) |
| Runner | [shared/](../../shared/) |

Run with:

```bash
python3 fs-basic/fio/src/run.py --env <env.json>
```

## Data

- F01 and F03 write fio's default buffer contents (no `--buffer_pattern`,
  `--refill_buffers` or `--scramble_buffers` flag). fio fills one buffer with
  random bytes once and reuses it for every write; its default
  `scramble_buffers=1` writes the offset and time into each 512-byte block of
  each write. Blocks are therefore nearly identical but never exact copies:
  exact deduplication finds no repeats, while delta encoding against earlier
  blocks can.
- F02 and F04 read a file of AES-128-CTR keystream (seed 1, from
  `shared/src/generators.py`), imported into each row's own fresh Store before
  the row.
- Archived runs before 2026-12-02 wrote a constant `0x5a` pattern, which
  deduplicates to about one chunk. Their fio speeds and Commit times are not
  comparable with these.

## Past runs

<!-- runs:begin -->
| Date | LayerFS commit | Outcome | Report |
| --- | --- | --- | --- |
| 2026-12-03 | `c85cef5569` (postgresql) | 4 of 4 rows ran; none failed; all times are diagnostics | [report](../../result/2026-12-03/fio/c85cef5569001736d6292411f3ecbcb5658c1e12/postgresql/report.md) |
| 2026-12-02 | `c85cef5569` | 4 of 4 rows ran; none failed; all times are diagnostics | [report](../../result/2026-12-02/fio/c85cef5569001736d6292411f3ecbcb5658c1e12/report.md) |
<!-- runs:end -->
