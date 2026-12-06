# deltabox speed — 2026-12-07

**22 of 24 rows ran; 2 failed; all times are diagnostics** (one sample per case and arm, warm from each arm's own setup writes).

## Run

| Item | Value |
| --- | --- |
| Image | `layerfs-vs-deltabox:27dcb85-2c87659 sha256:cb352fa0251ba2af166d897f85b8cd40db98f57353e5612e785500f88d143caa` |
| LayerFS | source `27dcb85dc6fa45cb3c65396d2e6957bfa6ed4109`; `layerfs 2.0.0`; CLI sha256 `1a8a5512934221b6…`, daemon `bb95a2260a8168bb…` |
| deltabox-lite | source `2c8765964782b26385f8b19140e63240090fbad7`; `deltabox 0.5.0`; sha256 `249dbf1a964bbf80…` |
| Git | `git version 2.39.5` |
| Machine | Docker Desktop VM, kernel `6.12.76-linuxkit` `aarch64`, 12 CPUs, 12234668 kB; shared with other agents |
| Work folder | `/dev/vda1      ext4 260972097536 138869313536 108771663872  57% /work` |
| User | `uid=1000(bench) gid=1000(bench) groups=1000(bench)` |
| Load (VM, 1/5/15 min) | start `1.02 1.76 2.27`, end `1.61 1.67 2.09` |
| Inputs built | 11.6 s (not timed against any arm) |

## P1: no-op command (`true`) then accept, 20 calls, on a 1,000-file tree

| Arm | Calls | Per call median ms | min | max | first | Per-step medians ms | Setup ms | Peak RSS MiB |
| --- | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: |
| plain shell (no tool) | 20 | **0.4** | 0.3 | 1.1 | 1.1 | command 0.4 | — | — |
| deltabox-lite `run --commit/--abort` (one-shot) | 20 | **79.3** | 76.2 | 314.1 | 314.1 | run --commit 79.3 | — | — |
| deltabox-lite session (`exec` + `commit`) | 20 | **5.9** | 5.0 | 6.9 | 6.3 | exec 4.4, commit 1.5 | session start 55.4, session stop 14.9 | 5.5 |
| LayerFS, Workspace kept mounted | 20 | **6.1** | 5.5 | 8.9 | 6.3 | command 0.5, commit 5.5 | mount 33.3, unmount 11.4 | 17.9 |
| LayerFS one-shot (mount, command, commit, unmount) | 20 | **37.1** | 32.2 | 64.0 | 56.4 | mount 15.7, command 0.8, commit 6.5, unmount 13.6 | — | 18.9 |

## P2: one in-place 4 KiB write into a 32 MiB file then accept, 16 calls

| Arm | Calls | Per call median ms | min | max | first | Per-step medians ms | Setup ms | Peak RSS MiB |
| --- | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: |
| plain shell (no tool) | 16 | **0.9** | 0.8 | 1.6 | 1.6 | command 0.9 | — | — |
| deltabox-lite `run --commit/--abort` (one-shot) | 16 | **109.8** | 103.1 | 468.1 | 468.1 | run --commit 109.8 | — | — |
| deltabox-lite session (`exec` + `commit`) | 16 | **8.8** | 7.5 | 11.5 | 8.8 | exec 7.0, commit 1.7 | session start 21.0, session stop 16.0 | 5.9 |
| LayerFS, Workspace kept mounted | 16 | **9.8** | 8.7 | 12.6 | 12.6 | command 1.3, commit 8.6 | mount 31.2, unmount 12.3 | 25.2 |
| LayerFS one-shot (mount, command, commit, unmount) | 16 | **40.3** | 37.9 | 59.7 | 59.7 | mount 15.3, command 1.9, commit 9.9, unmount 13.6 | — | 26.3 |

## P3: 1% of lines changed in 100 text files then accept; the next 1% then abort

| Arm | Steps, ms | Peak RSS MiB |
| --- | --- | ---: |
| plain shell (no tool) | change+accept (command only) **6.3**; change (command only) **7.1** | — |
| deltabox-lite `run --commit/--abort` (one-shot) | change+accept **328.3**; change+abort **337.6** | — |
| deltabox-lite session (`exec` + `commit`) | session start **22.5**; change **97.4**; accept **2.2**; change (dropped) **97.9**; abort **19.6**; session stop **15.9** | 6.5 |
| LayerFS, Workspace kept mounted | mount **32.0**; change **47.1**; accept **74.0**; change (dropped) **39.3**; abort (unmount --discard) **14.2**; mount after abort **14.7** (setup: project init 0.05 s) | 34.7 |
| LayerFS one-shot (mount, command, commit, unmount) | mount **32.5**; change **44.7**; accept **74.2**; unmount **14.5**; mount (2) **14.5**; change (dropped) **43.5**; abort (unmount --discard) **13.8**; mount after abort **13.2** (setup: project init 0.05 s) | 34.3 |

## P4: S1 node_modules (cp -a) into an empty project then accept; again into a second path then abort

| Arm | Steps, ms | Peak RSS MiB |
| --- | --- | ---: |
| plain shell (no tool) | change+accept (command only) **1,135.4**; change (command only) **784.1** | — |
| deltabox-lite `run --commit/--abort` (one-shot) | FAILED: ['deltabox', 'run', '--commit', '--fs-mode'] exit 1: /output error cp: cannot create directory './node_modules/streamsearch': Input/output error cp: cannot crea | |
| deltabox-lite session (`exec` + `commit`) | FAILED: sandboxed command exit 1: error cp: cannot create directory './node_modules/sharp': Input/output error cp: cannot create directory './node_modules/simple-swizzl | |
| LayerFS, Workspace kept mounted | mount **31.7**; change **6,464.6**; accept **3,948.3**; change (dropped) **6,557.1**; abort (unmount --discard) **117.2**; mount after abort **18.1** (setup: project init 0.01 s) | 62.4 |
| LayerFS one-shot (mount, command, commit, unmount) | mount **32.9**; change **5,855.8**; accept **3,868.7**; unmount **96.7**; mount (2) **18.7**; change (dropped) **5,890.9**; abort (unmount --discard) **83.7**; mount after abort **14.4** (setup: project init 0.01 s) | 61.2 |

## P5: open a 100,000-file Git checkout, then `git status` twice

| Arm | Steps, ms | Peak RSS MiB |
| --- | --- | ---: |
| plain shell (no tool) | git status (1) **933.0**; git status (2) **51.4** | — |
| deltabox-lite `run --commit/--abort` (one-shot) | run --abort git status (1) **34,801.5**; run --abort git status (2) **34,644.2** | — |
| deltabox-lite session (`exec` + `commit`) | session start **3,609.9**; git status (1) **30,216.9**; git status (2) **1,025.1**; session stop **1,125.3** | 64.6 |
| LayerFS, Workspace kept mounted | mount **79.0**; git status (1) **25,821.8**; git status (2) **4,206.8**; unmount --discard **145.6** (setup: project init 14.27 s) | 134.8 |

## Commands over the 15 s budget

- P5 deltabox-run: deltabox run --abort --fs-mode cbcow-through --require-fs-mode --policy /repo/comparison/_lib/deltabox-policy.toml -- sh took 34.8 s
- P5 deltabox-run: deltabox run --abort --fs-mode cbcow-through --require-fs-mode --policy /repo/comparison/_lib/deltabox-policy.toml -- sh took 34.6 s
- P5 deltabox-session: deltabox exec 5818ef64-fc86-4e39-9ed0-74d4c5d633f9 -- sh -c git status --porcelain >/dev/null took 30.2 s
- P5 layerfs-kept: sh -c git status --porcelain >/dev/null took 25.8 s

## Findings

- **Kept-open sessions are about even.** For a no-op command plus accept, a LayerFS Workspace kept mounted takes 6.1 ms per call and a deltabox-lite session 5.9 ms; for a 4 KiB write plus accept, 9.8 ms and 8.8 ms. The split differs: deltabox-lite's `exec` costs 4.4 ms and its commit 1.5 ms; LayerFS's command costs 0.5 ms (it is an ordinary process on the mount) and its Commit 5.5 ms.
- **One-shot: LayerFS is about 2× faster.** Mount, command, Commit and unmount take 37.1 ms per call (P1) and 40.3 ms (P2); deltabox-lite's `run --commit` takes 79.3 ms and 109.8 ms.
- **P3 (100 text files, 1% of lines changed):** deltabox-lite accepts in 2.2 ms but the change itself takes 97.4 ms, because each truncating overwrite saves the whole file as undo. LayerFS's change takes 47.1 ms and its accept (Commit) 74.0 ms. Aborting costs deltabox-lite 19.6 ms; LayerFS discards the Workspace in 14.2 ms and mounts a fresh one in 14.7 ms. Every LayerFS and deltabox-lite arm restored the accepted state exactly (hash check after abort).
- **P4 (S1 `node_modules`):** both deltabox-lite arms failed (see below). LayerFS's `cp -a` took 6.5 s against 1.1 s on plain ext4, and its Commit 3.9 s; discard took 0.12 s.
- **P5 (100,000-file Git checkout):** opening it costs LayerFS 79 ms to mount and deltabox-lite 3.6 s to start a session. The first `git status` is over the 15 s budget for both (LayerFS 25.8 s, deltabox-lite session 30.2 s, `run` 34.8 s; plain shell 0.93 s). The second is 4.2 s on LayerFS against 1.0 s on deltabox-lite and 0.05 s plain: **a repeated metadata scan of a large tree is about 4× slower on LayerFS than on deltabox-lite**, a candidate LayerFS follow-up.
- Peak RSS is the deltabox-lite session helper (5.5–64.6 MiB) and the LayerFS daemon (17.9–134.8 MiB).

## Caveats

- **All times are diagnostics, not cold-cache claims.** Each arm runs after its own setup writes, in the lab's shared Docker Desktop VM (load at the start and end is in the Run table); no cache was dropped. One sample per case and arm, not repeated.
- deltabox-lite ran every command under its Sandlock sandbox (Landlock and seccomp, policy `_lib/deltabox-policy.toml`); LayerFS ran host-mode Workspaces with no sandbox, so commands on LayerFS pay no sandbox cost. P1 and P2's command step shows the size of that difference.
- LayerFS P5 setup (project init of the 100,000-file tree) took 14.27 s; it is setup, untimed against any arm.
- Measured with the harness at its earlier paths, `comparison/deltabox-speed` and `comparison/_lib` (hence `/repo/comparison/…` in the command lists above). It moved to `comparision/deltabox/` afterwards; the only other change since the run is the T5 label in `storage/src/cases.py`.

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
