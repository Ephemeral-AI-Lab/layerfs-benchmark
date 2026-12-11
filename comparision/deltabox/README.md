# deltabox — LayerFS against deltabox-lite: bytes kept and per-call speed for agent-sized changes
> group: workspace · measures: storage, speed

[deltabox-lite](https://github.com/delta-box/deltabox-lite) is a Rust tool that runs agent commands in a sandbox over a copy-on-write view of a project and lets the caller accept or abort each change. It is the open-source, single-machine relative of the DeltaBox paper ([arXiv 2605.22781](https://arxiv.org/abs/2605.22781)). This folder runs the same changes through both tools in one container and compares bytes kept and time per call.

## Head to head (run of 2026-12-07)

LayerFS `27dcb85dc6` against deltabox-lite `2c8765964782` (v0.5.0). One sample per case and arm, on a shared Docker Desktop VM (linuxkit 6.12, aarch64, 12 CPUs), warm caches: all times are diagnostics, not cold-cache claims. Lower is better everywhere; *ratio* is the winner's lead, and leads under about 1.2× are a tie. Full tables: [storage report](../../result/2026-12-07/deltabox/27dcb85dc6fa45cb3c65396d2e6957bfa6ed4109/storage/report.md), [speed report](../../result/2026-12-07/deltabox/27dcb85dc6fa45cb3c65396d2e6957bfa6ed4109/speed/report.md).

### Storage: MB (10⁶ bytes) on disk after the last accept

Keeping every version (deltabox-lite has no history, so Git keeps it beside it):

| Case | LayerFS | deltabox-lite + Git | Winner | Ratio |
| --- | ---: | ---: | --- | ---: |
| T1: 50 MB tree copied ×10 | 50.6 | 600.1 | LayerFS | 11.9× |
| T2: S1 `node_modules` in 2 projects | 155.9 | 1,191.0 (Git only; deltabox-lite failed) | LayerFS | 7.6× |
| T3: 20 edits of 1% of lines in 100 text files | 0.93 | 5.07 | LayerFS | 5.5× |
| T4: 16 × 4 KiB writes to a 32 MiB file | 34.1 | 67.3 | LayerFS | 2.0× |
| T5: text, JSON and random data | 35.7 | 146.6 | LayerFS | 4.1× |

LayerFS with all its history against deltabox-lite with only its latest version:

| Case | LayerFS | deltabox-lite alone | Winner | Ratio |
| --- | ---: | ---: | --- | ---: |
| T1 | 50.6 | 550.0 | LayerFS | 10.9× |
| T3 | 0.93 | 4.30 | LayerFS | 4.6× |
| T4 | 34.1 | 33.6 | tie | 1.01× |
| T5 | 35.7 | 100.7 | LayerFS | 2.8× |

### Speed, kept-open session: ms

LayerFS Workspace kept mounted against a deltabox-lite session.

| Test | LayerFS | deltabox-lite | Winner | Ratio |
| --- | ---: | ---: | --- | ---: |
| Start (1,000 files) | 33.3 | 55.4 | LayerFS | 1.7× |
| Start (100,000 files) | 79 | 3,610 | LayerFS | 46× |
| No-op command + accept (P1) | 6.1 | 5.9 | tie | 1.03× |
| 4 KiB write + accept (P2) | 9.8 | 8.8 | deltabox-lite | 1.1× |
| Edit 100 text files + accept (P3) | 121.1 | 99.6 | deltabox-lite | 1.2× |
| Edit 100 text files + abort, ready again (P3) | 68.2 | 117.5 | LayerFS | 1.7× |
| Copy S1 `node_modules` + accept (P4) | 10,413 | failed | LayerFS | — |
| First `git status`, 100,000 files (P5) | 25,822 | 30,217 | LayerFS | 1.2× |
| Second `git status`, 100,000 files (P5) | 4,207 | 1,025 | deltabox-lite | 4.1× |

### Speed, one-shot calls: ms

LayerFS mount, command, Commit and unmount against `deltabox run --commit` / `--abort`.

| Test | LayerFS | deltabox-lite | Winner | Ratio |
| --- | ---: | ---: | --- | ---: |
| No-op command + accept (P1) | 37.1 | 79.3 | LayerFS | 2.1× |
| 4 KiB write + accept (P2) | 40.3 | 109.8 | LayerFS | 2.7× |
| Edit 100 text files + accept (P3) | 165.9 | 328.3 | LayerFS | 2.0× |
| Edit 100 text files + abort (P3) | 71.8 | 337.6 | LayerFS | 4.7× |
| Copy S1 `node_modules` + accept (P4) | 9,725 | failed | LayerFS | — |

### Other differences

| | LayerFS | deltabox-lite |
| --- | --- | --- |
| Peak memory (RSS of the daemon / session helper) | 18–135 MiB | **6–65 MiB**: 2–5× less |
| History of past versions | **yes** | no; only the latest version |
| Deduplication | **yes** | no |
| Sandbox for commands | not used here (host-mode Workspace) | **yes**, Landlock and seccomp |
| Ran every case | **yes** | no: `cp -a` of S1 `node_modules` breaks the session |

**Summary.** LayerFS wins on storage (2–12× smaller with full history), one-shot calls (2–5× faster), opening large trees and reliability. deltabox-lite wins on memory and on a repeated metadata scan of a large tree (4× faster second `git status`), and is slightly faster for small edits in a kept-open session. LayerFS ran with no sandbox while deltabox-lite paid for one on every command.

**deltabox-lite bug.** In `cbcow-through` mode, setting times on a symlink itself (`touch -h link`, which `cp -a` does) fails, and every later write in the session returns EIO until the session is restarted. The minimal repro is in the [storage report](../../result/2026-12-07/deltabox/27dcb85dc6fa45cb3c65396d2e6957bfa6ed4109/storage/report.md#deltabox-lite-failure-t2-p4).

## Tools

| Tool | Source | How it runs |
| --- | --- | --- |
| LayerFS | `27dcb85dc6` (main, 2026-12-04), host CLI and daemon built in release with Rust 1.85.1 | built-in `linux-host` machine, SQLite Store (Normal profile), host-mode Workspaces (`workspace mount --host`); commands run as plain processes in the mount |
| [deltabox-lite](https://github.com/delta-box/deltabox-lite) | `2c8765964782` (v0.5.0), built in release with Rust 1.89 | `cbcow-through` (its Linux fast path, required), state outside the project; commands run in its Sandlock sandbox ([policy](_lib/deltabox-policy.toml)) |
| Git | Debian 12 `git` 2.39.5 | one commit per accepted state, then one `git repack -a -d -f --window=10 --depth=50` |

## Cases

| Case | Workload | Isolates |
| --- | --- | --- |
| T1 | 50 MB tree (50 random 1,000,000 B files), then `cp -r` ×10, one accept (fs-storage M02) | deduplication within one change |
| T2 | S1 `node_modules` (469 MB) copied into 2 empty projects, one accept each (M09, 2 projects) | deduplication across projects |
| T3 | 100 text files (~4.2 MB), 20 changes of 1% of lines, overwrite in place, accept each (M03) | delta encoding on text |
| T4 | one 32 MiB random file, 16 in-place 4 KiB writes, accept each | small edits to a large file |
| T5 | ~32 MiB each of Python source, JSON and random bytes, one accept (M10 subset) | compression, plus chunk dedupe of each text file's repeated sample |
| P1 | `true` then accept, 20 calls, on a 1,000-file tree (deltabox-lite's headline case) | fixed cost per call |
| P2 | one in-place 4 KiB write into a 32 MiB file then accept, 16 calls (deltabox-lite's microbenchmark) | small write to a large file |
| P3 | 1% of lines in 100 text files then accept; the next 1% then abort | accept and abort of a typical edit |
| P4 | S1 `node_modules` (469 MB) copied in then accept; again to a second path then abort | a large install |
| P5 | open a 100,000-file Git checkout, then `git status` twice | a large tree's metadata |

Storage arms: LayerFS, deltabox-lite, Git. Speed arms: plain shell (the floor), deltabox-lite one-shot `run`, deltabox-lite session, LayerFS kept mounted, LayerFS one-shot (P5 has no LayerFS one-shot arm). Rules: [AGENTS.md](AGENTS.md).

## Setup

Everything runs in one Docker image, `layerfs-vs-deltabox:27dcb85-2c87659`, built once per pair of pinned commits.

| Needs | Detail |
| --- | --- |
| Docker | privileged containers allowed (FUSE for both tools, Landlock and seccomp for deltabox-lite); an ext4 Docker data disk (the run's `/work` is an anonymous volume on it) |
| `layerfs-lab-dev:1.85.1` | `rust:1.85.1-bookworm` plus fuse3, procps, jq, bc, ripgrep, rustfmt and clippy: the LayerFS lab's dev image, built from the lab's `devimage/Dockerfile` (not in this repository). Any Debian 12 image with Rust 1.85.1, fuse3, git, python3 and openssl serves; build it under that tag |
| `layerfs-bench:v2` | this repository's [image/](../../image/); the image copies S1 `node_modules` and click out of it for the inputs |
| `rust:1.89-bookworm` | pulled from Docker Hub; builds deltabox-lite (its MSRV is above LayerFS's 1.85.1) |
| LayerFS checkout | holding commit `27dcb85dc6fa45cb3c65396d2e6957bfa6ed4109` |
| deltabox-lite checkout | holding commit `2c8765964782b26385f8b19140e63240090fbad7` (v0.5.0) |
| Network | crates.io for both Cargo builds |

Build the image:

```bash
comparision/deltabox/image/build.sh <layerfs-checkout> <deltabox-lite-checkout>
```

[build.sh](image/build.sh) packs both pinned commits with `git archive` into a temporary context and runs [Dockerfile](image/Dockerfile). It has four stages:

1. Build `deltabox` in `rust:1.89-bookworm`.
2. Build the LayerFS host CLI `layerfs` and `layerfs-daemon` in `layerfs-lab-dev:1.85.1`, release, `-j 3`. This took 424 s on the recorded build.
3. Take the benchmark data from `layerfs-bench:v2`.
4. Assemble the final image on `layerfs-lab-dev:1.85.1`, with the user `bench` (uid 1000) and a fixed Git identity.

The result is about 3.2 GB. To compare other versions, change the two commits in `build.sh` and `run.sh`: the image tag and the identity a report records come from them.

**LayerFS after `27dcb85dc6`.** From `a4df65c303` (one root, one build) on, the image needs more than a new commit:

- On Linux the host daemon is the one in the CLI's sealed bundle (`<build>/bundle/linux-<arch>/`, with `bundle.json`), not one beside the CLI. Stage 2 has to produce a build folder holding `bin/layerfs` and a sealed `bundle/linux-<arch>/`; `tools/linux_bundle.py seal --dest <build>` in LayerFS seals one.
- `machine update linux-host --daemon` no longer exists: drop that call in [_lib/arms.py](_lib/arms.py).
- Every call needs a caller (LayerFS #1133 renamed it from author): set `LAYERFS_CALLER` in the arms' environment.
- The arms already pass `--json`, which LayerFS now needs (it answers in text by default).

## Run

Run each suite from a plain copy of this repository: a clone, `git archive` or `layerfs project export`. Don't use a bind of a LayerFS mount: Docker would keep it busy.

```bash
comparision/deltabox/image/run.sh <repo-folder> storage <out-folder>
comparision/deltabox/image/run.sh <repo-folder> speed <out-folder>
comparision/deltabox/image/run.sh <repo-folder> speed <out-folder> --cases P1,P3   # a subset
```

[run.sh](image/run.sh) starts one fresh privileged container:

- the repository is mounted read-only at `/repo`;
- `/work` is an anonymous ext4 volume;
- the suite runs as `bench` (LayerFS host mode refuses root);
- it copies `<suite>.json` to `<out-folder>` and removes the container and its volume.

`BENCH_IMAGE` overrides the image tag.

| Suite | Rows | Wall time (2026-12-07) | Inputs | Output |
| --- | ---: | --- | --- | --- |
| storage | 15 | 7 min 41 s; each LayerFS row waits about 60 s for its host daemon to exit before reading the Store | 0.8 s | `storage.json`: bytes, the Store stats, and every call with its exit and time |
| speed | 24 | 4 min 45 s; P5's `git status` calls are the largest part | 11.6 s (P5's 100,000-file repository) | `speed.json`: every call's time, the per-call statistics and peak RSS |

The JSON stays local (this repository keeps reports, not evidence bundles). Render the reports, adding the observations as a notes file written after reading the tables:

```bash
python3 comparision/deltabox/_lib/report.py <out-folder>/storage.json result/<date>/deltabox/<full-layerfs-sha>/storage/report.md --title "deltabox storage — <date>" --notes <notes.md>
python3 comparision/deltabox/_lib/report.py <out-folder>/speed.json result/<date>/deltabox/<full-layerfs-sha>/speed/report.md --title "deltabox speed — <date>" --notes <notes.md>
python3 tools/readme_index.py
```

The case-table tests need no image. Run them per suite (the two test files share a name):

```bash
cd comparision/deltabox/storage && python3 -m pytest -q tests
cd comparision/deltabox/speed && python3 -m pytest -q tests
```

## Layout

```text
comparision/deltabox/
  README.md                 this page
  AGENTS.md                 measurement rules for both suites
  _lib/
    arms.py                 the three tools, one attempt per call, 120 s cap, 15 s budget list
    deltabox-policy.toml    deltabox-lite's sandbox policy (its default agent policy plus read access to the inputs)
    identity.py             versions, hashes, kernel, CPUs, memory, load and user recorded with each run
    report.py               JSON to report.md tables
    workloads.py            the inputs, built once per run from shared/ seeds and layerfs-bench:v2 data
  image/
    Dockerfile              the four-stage image
    build.sh                builds it from the two pinned commits
    run.sh                  runs one suite in a fresh container
  storage/
    src/cases.py            T1–T5
    src/run.py              the storage runner
    tests/test_cases.py
  speed/
    src/run.py              P1–P5 and the speed runner
    tests/test_cases.py
result/<date>/deltabox/<full-layerfs-sha>/{storage,speed}/report.md
```

## Past runs

<!-- runs:begin -->
| Date | LayerFS commit | Outcome | Report |
| --- | --- | --- | --- |
| 2026-12-07 | `27dcb85dc6` (speed) | 22 of 24 rows ran; 2 failed; all times are diagnostics | [report](../../result/2026-12-07/deltabox/27dcb85dc6fa45cb3c65396d2e6957bfa6ed4109/speed/report.md) |
| 2026-12-07 | `27dcb85dc6` (storage) | 14 of 15 rows ran; 1 failed | [report](../../result/2026-12-07/deltabox/27dcb85dc6fa45cb3c65396d2e6957bfa6ed4109/storage/report.md) |
<!-- runs:end -->
