# batch-5 — fs-store-calls

Speed of Store calls with no Sandbox or mount (`file`, `commit`, `branch`) as history and Branch count grow.

Spec: [#28](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/28). Campaign rules and the image: [#29](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/29).

Runs after batches 1–4.

| Suite | What it measures |
| --- | --- |
| [history-reads](history-reads/) | commit list, commit diff, file history and file read --at time as history grows |
| [branch-calls](branch-calls/) | branch fork, publish, list and remove time as the number of Branches grows |
| [file-calls](file-calls/) | file read, write, edit, grep, glob, list and stat time |
