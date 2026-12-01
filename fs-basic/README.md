# fs-basic
> run order: 4

Speed of standard filesystem benchmark tools through a mounted Workspace: small files (smallfile), metadata (mdtest) and file I/O (fio).

Spec: [layerfs-project#223](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/223). Campaign rules and the image: [layerfs-project#218](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/218).

Runs last.

| Suite | What it measures |
| --- | --- |
| [smallfile](smallfile/) | two-worker small-file create, read, stat, rename and delete time |
| [mdtest](mdtest/) | create, stat and remove time for 512 empty files or directories |
| [fio](fio/) | sequential and random file I/O time |
