# Native Windows tiny-files-read

This is a local adapter for the read-only step in the Windows NFS plan. The
original Docker command and the [#219 case definitions](src/cases.py) are
unchanged. The public benchmark remote did not expose the earlier macOS runner
at `3b067b949e55797aad91f880fc1d8fa0fd8bdd16`. This adapter shares the current
case builder and [deterministic generator](../../shared/src/generators.py).
It does not claim parity with that unavailable revision.

## Prerequisites

Use a regular Windows console, an existing private NTFS parent, 64-bit Python
3.12, and Git for Windows installed below `%ProgramFiles%\Git`. Use the matching
local release kit. For drive access, Windows Client for NFS must already be
ready and one drive between D and Z must be free. The daemon chooses a letter
from Z down to D. The runner checks the free set and the mapping. It never
enables a Windows feature, changes services, restarts the computer or maps a
drive itself. It asks the public CLI for one read-only NFS Workspace at a time.
Run on a machine reserved for the campaign. Keep the client and Store on
this host. Do not run another copy concurrently.

The adapter targets the native development tree
`222798f58543893b46746e76a04a8b9ad7225010` based on
`5e1b83bb157b9c4274376cc3a87bb2bc3702059a`. The CLI in this tree accepts
`LAYERFS_HOME`, uses JSON by default and finds its sibling daemon. This is a
different contract from the current container runner. The kit contains the following files.

```text
bin/layerfs.exe
bin/layerfs-daemon.exe
windows-build.json
tools/windows_test.py
tools/windows_test_job.py
```

The two test helpers bound the process trees of Bash and fixture generation.
They do not load WinFsp. Use a matched kit from a trusted build. Check its
checksums before execution. The kit manifest identifies the base commit, full
local source tree, locked release flags and both binary SHA-256 values.
The preview used the following Cargo selection with Rust 1.85.1 and the MSVC
toolchain. Keep the toolchain, Cargo.lock and source pins with the evidence.

```powershell
cargo build --locked --offline --release --no-default-features --features layerfs-cli/machine -p layerfs-cli -p layerfs-daemon --bins -j 4
```

## Run

Use one new absolute output directory per arm. Every output parent must already
exist. A completed or failed case is never resumed. Use separate roots for
unrelated experiments. Use the packaged PowerShell entry or these equivalent
commands from the benchmark repository. Substitute the actual local paths.

```powershell
$Kit = 'D:\bench\kit'
$Runner = 'fs-workspace-one-shot\tiny-files-read\src\run_windows.py'
python -IB $Runner --arm ntfs --kit $Kit --out D:\bench\ntfs
python -IB $Runner --arm windows-nfs --kit $Kit --out D:\bench\windows-nfs
```

For WSL2 use Python 3.10+ inside a WSL2 guest on the same host. Put the output
under the guest's ext4 filesystem. Use the same benchmark sources. Copy the
completed JSON receipts to the report machine without changing them.

```bash
python3 -IB fs-workspace-one-shot/tiny-files-read/src/run_windows.py --arm wsl2-ext4 --out "$HOME/bench/wsl2-ext4"
```

An exit of 0 requires nine successful rows with complete cleanup. Exit 1
indicates a failure, timeout or incomplete suite. Exit 77 means zero attempted
rows. Missing NFS tools and elevated consoles yield nine NOT_RUN entries before
any Store creation. No loopback-only export, Docker or WinFsp substitution is
possible. An existing output directory is refused. Preserve the private
`plan.json`, all nine row files and `results.json`. A missing final record
after interruption means the result is incomplete. Inspect uncertain resources
before considering any further action. Never manually delete a runtime or
repeat an uncertain CLI operation.

## What runs

T1 stats every file, T2 reads every file and T3 walks the tree. Each runs with
1k, 10k and 100k files in order. Input generation uses seed 1 with 100 files
per directory. Each file has a payload size of `(i * 37) % 4097` bytes for
zero-based file index i. Every row gets a newly generated input. Its release
removes only the known files and empty fixture directories. No measured row
pre-walks the input.

| Arm | Setup | Timed work | Release |
| --- | --- | --- | --- |
| ntfs | Native Windows input | Git for Windows Bash | Input only |
| wsl2-ext4 | WSL2 guest input | Guest Bash | Input only |
| windows-nfs | Local Disposable Store, import, Branch fork and native read-only Sandbox | Mount, Git for Windows Bash at the verified drive root, unmount, close and remove Store | CLI owns LayerFS cleanup. Input release follows |

A new private Home isolates each NFS row. The calls are `store create tiny`,
`project init tiny/read INPUT`, `branch fork tiny/read lane main`,
`sandbox create tiny/read desk native --kernel nfs --read-only`,
`sandbox get desk`, `workspace mount desk lane --name bench`,
`workspace unmount desk:bench`, `sandbox close desk` and `store remove tiny`.
Commit is NOT_RUN in every row. The adapter uses the exact host command from
the case builder with Bash profiles disabled and pipefail enabled. It rejects
a failed shell, stderr, unexpected output and a wrong T3 path count. It
records mount and unmount CLI wall time and the full host command time.
A dedicated daemon handle provides ready-idle and post-unmount working sets,
plus the process high-water mark through unmount. The peak includes startup.

One sample per case per arm. The full command has 15 seconds at 1k and 10k,
25 seconds at 100k. Generating input and preparing the Store have separate
25, 60 and 300 second limits by size. Input disposal and any safety cleanup
are recorded separately. A timeout stays failed even if cleanup succeeds.
An uncertain mutation stops release of its dependencies and blocks later
rows. Direct controls use no Store, mount or daemon. They cannot demonstrate
Windows NFS or a WSL2 LayerFS mount. No cold-cache evidence is collected.
All times are diagnostics with eligibility INELIGIBLE.

## Investigating a slow T3 on local NTFS

If an official T3 child times out, the failure reason records whether a
complete size line was available. Missing output alone cannot identify a
hung process. Keep the timeout and all its receipts.

The [diagnostic runner](src/walk_diagnostic.py) owns a fresh private NTFS
tree per invocation. It adds no campaign rows. Choose one probe and a new
output path. Run these separately from the campaign. With 64-bit Python
3.12 the native probes work from this repository alone. Each child
is a single Python process. Supply the matching kit to use Windows jobs
instead. The Bash probe always requires Git for Windows and the kit.

```powershell
$Probe = 'fs-workspace-one-shot\tiny-files-read\src\walk_diagnostic.py'
python -IB $Probe --probe native-check --out D:\bench\check
python -IB $Probe --probe bash-50k --kit $Kit --out D:\bench\trace-50k
python -IB $Probe --probe native-50k --out D:\bench\query-50k
python -IB $Probe --probe native-100k --out D:\bench\query-100k
```

The 200-file `native-check` verifies the local runner and cleanup on a
small tree. It allows eight seconds each for generation and traversal.
The Bash probe traces the original command with `PS4`. Stage estimates
use the wall clock. The total uses a monotonic clock and includes process
startup and drain. A trace can perturb timing. The native probes instead
run [a single Python worker](src/ntfs_walk.py) using Windows directory
queries. They check names, lengths, file count and path count against
the generator. The process budget is 15 seconds for 50k and 25 seconds
for 100k. Generation has its own 300 second limit. Inspect `result.json`
for generation, command and release times and cleanup status.

The native worker reads file allocation from
[directory entries](https://learn.microsoft.com/en-us/windows/win32/api/winbase/ns-winbase-file_full_dir_info)
and directory allocation from each open directory's
[standard information](https://learn.microsoft.com/en-us/windows/win32/api/winbase/ns-winbase-file_standard_info).
It reports both byte totals and the sum after rounding each entry up to a
KiB. This diagnostic assumes the generator's independent regular files.
It cannot replace GNU `du` on arbitrary trees or provide a Windows NFS
result. All probe timings are ineligible for performance credit. Keep
them out of the nine-row reports.

## Report and checks

Run the renderer with the original adapter sources, the three receipt folders
and an existing output root. It checks the registered matrix, source identity,
raw times, budgets, cleanup and Commit exclusion. The output is a new local
preview in `YYYY-MM-DD/tiny-files-read/<base-commit>/windows-nfs/report.md`.
The report names the actual dirty tree. Keep the preview local until source
identity and publication scope are agreed. In a complete benchmark checkout,
run `python -B tools/readme_index.py` and `python -B tools/readme_index.py --check`
when publishing. Never index a partial checkout.

```powershell
python -IB fs-workspace-one-shot\tiny-files-read\src\report_windows.py --ntfs D:\bench\ntfs --wsl2-ext4 D:\bench\wsl2-ext4 --windows-nfs D:\bench\windows-nfs --result-root D:\bench\result
$env:BENCH_TEST_KIT = $Kit
python -IB -m unittest discover -s fs-workspace-one-shot\tiny-files-read\tests -p 'test_*.py'
```

Use a bounded test supervisor. The tests run on small inputs and mocked CLI
replies. They do not attach a drive. The public performance cases are run only
by the explicit arm commands.
