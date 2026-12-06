# deltabox storage — 2026-12-07

**14 of 15 rows ran; 1 failed.** Nothing is timed.

## Run

| Item | Value |
| --- | --- |
| Image | `layerfs-vs-deltabox:27dcb85-2c87659 sha256:cb352fa0251ba2af166d897f85b8cd40db98f57353e5612e785500f88d143caa` |
| LayerFS | source `27dcb85dc6fa45cb3c65396d2e6957bfa6ed4109`; `layerfs 2.0.0`; CLI sha256 `1a8a5512934221b6…`, daemon `bb95a2260a8168bb…` |
| deltabox-lite | source `2c8765964782b26385f8b19140e63240090fbad7`; `deltabox 0.5.0`; sha256 `249dbf1a964bbf80…` |
| Git | `git version 2.39.5` |
| Machine | Docker Desktop VM, kernel `6.12.76-linuxkit` `aarch64`, 12 CPUs, 12234668 kB; shared with other agents |
| Work folder | `/dev/vda1      ext4 260972097536 141119938560 106521038848  57% /work` |
| User | `uid=1000(bench) gid=1000(bench) groups=1000(bench)` |
| Load (VM, 1/5/15 min) | start `2.40 3.43 2.80` |
| Inputs built | 0.8 s (not timed against any arm) |

## Headline: bytes at rest after the last accept

MB = 10⁶ bytes. *Logical* is the sum of every accepted state's file bytes (the starting tree counts as one state).

| Case | States | Logical MB | LayerFS Store MB | deltabox-lite alone MB | deltabox-lite + Git MB | Logical ÷ LayerFS | Logical ÷ (deltabox-lite + Git) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| T1 | 2 | 600.00 | 50.57 | 550.00 | 600.09 | 11.9× | 1.0× |
| T2 | 4 | 938.57 | 155.91 | — | 1,191.04 | 6.0× | 0.8× |
| T3 | 21 | 89.50 | 0.93 | 4.30 | 5.07 | 96.3× | 17.7× |
| T4 | 17 | 570.43 | 34.06 | 33.57 | 67.30 | 16.7× | 8.5× |
| T5 | 2 | 100.66 | 35.68 | 100.67 | 146.55 | 2.8× | 0.7× |

- **LayerFS Store** = the Store's database pages (`store get --with stats` `file_bytes`) less an empty Store with one empty project (311,296 B), read after every Workspace is unmounted and the host daemon has exited. It holds every accepted state; nothing else is on disk.
- **deltabox-lite alone** = the project folder (the live tree) plus its state folder after `session stop`. It keeps only the latest state: no history.
- **deltabox-lite + Git** = the live tree plus `.git` after one commit per accepted state and `git repack -a -d -f --window=10 --depth=50`: the cheapest way to keep the same history beside deltabox-lite.

## Parts

| Case | Whole-file unique MB | LayerFS packs (`stored_bytes`) MB | LayerFS db + WAL on disk MB | Git pack + idx MB | live tree MB | deltabox-lite pending undo, peak MB | deltabox-lite state after stop MB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| T1 | 50.00 | 50.15 | 50.87 | 50.02 | 550.00 | 0.48 | 0.00 |
| T2 | 468.94 | 152.41 | 156.19 | 250.10 | 938.57 | — | — |
| T3 | 89.50 | 0.71 | 3.77 | 0.74 | 4.29 | 4.42 | 0.02 |
| T4 | 570.43 | 33.78 | 35.78 | 33.72 | 33.55 | 0.02 | 0.01 |
| T5 | 100.66 | 35.40 | 39.95 | 45.86 | 100.66 | 0.34 | 0.00 |

- *Whole-file unique* = distinct file contents across all states: what keeping each changed file whole would cost (overlayfs-style copy-up), before compression.
- *Pending undo, peak* = deltabox-lite's state folder (apparent bytes) at the largest step boundary, after a change and before its accept.

## Cases

| Case | Workload | Isolates | From |
| --- | --- | --- | --- |
| T1 | 50 MB tree (50 random 1,000,000 B files), then `cp -r` x10 in one change | deduplication within one change | fs-storage/dedupe M02 |
| T2 | S1 node_modules installed (cp -a) into 2 empty projects of one Store | deduplication across projects; undo cost of new files | fs-storage/dedupe M09, cut from 10 projects to 2, Workspace route |
| T3 | 100 text files (16-64 KiB, ~4.2 MB), 20 changes of 1% of lines, overwrite in place | delta encoding on text | fs-storage/deltas M03 |
| T4 | one 32 MiB random file, 16 in-place 4 KiB writes, accept each | small edits to a large incompressible file | deltabox-lite README microbenchmark (32 MiB file size) |
| T5 | ~32 MiB each of Python source (click), JSON (S1) and random bytes, one change | compression, plus chunk dedupe of each text file's repeated sample (each repeats an at most 8 MiB sample to 32 MiB) | fs-storage/compression M10 subset |

## Findings

- **LayerFS keeps every accepted state in less space than deltabox-lite plus Git in every case that ran**: 11.9× less in T1, 7.6× in T2, 5.5× in T3, 2.0× in T4 and 4.1× in T5. It is also smaller than deltabox-lite alone, which keeps only the latest state, in T1, T3 and T5, and within 1.5% of it in T4 (34.06 MB against 33.57 MB).
- **T1: deltabox-lite does not deduplicate.** Its live tree holds all eleven copies (550 MB). LayerFS stores the 50 MB once; Git's pack does too (50.02 MB), but Git's checkout is still 550 MB.
- **T3: Git's deltas are slightly smaller than LayerFS's** (Git pack 0.74 MB; LayerFS 0.93 MB of database pages, of which 0.71 MB is packs). deltabox-lite's pending undo peaked at 4.42 MB, about the whole tree, because `cp` truncates each file and the undo keeps its whole pre-image; it is dropped at each accept.
- **T4: deltabox-lite's undo is byte-range** (0.02 MB pending per 4 KiB write), so a small edit to a large file costs it almost nothing while pending. Keeping the 16 states needs Git, which doubles the bytes (67.30 MB).
- **T5 is not compression alone.** Each text file repeats an at most 8 MiB sample up to 32 MiB, so LayerFS's chunk deduplication collapses the repeats; Git's pack also compresses them (45.86 MB). The random third (33.55 MB) is incompressible for every arm. `storage.json` still carries the old label "compression alone"; this report and `cases.py` carry the corrected one.
- **T2: deltabox-lite failed** (see below), so only its Git column has a value. Git's `repack` took 28.2 s and 27.3 s, over the 15 s budget; the bytes are recorded anyway.

## Caveats

- The headline LayerFS column is database pages only. After the last commit of T3 the WAL still held about 2.8 MB not yet checkpointed; *db + WAL on disk* in the parts table shows what was on disk at the time of reading.
- The models differ. deltabox-lite keeps one live tree and a journal of pending undo that an accept discards; it has no history. *deltabox-lite + Git* is the nearest way to keep the same history beside it, not something deltabox-lite does itself.
- deltabox-lite ran every command under its Sandlock sandbox (Landlock and seccomp, policy `_lib/deltabox-policy.toml`). LayerFS ran host-mode Workspaces (`workspace mount --host`) with no sandbox. Neither choice changes the bytes at rest.
- One run, on the lab's shared Docker Desktop VM, warm page cache. Nothing in this suite is timed.
- Measured with the harness at its earlier paths, `comparison/deltabox-storage` and `comparison/_lib`. It moved to `comparision/deltabox/` afterwards; the only other change since the run is the T5 label in `storage/src/cases.py`.

## deltabox-lite failure (T2, P4)

`cp -a` of S1 `node_modules` fails inside a deltabox-lite 0.5.0 session in `cbcow-through` mode. A minimal repro inside the same image, as user `bench` on ext4:

```sh
deltabox session start . --fs-mode cbcow-through --require-fs-mode --policy <policy>
deltabox exec <sid> -- sh -c 'echo x > target && ln -s target link'   # works
deltabox exec <sid> -- sh -c 'touch -h link'
#   touch: setting times of 'link': No such file or directory
deltabox exec <sid> -- sh -c 'echo y > other'
#   Input/output error
deltabox session stop <sid>
#   Error: backend error: filesystem control: engine must be reopened after an injected fault
```

Setting times on a symlink itself (`utimensat` with `AT_SYMLINK_NOFOLLOW`, which `touch -h` and `cp -a` both do) fails, and after that every write in the session fails with EIO. In the S1 copy the first failure is `cp` preserving times for `./node_modules/.bin/nanoid`, a symlink. A plain `ln -s`, and `cp -a` or `cp -r` of a small tree with a symlink but no time-preserving step that reaches it, work. Not reported upstream.
