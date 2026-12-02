# <suite> — <date>

> template: Storage (fs-storage). Copy to `result/<date>/<suite>/<full LayerFS commit>/report.md`,
> fill every `<…>`, delete the sections marked for other suites and this note.

**<Outcome: e.g. "16 of 16 rows ran; none failed.">**

Nothing is timed. Bytes come from `store get --with stats` and `commit list --detail`; the Store's own `dedupe` field is not used.

## Run

| Item | Value |
| --- | --- |
| Suite | `<batch>` / `<suite>`, spec [layerfs-project#<issue>](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/<issue>) |
| LayerFS | `<full commit>`; CLI `<sha256>`, daemon `<sha256>`, bundle `<sha256>`; `<release or debug>` build |
| Image | `layerfs-bench:v2`, Id `<sha256:…>`, recipe at `<layerfs-benchmark commit>` |
| Machine | built-in `docker`, 8 CPUs / 8 GB |
| Store | SQLite, `normal` profile, on this computer (file and init routes) or the `docker` machine (Workspace route), per the Route column |
| Host load | 1-minute load average `<start>` → `<end>` |
| Free disk | host `<GB>` → `<GB>`; Docker `<GiB>` → `<GiB>` |
| Wall time | `<s>` s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `<layerfs-benchmark commit>`; `<exact command>` |

## Headline

| Case | Route | Commits | Raw MB | Stored MB | Raw ÷ stored | Dedup × | Compression × | Whole-file unique B |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| <case> | <file / init / workspace> | <n> | <MB> | <MB> | <×> | <×> | <×> | <B> |

- Raw = Σ Commit `size`. Stored = final Store `size` − empty-Store `size` (SQLite file + WAL).
- Dedup = Raw ÷ Σ `new_canonical_bytes`. Compression = Σ `new_canonical_bytes` ÷ Σ `new_stored_bytes`.
- Whole-file unique = what an overlayfs or Docker-layer copy-up would store.

### Per Commit

*One table per case. For init rows (M09), list each project's `init` figures instead.*

| # | via | size B | new canonical B | new stored B | new metadata B | Store size after B |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | <file / workspace / init> | <B> | <B> | <B> | <B> | <B> |

### Compact

*`compact` only; one table per case.*

| Item | Before | After |
| --- | ---: | ---: |
| Store `size` B | <B> | <B> |
| `stored_bytes` | <B> | <B> |
| Branches | <n> | <n> |

`store compact` answer: `freed_bytes` <B>, `dead_bytes` <B>, `reusable_bytes` <B>, `peak_temp_bytes` <B>, `residue_bytes` <B>, `zero_reasons` <…>.

## Observations

- <what each "Look for" line in the spec showed, one bullet each>

## Failed and unrun rows

| Case | Size | Outcome | Reason |
| --- | --- | --- | --- |
| <case or "none"> | <size> | <failed: exit code / NOT_RUN> | <command and its stderr, or why it did not run> |

## Limitations

- <anything that limits what these numbers say>

## Cleanup

<COMPLETE, or INCOMPLETE: what is left, where, and why>
