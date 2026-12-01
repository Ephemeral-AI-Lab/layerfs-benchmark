# batch-3 — fs-workspace-lifecycle

Speed of Workspaces over time: Mount and Commit as history and Branch count grow, repeated cycles, and Workspaces committing at once.

Spec: [#26](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/26). Campaign rules and the image: [#29](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/29).

Its starting states are slow to build (up to 300 s, declared). Runs after batches 1–2.

| Suite | What it measures |
| --- | --- |
| [history-depth](history-depth/) | Mount and Commit time as a Branch's history grows |
| [branch-count](branch-count/) | Mount and Commit time as the number of Branches grows |
| [repeat-cycles](repeat-cycles/) | per-cycle time over 20 cycles, one Workspace per call against one kept open |
| [concurrent-commits](concurrent-commits/) | Commit time when K Workspaces on K Branches commit at once |
