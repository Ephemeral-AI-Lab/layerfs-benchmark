# deltabox: agent rules

Read the root [AGENTS.md](../../AGENTS.md) first; this file adds only what differs. Both suites run in one image ([image/](image/)) with the same inputs ([_lib/workloads.py](_lib/workloads.py)).

## storage

- **Measures**: bytes at rest after the last accept (nothing timed) for T1–T5, each with three arms run one after another in one container: LayerFS (one fresh SQLite Store per row, host-mode Workspace, one Commit per step), deltabox-lite (`cbcow-through` session, one `commit` per step, state outside the project) and Git (one commit per step, then one full repack).
- **LayerFS bytes**: `store get --with stats` `file_bytes` less an empty-Store floor (one Store, one empty project), read after unmount and after the host daemon exits (about 60 s; a readiness wait, not a retry). `stored_bytes` and the db + WAL file sizes are reported beside it.
- **deltabox-lite bytes**: apparent bytes of its state folder at each step boundary before the accept (peak), and of the project and state folders after `session stop`. Hard links count once.
- **Inputs**: built once per run under `/work/inputs` from the seeds in `shared/` and the fs-storage suites; every arm reads the same files. S1 `node_modules` and click come from `layerfs-bench:v2`.
- **One attempt per call**; a failed call fails its row, which is kept. Every command has a 120 s cap.
- **Cleanup**: each row's folders are removed after it is measured; the container and its `/work` volume are removed at exit.

## speed

- **Measures**: wall time of each CLI call or command, measured around the process by the runner (`time.perf_counter`), for P1–P5. One sample per case and arm; P1 and P2 are sequences of 20 and 16 calls, reported per call (median, min, max, first).
- **Arms**: plain shell (the floor), deltabox-lite one-shot (`run --commit` / `run --abort`), deltabox-lite session (`exec` + `commit` / `abort`), LayerFS with the Workspace kept mounted (command in the mount + `workspace commit`; abort is `unmount --discard`), LayerFS one-shot (mount, command, commit, unmount). LayerFS commands run as plain processes in a host-mode mount; deltabox-lite commands run in its Sandlock sandbox.
- **Cache state**: warm from each arm's own setup writes, the same for every arm. Nothing pre-reads a measured input. No cache is dropped: the Docker VM is shared, so no cold claim is made. All times are diagnostics.
- **Budget**: each command should finish within 15 s; slower ones are listed in the report, never rerun or retimed. Every command has a 120 s cap.
- **Peak RSS**: VmHWM of the LayerFS daemon (host mode) or the deltabox-lite session helper, read before unmount or `session stop`.
- **Cleanup**: each row's folders are removed after it runs; the container and its `/work` volume are removed at exit.
