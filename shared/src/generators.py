"""Deterministic data generators and starting-state builders (seed = 1).

Implements the exact dataset definitions from #218-#223:
- Large random files via `openssl enc -aes-128-ctr` with pinned key/iv.
- Tiny-file trees: 100 files/dir, file i has `(i * 37) % 4097` bytes.
- Shared pseudo-source tree (#221, reused by #220 & #222): 10,000 text files in
  100 directories, 1-12 KiB each (~60 MB), plus optional 100 MiB `big.txt` and
  1,000-file `bulk/` folder.
- Seeded edit generator: 70% line edits, 10% creates, 5% deletes, 10% renames,
  5% appends, 5 operations per Commit, with a deterministic `<hot file>` edited
  roughly 1 in every 10 Commits.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import json
import os
from pathlib import Path
import random
import subprocess
import tempfile
import time
from typing import Any

from .cli import LayerFSCLI
from .resources import ResourceTracker
from .store import SqliteStoreBackend, StoreBackend

# Pinned AES-128-CTR key/IV pairs (seed 1) for deterministic random byte streams
BIG_KEY_HEX = "00112233445566778899aabbccddeeff"
BIG_IV_HEX = "0102030405060708090a0b0c0d0e0f10"
PATCH_KEY_HEX = "ffeeddccbbaa99887766554433221100"
PATCH_IV_HEX = "100f0e0d0c0b0a090807060504030201"
ALT_KEY_HEX = "1234567890abcdef1234567890abcdef"
ALT_IV_HEX = "fedcba0987654321fedcba0987654321"

GREP_WORD = "layerfs_bench_needle"


def generate_openssl_random_file(
    dest: str | Path,
    size_bytes: int,
    *,
    key_hex: str = BIG_KEY_HEX,
    iv_hex: str = BIG_IV_HEX,
) -> Path:
    """Create an exact-size deterministic random file via `openssl enc -aes-128-ctr`."""
    dest_path = Path(dest)
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.Popen(
        [
            "openssl",
            "enc",
            "-aes-128-ctr",
            "-K",
            key_hex,
            "-iv",
            iv_hex,
            "-nosalt",
            "-out",
            str(dest_path),
        ],
        stdin=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    assert proc.stdin is not None
    chunk = b"\x00" * (1024 * 1024)
    remaining = size_bytes
    try:
        while remaining > 0:
            to_write = chunk if remaining >= len(chunk) else b"\x00" * remaining
            proc.stdin.write(to_write)
            remaining -= len(to_write)
        proc.stdin.close()
    except BrokenPipeError:
        pass
    stderr = proc.stderr.read().decode("utf-8", errors="replace") if proc.stderr else ""
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"openssl enc failed (rc={rc}): {stderr}")
    actual = dest_path.stat().st_size
    if actual != size_bytes:
        raise RuntimeError(f"expected {size_bytes} bytes, got {actual}")
    return dest_path


def generate_tiny_files_tree(
    root: str | Path,
    file_count: int,
    *,
    subdir: str | None = None,
    git_init: bool = False,
) -> Path:
    """Generate the #219 tiny-files tree: 100 files/dir, file i is `(i * 37) % 4097` bytes."""
    root_path = Path(root)
    base = root_path / subdir if subdir else root_path
    base.mkdir(parents=True, exist_ok=True)
    # Deterministic printable payload block (4096 bytes) so slicing is O(1)
    rng = random.Random(1)
    alphabet = b"abcdefghijklmnopqrstuvwxyz0123456789 \n"
    template = bytes(rng.choice(alphabet) for _ in range(4096))

    dirs_needed = (file_count + 99) // 100
    for d in range(dirs_needed):
        (base / f"d{d}").mkdir(exist_ok=True)

    for i in range(file_count):
        d = i // 100
        f = i % 100
        size = (i * 37) % 4097
        target = base / f"d{d}" / f"f{f}"
        if size == 0:
            target.write_bytes(b"")
        else:
            offset = (i * 13) % 4096
            doubled = template + template
            target.write_bytes(doubled[offset : offset + size])

    if git_init:
        env = os.environ.copy()
        env.update(
            {
                "GIT_AUTHOR_NAME": "bench",
                "GIT_AUTHOR_EMAIL": "bench@example.com",
                "GIT_COMMITTER_NAME": "bench",
                "GIT_COMMITTER_EMAIL": "bench@example.com",
                "GIT_AUTHOR_DATE": "2026-12-02T00:00:00Z",
                "GIT_COMMITTER_DATE": "2026-12-02T00:00:00Z",
            }
        )
        for cmd in (
            ["git", "init", "-q", "-b", "main"],
            ["git", "add", "-A"],
            ["git", "-c", "gc.auto=0", "commit", "-q", "-m", "initial tree"],
        ):
            subprocess.run(cmd, cwd=str(root_path), env=env, check=True, capture_output=True)

    return root_path


@dataclass
class PseudoFileInfo:
    """Minimal tracked state for one file in the shared pseudo-source tree."""

    path: str
    line_count: int
    version: int = 0
    lines: list[str] | None = None


@dataclass
class PseudoTreeState:
    """In-memory index of the shared #221 pseudo-source tree for edit generation."""

    files: dict[str, PseudoFileInfo] = field(default_factory=dict)
    hot_file: str = "d000/f000.py"
    sample_small_file: str = "d000/f001.py"
    sample_dir: str = "d000"
    big_file: str | None = None
    big_file_anchor_line: str | None = None
    bulk_dir: str | None = None
    created_seq: int = 0
    renamed_seq: int = 0

    def clone(self) -> PseudoTreeState:
        return PseudoTreeState(
            files={
                k: PseudoFileInfo(
                    path=v.path,
                    line_count=v.line_count,
                    version=v.version,
                    lines=list(v.lines) if v.lines is not None else None,
                )
                for k, v in self.files.items()
            },
            hot_file=self.hot_file,
            sample_small_file=self.sample_small_file,
            sample_dir=self.sample_dir,
            big_file=self.big_file,
            big_file_anchor_line=self.big_file_anchor_line,
            bulk_dir=self.bulk_dir,
            created_seq=self.created_seq,
            renamed_seq=self.renamed_seq,
        )


def _pseudo_file_lines(file_index: int, target_bytes: int) -> list[str]:
    """Build deterministic pseudo-source lines totaling approximately `target_bytes`."""
    lines: list[str] = []
    size = 0
    line_no = 0
    while size < target_bytes:
        if line_no == 2 and file_index % 25 == 0:
            line = f"def fn_{file_index}_{line_no}(x): return x + {file_index}  # {GREP_WORD}"
        else:
            line = f"val_{file_index}_{line_no} = ({file_index} * {line_no + 7}) ^ 0x{(file_index * 31 + line_no) & 0xffff:04x}"
        lines.append(line)
        size += len(line) + 1
        line_no += 1
    return lines


def generate_pseudo_code_tree(
    root: str | Path,
    file_count: int = 10_000,
    *,
    seed: int = 1,
    include_big_txt: bool = False,
    big_txt_bytes: int = 100 * 1024 * 1024,
    include_bulk: bool = False,
    bulk_count: int = 1_000,
    keep_lines_in_memory: bool = False,
) -> PseudoTreeState:
    """Generate the #221 shared pseudo-source tree (default: 10,000 files, 1-12 KiB, ~60 MB)."""
    root_path = Path(root)
    root_path.mkdir(parents=True, exist_ok=True)
    rng = random.Random(seed)
    state = PseudoTreeState()

    dirs_needed = max(1, (file_count + 99) // 100)
    for d in range(dirs_needed):
        (root_path / f"d{d:03d}").mkdir(exist_ok=True)

    for i in range(file_count):
        d = i // 100
        f = i % 100
        rel = f"d{d:03d}/f{f:03d}.py"
        target_bytes = rng.randint(1024, 12 * 1024)
        lines = _pseudo_file_lines(i, target_bytes)
        content = "\n".join(lines) + "\n"
        (root_path / rel).write_text(content, encoding="utf-8")
        # Always keep lines for hot_file and small subset; optionally all
        store_lines = lines if (keep_lines_in_memory or i < 400) else None
        state.files[rel] = PseudoFileInfo(path=rel, line_count=len(lines), version=0, lines=store_lines)

    state.hot_file = "d000/f000.py"
    state.sample_small_file = "d000/f001.py" if file_count > 1 else "d000/f000.py"
    state.sample_dir = "d000"

    if include_big_txt:
        big_path = root_path / "big.txt"
        anchor = "big_line_00000010 = anchor_token_for_layerfs_edit_benchmark_v2"
        filler_template = "big_payload_row_{idx:08d} = 'abcdefghijklmnopqrstuvwxyz0123456789_0123456789'\n"
        with big_path.open("w", encoding="utf-8", newline="\n") as fh:
            written = 0
            idx = 0
            # Write first 20 lines with explicit unique anchor on line 10
            while written < big_txt_bytes:
                if idx == 10:
                    line = anchor + "\n"
                else:
                    line = filler_template.format(idx=idx)
                fh.write(line)
                written += len(line)
                idx += 1
        state.big_file = "big.txt"
        state.big_file_anchor_line = anchor

    if include_bulk:
        bulk_root = root_path / "bulk"
        bulk_root.mkdir(exist_ok=True)
        for i in range(bulk_count):
            (bulk_root / f"b{i:04d}.txt").write_text(
                f"bulk file {i} content payload line 0\n" * 16,
                encoding="utf-8",
            )
        state.bulk_dir = "bulk"

    return state


def abs_project_path(rel: str) -> str:
    """LayerFS 2.0 `file.*` calls require absolute project paths starting with `/`."""
    return "/" + rel.lstrip("/")


class SeededEditGenerator:
    """Seeded 5-op/Commit generator: 70% edit, 10% create, 5% delete, 10% rename, 5% append."""

    def __init__(self, state: PseudoTreeState, *, seed: int = 1) -> None:
        self.state = state
        self.rng = random.Random(seed)
        self.commit_index = 0
        # Editable pool of files with cached lines so every `edit` matches cleanly
        self._editable_paths: list[str] = [
            p for p, info in sorted(state.files.items()) if info.lines is not None
        ]
        if not self._editable_paths:
            raise ValueError("SeededEditGenerator requires files with tracked lines")

    def _pick_editable(self, exclude: set[str]) -> PseudoFileInfo:
        candidates = [
            p
            for p in self._editable_paths
            if p not in exclude and p != self.state.hot_file and p in self.state.files
        ]
        if not candidates:
            candidates = [p for p in self._editable_paths if p in self.state.files]
        path = self.rng.choice(candidates)
        return self.state.files[path]

    def _make_edit_op(self, info: PseudoFileInfo) -> dict[str, Any]:
        assert info.lines is not None and len(info.lines) > 0
        idx = self.rng.randrange(len(info.lines))
        old_line = info.lines[idx]
        info.version += 1
        new_line = f"{old_line.split('  # rev=')[0]}  # rev={self.commit_index}_{info.version}"
        info.lines[idx] = new_line
        return {
            "op": "edit",
            "path": abs_project_path(info.path),
            "old_string": old_line,
            "new_string": new_line,
        }

    def _make_create_op(self) -> dict[str, Any]:
        self.state.created_seq += 1
        d = self.state.created_seq % 100
        rel = f"d{d:03d}/gen_{self.state.created_seq:05d}.py"
        lines = [
            f"gen_val_{self.state.created_seq}_{j} = {j * 17 + self.state.created_seq}"
            for j in range(24)
        ]
        self.state.files[rel] = PseudoFileInfo(path=rel, line_count=len(lines), version=0, lines=lines)
        self._editable_paths.append(rel)
        return {
            "op": "write",
            "path": abs_project_path(rel),
            "content": "\n".join(lines) + "\n",
        }

    def _make_delete_op(self, exclude: set[str]) -> dict[str, Any]:
        protected = {self.state.hot_file, self.state.sample_small_file} | exclude
        candidates = [p for p in self._editable_paths if p not in protected and p in self.state.files]
        if len(candidates) <= 10:
            # Fallback to create if pool would shrink too low
            return self._make_create_op()
        path = self.rng.choice(candidates)
        del self.state.files[path]
        self._editable_paths.remove(path)
        return {"op": "rm", "path": abs_project_path(path)}

    def _make_rename_op(self, exclude: set[str]) -> dict[str, Any]:
        protected = {self.state.hot_file, self.state.sample_small_file} | exclude
        candidates = [p for p in self._editable_paths if p not in protected and p in self.state.files]
        if not candidates:
            return self._make_create_op()
        old_path = self.rng.choice(candidates)
        self.state.renamed_seq += 1
        parent = old_path.rsplit("/", 1)[0]
        new_path = f"{parent}/mv_{self.state.renamed_seq:05d}.py"
        info = self.state.files.pop(old_path)
        info.path = new_path
        self.state.files[new_path] = info
        self._editable_paths.remove(old_path)
        self._editable_paths.append(new_path)
        return {"op": "mv", "from": abs_project_path(old_path), "to": abs_project_path(new_path)}

    def _make_append_op(self, info: PseudoFileInfo) -> dict[str, Any]:
        assert info.lines is not None
        info.version += 1
        new_line = f"appended_{self.commit_index}_{info.version} = {self.commit_index}"
        info.lines.append(new_line)
        info.line_count = len(info.lines)
        return {
            "op": "write",
            "path": abs_project_path(info.path),
            "content": "\n".join(info.lines) + "\n",
        }

    def next_commit_changes(self, ops_per_commit: int = 5) -> list[dict[str, Any]]:
        """Generate one Commit's list of `file.apply` change objects."""
        self.commit_index += 1
        changes: list[dict[str, Any]] = []
        touched: set[str] = set()

        # Touch hot_file roughly 1 in every 10 commits (commits 1, 11, 21, ... or 10, 20, ...)
        start_op = 0
        if self.commit_index % 10 == 1 and self.state.hot_file in self.state.files:
            hot = self.state.files[self.state.hot_file]
            changes.append(self._make_edit_op(hot))
            touched.add(hot.path)
            start_op = 1

        for _ in range(start_op, ops_per_commit):
            roll = self.rng.random()
            if roll < 0.70:
                info = self._pick_editable(touched)
                changes.append(self._make_edit_op(info))
                touched.add(info.path)
            elif roll < 0.80:
                op = self._make_create_op()
                changes.append(op)
                touched.add(op["path"])
            elif roll < 0.85:
                op = self._make_delete_op(touched)
                changes.append(op)
                touched.add(op["path"])
            elif roll < 0.95:
                op = self._make_rename_op(touched)
                changes.append(op)
                touched.add(op.get("to") or op.get("path", ""))
            else:
                info = self._pick_editable(touched)
                changes.append(self._make_append_op(info))
                touched.add(info.path)

        return changes


def make_workspace_edit_command(changes: list[dict[str, Any]]) -> str:
    """Convert a small `file.apply` change list into a single bash command for Workspace Exec."""
    payload = json.dumps(changes)
    py_script = (
        "import json, os, pathlib, sys\n"
        "changes = json.loads(sys.argv[1])\n"
        "for c in changes:\n"
        "  op = c['op']\n"
        "  if op == 'edit':\n"
        "    p = pathlib.Path(c['path'].lstrip('/'))\n"
        "    txt = p.read_text(encoding='utf-8')\n"
        "    p.write_text(txt.replace(c['old_string'], c['new_string'], 1), encoding='utf-8')\n"
        "  elif op == 'write':\n"
        "    p = pathlib.Path(c['path'].lstrip('/'))\n"
        "    p.parent.mkdir(parents=True, exist_ok=True)\n"
        "    p.write_text(c['content'], encoding='utf-8')\n"
        "  elif op == 'rm':\n"
        "    pathlib.Path(c['path'].lstrip('/')).unlink(missing_ok=True)\n"
        "  elif op == 'mv':\n"
        "    src, dst = pathlib.Path(c['from'].lstrip('/')), pathlib.Path(c['to'].lstrip('/'))\n"
        "    dst.parent.mkdir(parents=True, exist_ok=True)\n"
        "    os.replace(src, dst)\n"
    )
    import shlex

    return f"python3 -c {shlex.quote(py_script)} {shlex.quote(payload)}"


def sha256_file(path: str | Path) -> tuple[str, int]:
    """Return `(sha256_hex, size_bytes)` of one file."""
    h = hashlib.sha256()
    size = 0
    with Path(path).open("rb") as fh:
        while True:
            chunk = fh.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
            size += len(chunk)
    return h.hexdigest(), size


class WholeFileUniqueTracker:
    """Tracks whole-file unique bytes (overlayfs / Docker-layer copy-up reference)."""

    def __init__(self) -> None:
        self._seen: dict[str, int] = {}

    def add_bytes(self, data: bytes) -> None:
        digest = hashlib.sha256(data).hexdigest()
        self._seen.setdefault(digest, len(data))

    def add_text(self, text: str) -> None:
        self.add_bytes(text.encode("utf-8"))

    def add_file(self, path: str | Path) -> None:
        digest, size = sha256_file(path)
        self._seen.setdefault(digest, size)

    def add_directory(self, root: str | Path) -> None:
        root_path = Path(root)
        for dirpath, _, filenames in os.walk(root_path):
            for name in sorted(filenames):
                fp = Path(dirpath) / name
                if fp.is_file() and not fp.is_symlink():
                    self.add_file(fp)

    @property
    def total_bytes(self) -> int:
        return sum(self._seen.values())


@dataclass
class PrepResult:
    """Result of building a row's starting Store before the timer."""

    ok: bool
    duration_ms: float
    first_commit: str | None = None
    head_commit: str | None = None
    error: str = ""


def prepare_store_on_host(
    cli: LayerFSCLI,
    tracker: ResourceTracker,
    store: str,
    project: str,
    init_dir: str | Path,
    *,
    branch: str | None = "lane",
    commits_apply: list[list[dict[str, Any]]] | None = None,
    extra_branches: list[tuple[str, list[dict[str, Any]] | None]] | None = None,
    move_to_machine: str | None = "docker",
    prep_budget_s: float = 25.0,
    backend: StoreBackend | None = None,
) -> PrepResult:
    """Build a fresh Store (`create`/`connect` -> `project init` -> forks/applies -> `move`/`attach`)."""
    start_ns = time.perf_counter_ns()
    deadline = time.monotonic() + prep_budget_s
    first_commit: str | None = None
    head_commit: str | None = None
    active_backend = backend if backend is not None else getattr(tracker, "backend", None) or SqliteStoreBackend()

    def _rem() -> float:
        return max(0.5, deadline - time.monotonic())

    res = active_backend.create(cli, tracker, store, timeout_s=_rem())
    if not res.ok:
        return PrepResult(False, (time.perf_counter_ns() - start_ns) / 1e6, error=f"store create: {res.error}")

    res = cli.call(["project", "init", f"{store}/{project}", str(init_dir)], timeout_s=_rem())
    if not res.ok:
        return PrepResult(False, (time.perf_counter_ns() - start_ns) / 1e6, error=f"project init: {res.error}")
    if isinstance(res.data, dict):
        first_commit = res.data.get("commit")
        head_commit = first_commit

    if branch:
        res = cli.call(["branch", "fork", f"{store}/{project}", branch, "main"], timeout_s=_rem())
        if not res.ok:
            return PrepResult(False, (time.perf_counter_ns() - start_ns) / 1e6, error=f"branch fork {branch}: {res.error}")

    with tempfile.TemporaryDirectory(prefix="lfs-apply-") as tmp_dir:
        tmp_path = Path(tmp_dir)
        if commits_apply:
            target_branch = branch or "lane"
            for idx, changes in enumerate(commits_apply):
                if time.monotonic() > deadline:
                    return PrepResult(
                        False,
                        (time.perf_counter_ns() - start_ns) / 1e6,
                        first_commit=first_commit,
                        head_commit=head_commit,
                        error=f"prep budget {prep_budget_s:g}s exceeded at commit {idx + 1}/{len(commits_apply)}",
                    )
                cf = tmp_path / f"c{idx}.json"
                cf.write_text(json.dumps(changes), encoding="utf-8")
                res = cli.call(
                    ["file", "apply", f"{store}/{project}", target_branch, "--from", str(cf)],
                    timeout_s=_rem(),
                )
                if not res.ok:
                    return PrepResult(
                        False,
                        (time.perf_counter_ns() - start_ns) / 1e6,
                        first_commit=first_commit,
                        head_commit=head_commit,
                        error=f"file apply #{idx + 1}: {res.error}",
                    )
                if isinstance(res.data, dict) and res.data.get("commit"):
                    head_commit = str(res.data["commit"])
                    if idx == 0 and first_commit is None:
                        first_commit = head_commit

        if extra_branches:
            for b_idx, (b_name, b_changes) in enumerate(extra_branches):
                if time.monotonic() > deadline:
                    return PrepResult(
                        False,
                        (time.perf_counter_ns() - start_ns) / 1e6,
                        first_commit=first_commit,
                        head_commit=head_commit,
                        error=f"prep budget {prep_budget_s:g}s exceeded at branch {b_idx + 1}/{len(extra_branches)}",
                    )
                res = cli.call(["branch", "fork", f"{store}/{project}", b_name, "main"], timeout_s=_rem())
                if not res.ok:
                    return PrepResult(
                        False,
                        (time.perf_counter_ns() - start_ns) / 1e6,
                        first_commit=first_commit,
                        head_commit=head_commit,
                        error=f"branch fork {b_name}: {res.error}",
                    )
                if b_changes:
                    cf = tmp_path / f"b{b_idx}.json"
                    cf.write_text(json.dumps(b_changes), encoding="utf-8")
                    res = cli.call(
                        ["file", "apply", f"{store}/{project}", b_name, "--from", str(cf)],
                        timeout_s=_rem(),
                    )
                    if not res.ok:
                        return PrepResult(
                            False,
                            (time.perf_counter_ns() - start_ns) / 1e6,
                            first_commit=first_commit,
                            head_commit=head_commit,
                            error=f"file apply on {b_name}: {res.error}",
                        )

    if move_to_machine:
        res = active_backend.place_on_machine(cli, store, move_to_machine, timeout_s=_rem())
        if not res.ok:
            action = "store attach" if active_backend.name == "postgresql" else "store move"
            return PrepResult(
                False,
                (time.perf_counter_ns() - start_ns) / 1e6,
                first_commit=first_commit,
                head_commit=head_commit,
                error=f"{action} {move_to_machine}: {res.error}",
            )

    return PrepResult(
        True,
        (time.perf_counter_ns() - start_ns) / 1e6,
        first_commit=first_commit,
        head_commit=head_commit,
    )
