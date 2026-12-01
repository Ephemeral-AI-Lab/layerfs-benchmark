# batch-1 — fs-basic

Standard filesystem tools through a mounted Workspace: POSIX correctness (pjdfstest, fsx, fsstress) and small-file, metadata and I/O speed (smallfile, mdtest, fio).

Spec: [#24](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/24). Campaign rules and the image: [#29](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/29).

Runs first: it also writes the runner in `shared/` and builds the image.

| Suite | What it checks |
| --- | --- |
| [fio](fio/) | sequential and random file I/O |
| [fsstress](fsstress/) | random concurrent file operations |
| [fsx](fsx/) | random file reads, writes and truncates checked by fsx |
| [mdtest](mdtest/) | create, stat and remove 512 empty files or directories |
| [pjdfstest](pjdfstest/) | POSIX file semantics through a Workspace, non-root subset |
| [smallfile](smallfile/) | two-worker small-file create, read, stat, rename and delete |
