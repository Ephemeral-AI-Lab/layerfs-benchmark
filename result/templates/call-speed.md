# <suite> — <date>

> template: Store-call speed (fs-store-calls). Copy to `result/<date>/<suite>/<full LayerFS commit>/report.md`,
> fill every `<…>`, delete the sections marked for other suites and this note.

**<Outcome: e.g. "53 of 53 rows ran; none failed; all times are diagnostics.">**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row. Each time is one CLI call, start to exit, every page of it for list calls.

## Run

| Item | Value |
| --- | --- |
| Suite | `<batch>` / `<suite>`, spec [layerfs-project#<issue>](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/<issue>) |
| LayerFS | `<full commit>`; CLI `<sha256>`, daemon `<sha256>`, bundle `<sha256>`; `<release or debug>` build |
| Store | SQLite, `normal` profile, on the `docker` machine |
| Host load | 1-minute load average `<start>` → `<end>` |
| Free disk | host `<GB>` → `<GB>`; Docker `<GiB>` → `<GiB>` |
| Wall time | `<s>` s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `<layerfs-benchmark commit>`; `<exact command>` |

## Results

| Case | Call | Size | Call ms | Pages |
| --- | --- | --- | ---: | ---: |
| <case> | `<layerfs … exact call>` | <D, N or tree size> | <ms> | <pages, or 1> |

### By size

A time grows with size only when the largest is more than 2× the smallest **and** more than 5 ms slower.

| Case | <size 1> | <size 2> | <size 3> | Grows with size? | Expected |
| --- | ---: | ---: | ---: | --- | --- |
| <case> | <ms> | <ms> | <ms> | <yes / no> | <from the spec: flat, grows with D, …> |

### Pairs

*`file-reads` and `file-writes` only.*

| Pair | First | Second | Ratio | What it shows |
| --- | ---: | ---: | ---: | --- |
| FR1 / FR2 | <ms> | <ms> | <×> | a window of a 100 MiB file against a small file |
| FW2 / FW3 | <ms> | <ms> | <×> | an edit in a 100 MiB file against one in a small file |
| FW4 / FW5 | <ms> | <ms> | <×> | removing a 1,000-file folder against one file |
| FW7 / FW8 | <ms> | <ms> | <×> | moving a 1,000-file folder against one file |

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
