"""Store backend abstraction for SQLite (default) and PostgreSQL (#228).

One interface, two backends:
- Create: `store create` vs `CREATE DATABASE` + `store connect --user --password-stdin`
- Place:  `store move <s> <machine>` vs `store attach <s> --machine <machine>`
- Remove: `store remove` vs `store disconnect` + `DROP DATABASE`
- Bytes:  SQLite file + WAL (`stats["size"]`) vs `pg_database_size`
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass, replace
import json
from pathlib import Path
import re
import subprocess
import time
from typing import Any, Callable, TYPE_CHECKING

from .cli import CallResult, LayerFSCLI, RunIdentity, load_env_metadata

if TYPE_CHECKING:
    from .resources import ResourceTracker

VALID_STORES = ("sqlite", "postgresql")
_PG_IDENT_RE = re.compile(r"^[a-z_][a-z0-9_]{0,62}$")

PsqlRunner = Callable[[str, float], tuple[bool, str, str]]


def validate_pg_identifier(name: str, *, label: str = "identifier") -> str:
    """Ensure a PostgreSQL database/role identifier is safe before SQL interpolation."""
    if not _PG_IDENT_RE.fullmatch(name):
        raise ValueError(f"invalid PostgreSQL {label}: {name!r}")
    return name


@dataclass(frozen=True)
class PostgresConfig:
    """PostgreSQL server metadata loaded from the `postgresql` block of `env.json`."""

    container: str
    port: int
    user: str
    password_file: Path
    image_tag: str
    image_digest: str
    server_version: str
    cpus: str
    memory: str
    host: str = "127.0.0.1"
    admin_user: str = "postgres"
    synchronous_commit: str = "local"

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> PostgresConfig:
        required = (
            "container",
            "port",
            "user",
            "password_file",
            "image_tag",
            "image_digest",
            "cpus",
            "memory",
        )
        missing = [k for k in required if not raw.get(k)]
        if missing:
            raise ValueError(f"env.json `postgresql` block missing required keys: {', '.join(missing)}")
        sync = str(raw.get("synchronous_commit", "local"))
        if sync != "local":
            raise ValueError(f"#228 only allows synchronous_commit=local, got {sync!r}")
        user = validate_pg_identifier(str(raw["user"]), label="user")
        admin_user = validate_pg_identifier(str(raw.get("admin_user", "postgres")), label="admin_user")
        return cls(
            container=str(raw["container"]),
            port=int(raw["port"]),
            user=user,
            password_file=Path(str(raw["password_file"])),
            image_tag=str(raw["image_tag"]),
            image_digest=str(raw["image_digest"]),
            server_version=str(raw.get("server_version") or raw["image_tag"]),
            cpus=str(raw["cpus"]),
            memory=str(raw["memory"]),
            host=str(raw.get("host", "127.0.0.1")),
            admin_user=admin_user,
            synchronous_commit=sync,
        )

    def format_store_spec(self) -> str:
        return (
            f"PostgreSQL {self.server_version} (`{self.image_tag}`, `{self.image_digest}`), "
            f"`synchronous_commit={self.synchronous_commit}`, "
            f"server in Docker on `{self.host}:{self.port}` "
            f"(`--cpus {self.cpus}`, `--memory {self.memory}`)"
        )


def _docker_psql_runner(config: PostgresConfig) -> PsqlRunner:
    """Execute one SQL statement via `docker exec <container> psql`."""

    def _run(sql: str, timeout_s: float) -> tuple[bool, str, str]:
        argv = [
            "docker",
            "exec",
            config.container,
            "psql",
            "-U",
            config.admin_user,
            "-d",
            "postgres",
            "-v",
            "ON_ERROR_STOP=1",
            "-Atqc",
            sql,
        ]
        try:
            proc = subprocess.run(argv, capture_output=True, text=True, timeout=timeout_s)
        except subprocess.TimeoutExpired:
            return False, "", f"psql timeout after {timeout_s:g}s"
        except OSError as exc:
            return False, "", f"docker exec psql failed: {exc}"
        stdout = (proc.stdout or "").strip()
        stderr = (proc.stderr or "").strip()
        if proc.returncode != 0:
            return False, stdout, stderr or stdout or f"psql exit {proc.returncode}"
        return True, stdout, ""

    return _run


class StoreBackend:
    """Abstract Store backend interface shared by all benchmark suites."""

    name: str = "sqlite"
    campaign: str | None = None

    def create(
        self,
        cli: LayerFSCLI,
        tracker: ResourceTracker,
        store: str,
        *,
        timeout_s: float = 60.0,
    ) -> CallResult:
        raise NotImplementedError

    def place_on_machine(
        self,
        cli: LayerFSCLI,
        store: str,
        machine: str,
        *,
        timeout_s: float = 180.0,
    ) -> CallResult:
        raise NotImplementedError

    def remove(
        self,
        cli: LayerFSCLI,
        store: str,
        *,
        timeout_s: float = 60.0,
    ) -> CallResult:
        raise NotImplementedError

    def drop_database(self, db_name: str, *, timeout_s: float = 60.0) -> tuple[bool, str]:
        return True, ""

    def store_size_bytes(
        self,
        cli: LayerFSCLI,
        store: str,
        stats: dict[str, Any],
        *,
        timeout_s: float = 30.0,
    ) -> tuple[bool, int, str]:
        raise NotImplementedError


class SqliteStoreBackend(StoreBackend):
    """Default SQLite Store backend (`store create` / `move` / `remove`)."""

    name = "sqlite"
    campaign = None

    def create(
        self,
        cli: LayerFSCLI,
        tracker: ResourceTracker,
        store: str,
        *,
        timeout_s: float = 60.0,
    ) -> CallResult:
        res = cli.call(["store", "create", store], timeout_s=timeout_s)
        if res.ok:
            tracker.add_store(store)
        return res

    def place_on_machine(
        self,
        cli: LayerFSCLI,
        store: str,
        machine: str,
        *,
        timeout_s: float = 180.0,
    ) -> CallResult:
        return cli.call(["store", "move", store, machine], timeout_s=timeout_s)

    def remove(
        self,
        cli: LayerFSCLI,
        store: str,
        *,
        timeout_s: float = 60.0,
    ) -> CallResult:
        res = cli.call(["store", "remove", store], timeout_s=timeout_s)
        if not res.ok and "InUse" in res.error:
            for wait_s in (2.0, 5.0, 10.0):
                time.sleep(wait_s)
                res = cli.call(["store", "remove", store], timeout_s=timeout_s)
                if res.ok or "InUse" not in res.error:
                    break
        return res

    def store_size_bytes(
        self,
        cli: LayerFSCLI,
        store: str,
        stats: dict[str, Any],
        *,
        timeout_s: float = 30.0,
    ) -> tuple[bool, int, str]:
        return True, int(stats.get("size", 0)), ""


class PostgresStoreBackend(StoreBackend):
    """PostgreSQL Store backend (`CREATE DATABASE` + `store connect` / `attach` / `disconnect` + `DROP DATABASE`)."""

    name = "postgresql"
    campaign = "postgresql"

    def __init__(
        self,
        config: PostgresConfig,
        *,
        psql_runner: PsqlRunner | None = None,
    ) -> None:
        self.config = config
        self._psql = psql_runner or _docker_psql_runner(config)

    def db_name(self, store: str) -> str:
        return validate_pg_identifier(store, label="database name")

    def store_url(self, store: str) -> str:
        db = self.db_name(store)
        return f"postgresql://{self.config.host}:{self.config.port}/{db}"

    def _read_password(self) -> str:
        text = self.config.password_file.read_text(encoding="utf-8")
        pw = text.rstrip("\r\n")
        if not pw:
            raise ValueError(f"PostgreSQL password file is empty: {self.config.password_file}")
        return pw

    def create(
        self,
        cli: LayerFSCLI,
        tracker: ResourceTracker,
        store: str,
        *,
        timeout_s: float = 60.0,
    ) -> CallResult:
        db = self.db_name(store)
        start_ns = time.perf_counter_ns()
        ok, _, err = self._psql(f"CREATE DATABASE {db} OWNER {self.config.user};", timeout_s)
        if not ok:
            elapsed = (time.perf_counter_ns() - start_ns) / 1_000_000.0
            return CallResult(
                argv=["psql", "CREATE DATABASE", db],
                ok=False,
                returncode=1,
                duration_ms=elapsed,
                error=f"CREATE DATABASE {db}: {err}",
            )
        # Track the database immediately so `tracker.cleanup` drops it even if `store connect` fails.
        tracker.add_database(db)

        try:
            password = self._read_password()
        except (OSError, ValueError) as exc:
            elapsed = (time.perf_counter_ns() - start_ns) / 1_000_000.0
            return CallResult(
                argv=["store", "connect", store],
                ok=False,
                returncode=1,
                duration_ms=elapsed,
                error=f"read password_file: {exc}",
            )

        res = cli.call(
            [
                "store",
                "connect",
                store,
                self.store_url(store),
                "--user",
                self.config.user,
                "--password-stdin",
                "--synchronous-commit",
                self.config.synchronous_commit,
            ],
            stdin_bytes=(password + "\n").encode("utf-8"),
            timeout_s=timeout_s,
        )
        if res.ok:
            tracker.add_store(store)
        return res

    def place_on_machine(
        self,
        cli: LayerFSCLI,
        store: str,
        machine: str,
        *,
        timeout_s: float = 180.0,
    ) -> CallResult:
        return cli.call(["store", "attach", store, "--machine", machine], timeout_s=timeout_s)

    def remove(
        self,
        cli: LayerFSCLI,
        store: str,
        *,
        timeout_s: float = 60.0,
    ) -> CallResult:
        res = cli.call(["store", "disconnect", store], timeout_s=timeout_s)
        if not res.ok and "InUse" in res.error:
            for wait_s in (2.0, 5.0, 10.0):
                time.sleep(wait_s)
                res = cli.call(["store", "disconnect", store], timeout_s=timeout_s)
                if res.ok or "InUse" not in res.error:
                    break
        return res

    def drop_database(self, db_name: str, *, timeout_s: float = 60.0) -> tuple[bool, str]:
        db = validate_pg_identifier(db_name, label="database name")
        ok, _, err = self._psql(f"DROP DATABASE IF EXISTS {db} WITH (FORCE);", timeout_s)
        return ok, err

    def store_size_bytes(
        self,
        cli: LayerFSCLI,
        store: str,
        stats: dict[str, Any],
        *,
        timeout_s: float = 30.0,
    ) -> tuple[bool, int, str]:
        db = self.db_name(store)
        ok, out, err = self._psql(f"SELECT pg_database_size('{db}');", timeout_s)
        if not ok:
            return False, 0, f"pg_database_size({db}): {err}"
        try:
            return True, int(out.splitlines()[-1].strip()), ""
        except (IndexError, ValueError):
            return False, 0, f"unexpected pg_database_size({db}) output: {out!r}"

    def list_non_system_databases(self, *, timeout_s: float = 30.0) -> tuple[bool, list[str], str]:
        ok, out, err = self._psql(
            "SELECT datname FROM pg_database WHERE datistemplate = false AND datname <> 'postgres' ORDER BY datname;",
            timeout_s,
        )
        if not ok:
            return False, [], err
        dbs = [line.strip() for line in out.splitlines() if line.strip()]
        return True, dbs, ""


def add_store_arg(parser: argparse.ArgumentParser) -> None:
    """Register the shared `--store sqlite|postgresql` option (default: `sqlite`)."""
    parser.add_argument(
        "--store",
        choices=VALID_STORES,
        default="sqlite",
        help="Store backend to benchmark (default: sqlite)",
    )


def format_run_command(script_rel: str, env_arg: str, store_kind: str = "sqlite") -> str:
    """Render the reproducible runner invocation string for report metadata."""
    base = f"python3 {script_rel} --env {env_arg}"
    if store_kind != "sqlite":
        return f"{base} --store {store_kind}"
    return base


def resolve_store_context(
    env_path: str | Path,
    store_kind: str = "sqlite",
    *,
    psql_runner: PsqlRunner | None = None,
) -> tuple[LayerFSCLI, RunIdentity, StoreBackend]:
    """Load `env.json` and construct `(cli, identity, backend)` for the selected `--store`."""
    if store_kind not in VALID_STORES:
        raise ValueError(f"unsupported store backend {store_kind!r}; expected one of {VALID_STORES}")
    cli_path, layerfs_root, bundle_dir, identity = load_env_metadata(env_path)
    cli = LayerFSCLI(cli_path, layerfs_root, bundle_dir=bundle_dir)
    if store_kind == "sqlite":
        return cli, identity, SqliteStoreBackend()

    raw = json.loads(Path(env_path).read_text(encoding="utf-8"))
    pg_raw = raw.get("postgresql")
    if not isinstance(pg_raw, dict):
        raise ValueError(f"env.json ({env_path}) missing `postgresql` object required for --store postgresql")
    pg_cfg = PostgresConfig.from_dict(pg_raw)
    if psql_runner is None and not pg_cfg.password_file.is_file():
        raise FileNotFoundError(f"PostgreSQL password_file not found: {pg_cfg.password_file}")
    pg_identity = replace(
        identity,
        store_spec=pg_cfg.format_store_spec(),
        store_backend="postgresql",
        campaign="postgresql",
    )
    return cli, pg_identity, PostgresStoreBackend(pg_cfg, psql_runner=psql_runner)
