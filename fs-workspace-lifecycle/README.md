# fs-workspace-lifecycle
> run order: 2

Speed of Workspaces over time: Mount and Commit as history and Branch count grow, repeated cycles, and Workspaces committing at once.

Spec: [layerfs-project#220](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/220). Campaign rules and the image: [layerfs-project#218](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/218).

Its starting states are slow to build (up to 300 s, declared). Runs after fs-workspace-one-shot; can run alongside fs-storage.

| Suite | What it measures |
| --- | --- |
| [history-depth](history-depth/) | Mount and Commit time as a Branch's history grows |
| [branch-count](branch-count/) | Mount and Commit time as the number of Branches grows |
| [repeat-cycles](repeat-cycles/) | per-cycle time over 20 cycles, one Workspace per call against one kept open |
| [concurrent-commits](concurrent-commits/) | Commit time when K Workspaces on K Branches commit at once |
