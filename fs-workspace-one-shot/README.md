# fs-workspace-one-shot
> run order: 1

Speed with one Workspace per row (mount, Exec, Commit, unmount) on starting states that are cheap to build: edits on large files, trees of tiny files, Git, directory operations.

Spec: [layerfs-project#219](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/219). Campaign rules and the image: [layerfs-project#218](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/218).

Runs first: it writes the runner in `shared/` and builds the image every batch uses.

| Suite | What it measures |
| --- | --- |
| [large-file-edit](large-file-edit/) | Exec and Commit time for a 4 KiB edit on a 1 MiB and a 100 MiB file |
| [tiny-files-read](tiny-files-read/) | stat, read and walk time on trees of tiny files, and Mount time by tree size |
| [tiny-files-write](tiny-files-write/) | change, create and delete time on trees of tiny files, with Commit and Unmount time |
| [git-status](git-status/) | git status time on a Git checkout of the tiny-file tree |
| [directory-ops](directory-ops/) | time to rename and delete a large directory and build a deep path |
