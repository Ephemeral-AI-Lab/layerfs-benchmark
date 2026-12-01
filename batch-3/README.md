# batch-3 — fs-workspace-lifecycle

Workspaces over time: Mount and Commit as history and Branch count grow, repeated cycles, and Workspaces committing at the same time.

Spec: [#26](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/26). Campaign rules and the image: [#29](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/29).

Its starting states are slow to build (up to 300 s, declared). Runs after batches 1–2.

| Suite | What it checks |
| --- | --- |
| [history-depth](history-depth/) | Commit and Mount stay flat as a Branch's history grows |
| [branch-count](branch-count/) | Commit and Mount stay flat as the number of Branches grows |
| [repeat-cycles](repeat-cycles/) | 20 cycles, one Workspace per call against one kept open; no slow buildup |
| [concurrent-commits](concurrent-commits/) | K Workspaces on K Branches committing at once |
| [same-branch](same-branch/) | two Workspaces on one Branch: merge, conflict and --expected |
