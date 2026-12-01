# batch-5 — fs-store-calls

Speed of calls on a project with no Sandbox or mount: `commit`, `branch` and `file` reads and writes, as history, Branch count and tree size grow.

Spec: [#28](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/28). Campaign rules and the image: [#29](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/29).

Runs after batches 1–4.

| Suite | What it measures |
| --- | --- |
| [history-reads](history-reads/) | commit list, get and diff, file history, read --at and blame time as history grows |
| [branch-calls](branch-calls/) | branch fork, get, publish, list and remove time as the number of Branches grows |
| [file-reads](file-reads/) | file read, stat, list, glob and grep time without a Workspace |
| [file-writes](file-writes/) | file write, edit, rm, mkdir, mv, cp and apply time, one Commit each |
