"""Owned resource tracking and reverse-order cleanup auditing."""

from __future__ import annotations

from dataclasses import dataclass, field
import re
import time
from typing import TYPE_CHECKING
import uuid

from .cli import LayerFSCLI

if TYPE_CHECKING:
    from .store import StoreBackend


def sanitize_token(text: str, max_len: int = 20) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "", text.lower())
    return (cleaned or "r")[:max_len]


def make_row_names(suite: str, case_id: str, size_label: str = "") -> tuple[str, str, str]:
    """Generate unique owned Store, Project, and Sandbox names for one row."""
    uid = uuid.uuid4().hex[:8]
    stem = sanitize_token(f"{suite[:6]}{case_id}{size_label}", max_len=18)
    store = f"s{stem}{uid}"
    project = "p"
    sandbox = f"sb{stem}{uid}"
    return store, project, sandbox


@dataclass
class CleanupRecord:
    """Outcome of releasing one owned resource."""

    kind: str
    name: str
    ok: bool
    detail: str = ""


class ResourceTracker:
    """Tracks exact resources created by one row and cleans them in reverse order."""

    def __init__(self, backend: StoreBackend | None = None) -> None:
        from .store import SqliteStoreBackend

        self.backend: StoreBackend = backend if backend is not None else SqliteStoreBackend()
        self.workspaces: list[str] = []
        self.sandboxes: list[str] = []
        self.stores: list[str] = []
        self.databases: list[str] = []

    def add_workspace(self, handle: str) -> None:
        if handle and handle not in self.workspaces:
            self.workspaces.append(handle)

    def remove_workspace_record(self, handle: str) -> None:
        if handle in self.workspaces:
            self.workspaces.remove(handle)

    def add_sandbox(self, name: str) -> None:
        if name and name not in self.sandboxes:
            self.sandboxes.append(name)

    def remove_sandbox_record(self, name: str) -> None:
        if name in self.sandboxes:
            self.sandboxes.remove(name)

    def add_store(self, name: str) -> None:
        if name and name not in self.stores:
            self.stores.append(name)

    def remove_store_record(self, name: str) -> None:
        if name in self.stores:
            self.stores.remove(name)

    def add_database(self, name: str) -> None:
        if name and name not in self.databases:
            self.databases.append(name)

    def remove_database_record(self, name: str) -> None:
        if name in self.databases:
            self.databases.remove(name)

    def cleanup(self, cli: LayerFSCLI, *, timeout_s: float = 60.0) -> list[CleanupRecord]:
        """Release any remaining owned resources (workspaces -> sandboxes -> stores -> databases).

        If a timed-out Exec left a command running in a Workspace (`Busy`),
        cancel it first via `workspace cancel` before unmounting. Store removal
        delegates to `self.backend` (`store remove` for SQLite; `store disconnect`
        plus `DROP DATABASE` for PostgreSQL).
        """
        records: list[CleanupRecord] = []

        for ws in list(reversed(self.workspaces)):
            res = cli.call(["workspace", "unmount", ws], timeout_s=timeout_s)
            if not res.ok and ("Busy" in res.error or "workspace.cancel" in res.error):
                cli.call(["workspace", "cancel", ws], timeout_s=timeout_s)
                time.sleep(0.5)
                res = cli.call(["workspace", "unmount", ws], timeout_s=timeout_s)
            records.append(CleanupRecord("workspace", ws, res.ok, res.error))
            if res.ok:
                self.remove_workspace_record(ws)

        for sb in list(reversed(self.sandboxes)):
            res = cli.call(["sandbox", "remove", sb], timeout_s=timeout_s)
            records.append(CleanupRecord("sandbox", sb, res.ok, res.error))
            if res.ok:
                self.remove_sandbox_record(sb)

        for store in list(reversed(self.stores)):
            res = self.backend.remove(cli, store, timeout_s=timeout_s)
            records.append(CleanupRecord("store", store, res.ok, res.error))
            if res.ok:
                self.remove_store_record(store)

        for db in list(reversed(self.databases)):
            ok, err = self.backend.drop_database(db, timeout_s=timeout_s)
            records.append(CleanupRecord("database", db, ok, err))
            if ok:
                self.remove_database_record(db)

        return records

    @property
    def leftovers(self) -> list[str]:
        items: list[str] = []
        items.extend(f"workspace:{w}" for w in self.workspaces)
        items.extend(f"sandbox:{s}" for s in self.sandboxes)
        items.extend(f"store:{s}" for s in self.stores)
        items.extend(f"database:{d}" for d in self.databases)
        return items


@dataclass
class CampaignCleanup:
    """Aggregated cleanup status across every row of a suite."""

    failures: list[str] = field(default_factory=list)

    def record_tracker(self, row_label: str, tracker: ResourceTracker, records: list[CleanupRecord]) -> None:
        for rec in records:
            if not rec.ok:
                self.failures.append(f"{row_label}: {rec.kind} `{rec.name}` ({rec.detail})")
        for left in tracker.leftovers:
            entry = f"{row_label}: leftover {left}"
            if not any(left.split(":", 1)[1] in f for f in self.failures):
                self.failures.append(entry)

    @property
    def is_complete(self) -> bool:
        return len(self.failures) == 0

    def render(self) -> str:
        if self.is_complete:
            return "COMPLETE"
        lines = ["INCOMPLETE:"]
        for item in self.failures:
            lines.append(f"- {item}")
        return "\n".join(lines)
