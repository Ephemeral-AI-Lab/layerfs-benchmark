# batch-4 — fs-storage

Store bytes: deduplication, deltas, compression, history growth and bytes won back by `store compact`.

Spec: [#27](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/27). Campaign rules and the image: [#29](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/29).

Can run alongside batch-3.

| Suite | What it measures |
| --- | --- |
| [dedupe](dedupe/) | Store bytes for copies and shared dependencies |
| [deltas](deltas/) | Store bytes for edits, by how the file is saved |
| [compression](compression/) | Store bytes by data type, and per small file |
| [history-growth](history-growth/) | Store bytes as edit history and Branches grow |
| [compact](compact/) | Store bytes won back by store compact after Branches are removed |
