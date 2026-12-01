# batch-1 — fs-basic

Standard filesystem tools through a mounted Workspace: POSIX correctness (pjdfstest, fsx, fsstress) and small-file, metadata and I/O speed (smallfile, mdtest, fio).

Spec: [#24](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/24). Campaign rules and the image: [#29](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/29).

Runs first: it also writes the runner in `shared/` and builds the image.

| Suite |
| --- |
| [fio](fio/) |
| [fsstress](fsstress/) |
| [fsx](fsx/) |
| [mdtest](mdtest/) |
| [pjdfstest](pjdfstest/) |
| [smallfile](smallfile/) |
