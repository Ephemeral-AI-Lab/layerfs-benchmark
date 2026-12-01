# batch-2 — fs-workspace-one-shot

One Workspace per row (mount, Exec, Commit, unmount) on a starting state that is cheap to build: edits on large files, trees of tiny files, Git, directory operations.

Spec: [#24](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/24). Campaign rules and the image: [#29](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/issues/29).

Shares its spec with batch-1 and runs right after it.

| Suite | What it checks |
| --- | --- |
| [large-file-edit](large-file-edit/) | a small edit on a large file is stored and committed small |
| [tiny-files-read](tiny-files-read/) | stat, read and walk trees of tiny files; Mount flat with tree size |
| [tiny-files-write](tiny-files-write/) | change, create and delete tiny files; Commit and Unmount after a large change |
| [git-status](git-status/) | git status on a Git checkout of the tiny-file tree |
| [directory-ops](directory-ops/) | rename and delete a large directory, build a deep path |
