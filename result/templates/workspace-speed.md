# <suite> — <date>

> template: Workspace speed (Workspace batches). Copy to `result/<date>/<suite>/<full LayerFS commit>/report.md`,
> fill every `<…>`, delete the sections marked for other suites and this note.

**<Outcome: e.g. "17 of 17 rows ran; none failed; all times are diagnostics.">**

All times are diagnostics: caches are left as each row's setup leaves them, not controlled; no time is a cold-cache claim (INELIGIBLE). One sample per row.

## Run

| Item | Value |
| --- | --- |
| Suite | `<batch>` / `<suite>`, spec [layerfs-project#<issue>](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/<issue>) |
| LayerFS | `<full commit>`; CLI `<sha256>`, daemon `<sha256>`, bundle `<sha256>`; `<release or debug>` build |
| Image | `layerfs-bench:v2`, Id `<sha256:…>`, recipe at `<layerfs-benchmark commit>` |
| Machine | built-in `docker`, 8 CPUs / 8 GB |
| Store | SQLite, `normal` profile, on the `docker` machine |
| Host load | 1-minute load average `<start>` → `<end>` |
| Free disk | host `<GB>` → `<GB>`; Docker `<GiB>` → `<GiB>` |
| Wall time | `<s>` s for the whole suite: every row's preparation, timed calls and cleanup |
| Runner | `shared/` at `<layerfs-benchmark commit>`; `<exact command>` |

## Results

Times in ms, from the four CLI calls. A row whose command exited nonzero shows `failed` and no times.

| Case | Size | Mount | Exec | Commit | Unmount |
| --- | --- | ---: | ---: | ---: | ---: |
| <case> | <size or —> | <ms> | <ms> | <ms> | <ms> |

*`repeat-cycles` only:* the size is `<n> cycles, total`, and each time is the sum over all cycles, not one call; add the line "Each time above is the sum over all cycles, not one call; the Cycles tables give each call."

### By size

*Suites with a size axis (`tiny-files-read`, `tiny-files-write`, `git-status`, `history-depth`, `branch-count`); delete otherwise.* A time grows with size only when the largest is more than 2× the smallest **and** more than 5 ms slower.

| Case | Phase | <size 1> | <size 2> | <size 3> | Grows with size? |
| --- | --- | ---: | ---: | ---: | --- |
| <case> | <Mount / Exec / Commit / Unmount> | <ms> | <ms> | <ms> | <yes / no> |

### Cycles

*`repeat-cycles` only; one table per case (W1, W2).*

| Cycle | Mount | Exec | Commit | Unmount |
| ---: | ---: | ---: | ---: | ---: |
| 1 | <ms> | <ms> | <ms> | <ms> |
| … | | | | |
| 20 | <ms> | <ms> | <ms> | <ms> |

Cycle 20 against cycle 2: <phase: ms vs ms, for each phase>.

### Concurrent Commits

*`concurrent-commits` only.*

| K | One Commit alone | Fastest | Slowest | Slowest extra wait | Extra wait ÷ one Commit |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | <ms> | <ms> | <ms> | <ms> | <×> |
| 4 | <ms> | <ms> | <ms> | <ms> | <×> |
| 8 | <ms> | <ms> | <ms> | <ms> | <×> |

### Tool figures

*fs-basic only: the tool's own result beside the four times.*

| Case | Figure | Value |
| --- | --- | ---: |
| <L01> | <smallfile files/s; mdtest ops/s per phase; fio MiB/s and IOPS> | <value> |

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
