# batch-1 — fs-basic

Speed of standard filesystem benchmark tools through a mounted Workspace: small files (smallfile), metadata (mdtest) and file I/O (fio).

Spec: [#24](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/24). Campaign rules and the image: [#29](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/29).

Runs first: it also writes the runner in `shared/` and builds the image.

| Suite | What it measures |
| --- | --- |
| [smallfile](smallfile/) | two-worker small-file create, read, stat, rename and delete time |
| [mdtest](mdtest/) | create, stat and remove time for 512 empty files or directories |
| [fio](fio/) | sequential and random file I/O time |
