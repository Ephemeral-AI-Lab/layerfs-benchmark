"""Public LayerFS 2.0 CLI wrapper, timing, pagination, and host probes.

Strict rules (#218 / AGENTS.md):
- Public `layerfs` CLI only, invoked by absolute path with argument arrays.
- Single attempt per call, zero automatic retries.
- Both CLI exit code and Workspace Exec `exit_code` are checked.
- Every call passes `--json` (LayerFS answers in text by default) and names a
  caller (`LAYERFS_CALLER`; LayerFS refuses a call without one).
- The CLI finds its daemon and Linux bundle in its own build folder
  (`<build>/bin/layerfs`, `<build>/bundle/linux-<arch>/`); nothing else names them.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import json
import os
from pathlib import Path
import shutil
import subprocess
import time
from typing import Any


@dataclass(frozen=True)
class RunIdentity:
    """Pinned product, image, and runner metadata for a benchmark report."""

    layerfs_commit: str
    cli_sha256: str
    daemon_sha256: str
    bundle_sha256: str
    build_profile: str
    image_tag: str
    image_id: str
    benchmark_commit: str
    runner_commit: str = ""
    image_fio_sha256: str = ""
    image_mdtest_sha256: str = ""
    image_packages_count: int | None = None
    image_s1_bytes: int | None = None
    machine: str = "docker"
    machine_spec: str = "built-in `docker`, 8 CPUs / 8 GB"
    store_spec: str = "SQLite, `normal` profile, on the `docker` machine"
    host_arch: str = "x86_64"
    store_backend: str = "sqlite"
    campaign: str | None = None


@dataclass
class HostMetrics:
    """Host 1-minute load average, free disk and monotonic clock snapshot."""

    load_1m: float
    host_free_gb: float
    docker_free_gib: float | None = None
    monotonic_s: float | None = None


@dataclass
class CallResult:
    """Result of one public CLI invocation."""

    argv: list[str]
    ok: bool
    returncode: int
    duration_ms: float
    data: Any = None
    stdout: str = ""
    stderr: str = ""
    timed_out: bool = False
    error: str = ""


@dataclass
class PagedResult:
    """Result of exhausting all cursor pages of a list/diff/glob/grep CLI call."""

    base_argv: list[str]
    ok: bool
    duration_ms: float
    pages: int
    items: list[Any] = field(default_factory=list)
    last_call: CallResult | None = None
    error: str = ""


@dataclass
class ExecResult:
    """Result of one `workspace exec` invocation."""

    call: CallResult
    ok: bool
    exit_code: int | None
    stdout: str
    stderr: str
    duration_ms: float
    error: str = ""


def _parse_json_stdout(text: str) -> Any:
    stripped = text.strip()
    if not stripped:
        return None
    try:
        return json.loads(stripped)
    except json.JSONDecodeError:
        return None


def capture_host_metrics(host_path: str | Path = "/", docker_path: str | Path | None = None) -> HostMetrics:
    """Record 1-minute load average and free disk space."""
    try:
        load_1m = os.getloadavg()[0]
    except (AttributeError, OSError):
        load_1m = 0.0
    usage = shutil.disk_usage(str(host_path))
    host_free_gb = usage.free / (1000 ** 3)
    docker_free_gib: float | None = None
    if docker_path and Path(docker_path).exists():
        d_usage = shutil.disk_usage(str(docker_path))
        docker_free_gib = d_usage.free / (1024 ** 3)
    else:
        # Query docker machine root filesystem if docker is available
        try:
            proc = subprocess.run(
                ["docker", "info", "--format", "{{.DockerRootDir}}"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            root_dir = proc.stdout.strip()
            if proc.returncode == 0 and root_dir and Path(root_dir).exists():
                docker_free_gib = shutil.disk_usage(root_dir).free / (1024 ** 3)
            else:
                # Fallback: WSL root disk holds Docker Desktop / local ext4 data
                docker_free_gib = usage.free / (1024 ** 3)
        except (OSError, subprocess.SubprocessError):
            docker_free_gib = usage.free / (1024 ** 3)
    return HostMetrics(
        load_1m=round(load_1m, 2),
        host_free_gb=round(host_free_gb, 1),
        docker_free_gib=round(docker_free_gib, 1) if docker_free_gib is not None else None,
        monotonic_s=time.monotonic(),
    )


def load_env_metadata(path: str | Path) -> tuple[Path, Path, str | None, RunIdentity]:
    """Load pinned campaign environment metadata written by Phase 0 setup.

    `cli_path` is the `layerfs` of a build folder (its daemon and sealed Linux
    bundle beside it); `caller`, when given, names every call's caller.
    """
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    cli_path = Path(raw["cli_path"]).resolve()
    layerfs_root = Path(raw["layerfs_root"]).resolve()
    caller = raw.get("caller") or None
    identity = RunIdentity(
        layerfs_commit=raw["layerfs_commit"],
        cli_sha256=raw["cli_sha256"],
        daemon_sha256=raw["daemon_sha256"],
        bundle_sha256=raw["bundle_sha256"],
        build_profile=raw.get("build_profile", "release"),
        image_tag=raw.get("image_tag", "layerfs-bench:v2"),
        image_id=raw["image_id"],
        benchmark_commit=raw["benchmark_commit"],
        runner_commit=raw.get("runner_commit") or raw["benchmark_commit"],
        image_fio_sha256=raw.get("image_fio_sha256", ""),
        image_mdtest_sha256=raw.get("image_mdtest_sha256", ""),
        image_packages_count=raw.get("image_packages_count"),
        image_s1_bytes=raw.get("image_s1_bytes"),
        machine=raw.get("machine", "docker"),
        machine_spec=raw.get("machine_spec", "built-in `docker`, 8 CPUs / 8 GB"),
        store_spec=raw.get("store_spec", "SQLite, `normal` profile, on the `docker` machine"),
        host_arch=raw.get("host_arch", "x86_64"),
    )
    return cli_path, layerfs_root, caller, identity


class LayerFSCLI:
    """Thin single-attempt wrapper over the public `layerfs` binary."""

    def __init__(
        self,
        cli_path: str | Path,
        layerfs_root: str | Path,
        *,
        caller: str | None = None,
        extra_env: dict[str, str] | None = None,
    ) -> None:
        self.cli_path = Path(cli_path)
        if not self.cli_path.is_absolute():
            raise ValueError(f"cli_path must be absolute: {self.cli_path}")
        self.layerfs_root = Path(layerfs_root)
        self.caller = caller
        self.extra_env = dict(extra_env or {})

    def _env(self) -> dict[str, str]:
        env = os.environ.copy()
        env["LAYERFS_ROOT"] = str(self.layerfs_root)
        # every call names a caller; without one here, the environment's LAYERFS_CALLER
        if self.caller:
            env["LAYERFS_CALLER"] = self.caller
        env.update(self.extra_env)
        return env

    def call(
        self,
        args: list[str],
        *,
        stdin_bytes: bytes | None = None,
        timeout_s: float = 15.0,
    ) -> CallResult:
        """Execute one public CLI call with no retries and measure wall time in ms."""
        # LayerFS answers in text unless asked for JSON
        argv = [str(self.cli_path), *args, "--json"]
        start_ns = time.perf_counter_ns()
        try:
            proc = subprocess.run(
                argv,
                input=stdin_bytes,
                capture_output=True,
                timeout=timeout_s,
                env=self._env(),
            )
            elapsed_ms = (time.perf_counter_ns() - start_ns) / 1_000_000.0
            stdout_text = proc.stdout.decode("utf-8", errors="replace") if proc.stdout else ""
            stderr_text = proc.stderr.decode("utf-8", errors="replace") if proc.stderr else ""
            data = _parse_json_stdout(stdout_text)
            ok = proc.returncode == 0
            err = ""
            if not ok:
                err = stderr_text.strip() or stdout_text.strip() or f"exit code {proc.returncode}"
            return CallResult(
                argv=argv,
                ok=ok,
                returncode=proc.returncode,
                duration_ms=elapsed_ms,
                data=data,
                stdout=stdout_text,
                stderr=stderr_text,
                timed_out=False,
                error=err,
            )
        except subprocess.TimeoutExpired as exc:
            elapsed_ms = (time.perf_counter_ns() - start_ns) / 1_000_000.0
            stderr_text = ""
            if exc.stderr:
                stderr_text = (
                    exc.stderr.decode("utf-8", errors="replace")
                    if isinstance(exc.stderr, bytes)
                    else str(exc.stderr)
                )
            return CallResult(
                argv=argv,
                ok=False,
                returncode=-1,
                duration_ms=elapsed_ms,
                data=None,
                stdout="",
                stderr=stderr_text,
                timed_out=True,
                error=f"timeout after {timeout_s:g}s",
            )

    def call_paged(
        self,
        base_args: list[str],
        *,
        timeout_s: float = 15.0,
        max_pages: int = 10000,
    ) -> PagedResult:
        """Exhaust every cursor page of a paged CLI call, summing time and pages."""
        total_ms = 0.0
        pages = 0
        items: list[Any] = []
        cursor: str | None = None
        last_call: CallResult | None = None
        deadline = time.monotonic() + timeout_s

        while pages < max_pages:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return PagedResult(
                    base_argv=[str(self.cli_path), *base_args],
                    ok=False,
                    duration_ms=total_ms,
                    pages=pages,
                    items=items,
                    last_call=last_call,
                    error=f"timeout after {timeout_s:g}s across {pages} page(s)",
                )
            args = list(base_args)
            if cursor is not None:
                args.extend(["--cursor", cursor])
            res = self.call(args, timeout_s=remaining)
            last_call = res
            total_ms += res.duration_ms
            pages += 1
            if not res.ok:
                err_msg = (
                    f"timeout after {timeout_s:g}s across {pages} page(s)"
                    if res.timed_out
                    else res.error
                )
                return PagedResult(
                    base_argv=[str(self.cli_path), *base_args],
                    ok=False,
                    duration_ms=total_ms,
                    pages=pages,
                    items=items,
                    last_call=res,
                    error=err_msg,
                )
            if isinstance(res.data, dict):
                page_items = res.data.get("items")
                if isinstance(page_items, list):
                    items.extend(page_items)
                next_cursor = res.data.get("next_cursor")
                if not next_cursor:
                    return PagedResult(
                        base_argv=[str(self.cli_path), *base_args],
                        ok=True,
                        duration_ms=total_ms,
                        pages=pages,
                        items=items,
                        last_call=res,
                    )
                cursor = str(next_cursor)
            else:
                return PagedResult(
                    base_argv=[str(self.cli_path), *base_args],
                    ok=True,
                    duration_ms=total_ms,
                    pages=pages,
                    items=items,
                    last_call=res,
                )

        return PagedResult(
            base_argv=[str(self.cli_path), *base_args],
            ok=False,
            duration_ms=total_ms,
            pages=pages,
            items=items,
            last_call=last_call,
            error=f"exceeded max_pages={max_pages}",
        )

    def exec_in_workspace(
        self,
        workspace: str,
        command: str,
        *,
        timeout_s: float = 15.0,
    ) -> ExecResult:
        """Run a bash command in a mounted Workspace and check both CLI and Exec exit codes."""
        res = self.call(["workspace", "exec", workspace, command], timeout_s=timeout_s)
        if not res.ok:
            return ExecResult(
                call=res,
                ok=False,
                exit_code=None,
                stdout=res.stdout,
                stderr=res.stderr,
                duration_ms=res.duration_ms,
                error=res.error,
            )
        if not isinstance(res.data, dict) or "exit_code" not in res.data:
            return ExecResult(
                call=res,
                ok=False,
                exit_code=None,
                stdout=res.stdout,
                stderr=res.stderr,
                duration_ms=res.duration_ms,
                error="workspace exec JSON response missing exit_code",
            )
        exit_code = int(res.data["exit_code"])
        out_text = str(res.data.get("stdout", ""))
        err_text = str(res.data.get("stderr", ""))
        ok = exit_code == 0
        error = ""
        if not ok:
            error = f"exec exit_code={exit_code}: {(err_text or out_text).strip()[:400]}"
        return ExecResult(
            call=res,
            ok=ok,
            exit_code=exit_code,
            stdout=out_text,
            stderr=err_text,
            duration_ms=res.duration_ms,
            error=error,
        )
