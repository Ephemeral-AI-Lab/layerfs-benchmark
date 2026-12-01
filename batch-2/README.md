# batch-2 — fs-workspace-one-shot

Speed with one Workspace per row (mount, Exec, Commit, unmount) on starting states that are cheap to build: edits on large files, trees of tiny files, Git, directory operations.

Spec: [#24](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/24). Campaign rules and the image: [#29](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/29).

Shares its spec with batch-1 and runs right after it.

| Suite | What it measures |
| --- | --- |
| [large-file-edit](large-file-edit/) | Exec and Commit time for a 4 KiB edit on a 1 MiB and a 100 MiB file |
| [tiny-files-read](tiny-files-read/) | stat, read and walk time on trees of tiny files, and Mount time by tree size |
| [tiny-files-write](tiny-files-write/) | change, create and delete time on trees of tiny files, with Commit and Unmount time |
| [git-status](git-status/) | git status time on a Git checkout of the tiny-file tree |
| [directory-ops](directory-ops/) | time to rename and delete a large directory and build a deep path |
