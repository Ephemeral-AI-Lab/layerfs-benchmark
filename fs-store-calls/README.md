# fs-store-calls
> run order: 3

Speed of calls on a project with no Sandbox or mount: `commit`, `branch` and `file` reads and writes, as history, Branch count and tree size grow.

Spec: [layerfs-project#222](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/222). Campaign rules and the image: [layerfs-project#218](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/218).

Runs after fs-workspace-lifecycle and fs-storage, and before fs-basic.

| Suite | What it measures |
| --- | --- |
| [history-reads](history-reads/) | commit list, get and diff, file history, read --at and blame time as history grows |
| [branch-calls](branch-calls/) | branch fork, get, publish, list and remove time as the number of Branches grows |
| [file-reads](file-reads/) | file read, stat, list, glob and grep time without a Workspace |
| [file-writes](file-writes/) | file write, edit, rm, mkdir, mv, cp and apply time, one Commit each |
| [inherited-export](inherited-export/) | branch-qualified single-file export of an inherited commit as child depth grows |
