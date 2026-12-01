# fs-storage
> run order: 2

Store bytes: deduplication, deltas, compression, history growth and bytes won back by `store compact`.

Spec: [layerfs-project#221](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/221). Campaign rules and the image: [layerfs-project#218](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/218).

Can run alongside fs-workspace-lifecycle. Most rows commit by `file` calls on a Store on this computer, with no Sandbox.

| Suite | What it measures |
| --- | --- |
| [dedupe](dedupe/) | Store bytes for copies and shared dependencies |
| [deltas](deltas/) | Store bytes for edits, by how the file is saved |
| [compression](compression/) | Store bytes by data type, and per small file |
| [history-growth](history-growth/) | Store bytes as edit history and Branches grow |
| [compact](compact/) | Store bytes won back by store compact after Branches are removed |
