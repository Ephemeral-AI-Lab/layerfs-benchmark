# Benchmark agent instructions

> Status: Current general guide.

These rules apply to every benchmark. Read the selected benchmark's own
`AGENTS.md` for its workloads, setup, execution order, budgets and cleanup.
Preserve unrelated work. Archived benchmarks and their tests are versioned under
`.archive/`; leave their contents unread and frozen unless explicitly assigned.

**Start from scratch** (owner, 2026-12-02). Everything that existed before,
suites, runner and reports, is archived in `.archive/2026-12-02/`. Write each
suite and the runner new from its batch issue under
[layerfs-project#218](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/218); do
not copy, import or read the archived code. Every Sandbox runs the one image,
`layerfs-bench:v2`, built from [image/](image/).

## LayerFS CLI

Use the public LayerFS CLI for every LayerFS operation. Pin the source commit
and matched CLI/daemon/bundle identities; use the absolute CLI path. Read the
selected source's applicable instructions and check command grammar with
`layerfs help <family> [<call>]` when changing product versions.

- **One build folder.** The CLI runs the daemon and the sealed Linux bundle of
  its own build folder: `<build>/bin/layerfs`, `<build>/bin/layerfs-daemon`
  (macOS host) and `<build>/bundle/linux-<arch>/` (`bundle.json` with its hash;
  on Linux the host daemon is the bundle's). Nothing else names them: there is
  no bundle setting, `machine update --daemon` or runtime install. A missing
  bundle is refused `Unsupported`, one sealed from another commit `Unavailable`
  (`python3 tools/linux_bundle.py seal --dest <build>` in LayerFS seals one).
  Point `cli_path` at that folder's `bin/layerfs`.
- **A caller on every call.** LayerFS refuses a call that names none (exit
  125); set `LAYERFS_CALLER` (the shared runner takes it from `env.json`
  `caller`). Each Commit records it.
- **Ask for JSON.** LayerFS answers in text by default; pass `--json` on every
  call (the shared runner does).
- **Exit codes.** 0 done, 2 wrong command line, 125 refused, 130 stopped
  (`--detail` adds `{ phase, committed, where }`); the reason is on stderr.

| Operation | Command |
| --- | --- |
| Home | `layerfs home init` (once, under a private `LAYERFS_ROOT`) |
| Create | `layerfs sandbox create <sandbox> --machine <machine> --image <image>` |
| Mount | `layerfs workspace mount <store>/<project> <branch> --sandbox <sandbox>` |
| Execute | `layerfs workspace exec <workspace> <command>` |
| Commit | `layerfs workspace commit <workspace>` |
| Unmount | `layerfs workspace unmount <workspace>` |
| Remove | `layerfs sandbox remove <sandbox>` |

Parse the mount answer's `workspace` handle (`<sandbox>:<name>`); do not pass
its filesystem `path` as the ID.
Invoke the CLI with argument arrays, quote the Exec command correctly, and check
both the CLI exit and workload `exit_code`.

No SDK imports, private worker calls, direct Store SQL or manual deletion of
LayerFS runtime state. Provider and database administration may use their owning
infrastructure tools. Record exact owned resources and release them at finish;
preserve uncertain state and other owners' resources. Never automatically retry
or replay a failed/uncertain operation.

## Warm and cold caches

- **Warm setup is allowed:** reuse built binaries, images, dependencies, ready
  machines and closed prepared inputs to keep preparation quick. Each measured
  sample still gets independent writable state.
- **Warm measurement is not cold:** setup reads, earlier phases and writes can
  leave LayerFS caches, OS pages, filesystem metadata or database buffers warm.
  A fresh CLI process, mount, filename or copied database does not prove coldness.
- **A cold claim requires evidence:** declare each phase's cache boundary and
  relevant host, guest, daemon/worker and database caches. Enforce and demonstrate
  the required state outside that phase's timer, using only owned resources.
- **No warm-cache credit:** do not pre-touch measured inputs or credit setup,
  earlier-phase or own-write warmth as measured LayerFS work. Preserve exact
  workloads and explicitly assess cache effects within them.
- **Unknown means INELIGIBLE:** retain timings as labeled diagnostics when the
  required cache state is unknown, mismatched or unenforceable. Do not turn
  execution success or a requested ratio into a qualified performance claim.

Record setup reuse, cache method/evidence and control overhead separately from
operation timings. Never purge a shared host or reset another owner's server to
obtain a cache state.

## Reports

Publish one clear `result/YYYY-MM-DD/<benchmark>/<full-layerfs-sha>/report.md`.
Start it with a bold outcome sentence, then run `python3 tools/readme_index.py`
to update the root index and the benchmark's past runs. A new benchmark's README
starts `# <folder> — <what it checks>` and `> group: … · measures: …`.
Include the outcome, configuration, results, main observations, limits and cleanup.
Group tables by cell, put the baseline first, and name each metric and its units.
Keep logs, receipts, manifests, CSV/JSON exports and source copies local and
ignored. Do not publish evidence bundles or duplicate summaries.
