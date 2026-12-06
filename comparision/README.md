# comparision
> run order: 5

LayerFS against other agent filesystem tools on one machine, with the same inputs and arms side by side.

Each comparison is one folder holding its own image, runner, rules and a head-to-head page. LayerFS and the other tool are pinned to exact commits, built into one image and driven through their public CLIs in the same container, one sample per case and arm.

## Comparisons

| Folder | Compared with | Measures | Cases | Setup | Latest results |
| --- | --- | --- | --- | --- | --- |
| [deltabox/](deltabox/) | [deltabox-lite](https://github.com/delta-box/deltabox-lite) 0.5.0, with Git keeping history beside it | bytes kept, time per call | storage T1–T5, speed P1–P5 | [Setup](deltabox/README.md#setup): Docker (privileged), two base images, the two pinned checkouts | 2026-12-07, LayerFS `27dcb85dc6`: [storage report](../result/2026-12-07/deltabox/27dcb85dc6fa45cb3c65396d2e6957bfa6ed4109/storage/report.md), [speed report](../result/2026-12-07/deltabox/27dcb85dc6fa45cb3c65396d2e6957bfa6ed4109/speed/report.md) |

## Results at a glance

### deltabox: LayerFS `27dcb85dc6` against deltabox-lite `2c8765964782`, 2026-12-07

These are diagnostics: one sample on a shared Docker Desktop VM with warm caches. The [head-to-head page](deltabox/README.md#head-to-head-run-of-2026-12-07) has the tables.

| | Better tool | By how much |
| --- | --- | --- |
| Bytes kept with every version (T1–T5) | LayerFS | 2–12× smaller than deltabox-lite + Git |
| Bytes against deltabox-lite's latest version only | LayerFS | 2.8–11× smaller, tied on T4 (small writes to one large file) |
| One-shot call: start, command, accept, end (P1–P3) | LayerFS | 2–5× faster |
| Kept-open session, small change (P1–P3) | even | deltabox-lite up to 1.2× faster on accept; LayerFS 1.7× faster on abort |
| Opening a 100,000-file tree (P5) | LayerFS | 79 ms against 3.6 s |
| Repeated `git status` on 100,000 files (P5) | deltabox-lite | 4.1× faster on the second run |
| Peak memory | deltabox-lite | 2–5× less |
| Ran every case | LayerFS | deltabox-lite fails `cp -a` of S1 `node_modules`: setting times on a symlink breaks its session |

LayerFS ran host-mode Workspaces with no sandbox. deltabox-lite ran every command in its Landlock and seccomp sandbox.
