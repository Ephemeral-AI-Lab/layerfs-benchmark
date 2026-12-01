# batch-4 — fs-storage

Store bytes: deduplication, deltas, compression, history growth and bytes won back by `store compact`.

Spec: [#27](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/27). Campaign rules and the image: [#29](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/29).

Can run alongside batch-3.

| Suite | What it checks |
| --- | --- |
| [dedupe](dedupe/) | copies and shared dependencies are stored once |
| [deltas](deltas/) | edits are stored as deltas or shared chunks, by how the file is saved |
| [compression](compression/) | bytes stored by data type, and the overhead per small file |
| [history-growth](history-growth/) | Store bytes as edit history and Branches grow on the generated tree |
| [compact](compact/) | bytes won back by store compact after Branches are removed |
