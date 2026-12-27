"""Verify and render a local report from three #219 read-only runs."""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from datetime import date
from pathlib import Path

SRC = Path(__file__).resolve().parent
sys.path.insert(0, str(SRC))
from native_host import BUILD, sha
from run_windows import ARMS, BENCHMARK, NFS, PHASES, ROOT, build_cases, fresh

STATES = ("PASS", "FAIL", "TIMEOUT", "NOT_RUN")
LABELS = {"ntfs": "Direct NTFS", "wsl2-ext4": "Direct WSL2 ext4", "windows-nfs": "Windows NFS"}
DRIVE_MODULE = (SRC / "native_nfs.py").relative_to(ROOT).as_posix()
# The direct controls never import the drive module. The initial preview
# stopped before any NFS operation because the OS tools were absent.
FIRST_PREFLIGHT = "f1048282a275f7e5ad3c33c14b8b903f22063ae84e60a40fe5dbe1475ac16557"


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def check_success(arm, case, row):
    need(row["cleanup"] == "COMPLETE" and row["exec_exit"] == row["generator_exit"] == 0, "unclean PASS")
    ns = row["observed_ns"]
    need(0 < ns["command"] <= int(case.budget_s * 1e9), "command over budget")
    need(0 < ns["input"] <= int(case.prep_budget_s * 1e9), "generation over budget")
    if arm == NFS:
        need(0 < ns["prepare"] <= int(case.prep_budget_s * 1e9), "preparation over budget")
        need(not row["retained"] and row["uncertain"] is None, "retained ownership")
        need(
            [c["op"] for c in row["calls"]]
            == [
                "store.create",
                "project.init",
                "branch.fork",
                "sandbox.create",
                "sandbox.get",
                "workspace.mount",
                "workspace.unmount",
                "sandbox.close",
                "store.remove",
            ]
            and all(c["exit"] == 0 for c in row["calls"]),
            "incomplete CLI lifecycle",
        )
        for point in ("ready_idle", "unmounted_idle"):
            rss = row["rss"][point]
            need(0 < rss["working_set_bytes"] <= rss["lifetime_peak_bytes"], "bad RSS")
    else:
        need(not row["calls"] and row["rss"] is None, "direct control has LayerFS activity")
    for phase, value in row["phase_ms"].items():
        if phase == "Exec" or (arm == NFS and phase in ("Mount", "Unmount")):
            need(
                math.isfinite(value)
                and 0 < ns[phase] <= ns["command"]
                and value == round(ns[phase] / 1e6, 3),
                "invalid raw time",
            )
        else:
            need(value is None, "extra timing")
    if case.case == "T3":
        need(row["walk"]["paths"] == 1 + case.file_count + case.file_count // 100, "bad path count")


def source_index(group):
    """Keep receipt spelling intact and compare relative paths across hosts."""
    original = group["source"]
    index = {name.replace("\\", "/"): digest for name, digest in original.items()}
    need(len(index) == len(original), "ambiguous source path")
    return index


def check_sources(group):
    sources = source_index(group)
    for key in ("cases.py", "native_host.py", "native_nfs.py", "run_windows.py", "generators.py"):
        source = ROOT / "shared/src" / key if key == "generators.py" else SRC / key
        recorded = sources.get(source.relative_to(ROOT).as_posix())
        if key == "native_nfs.py" and recorded == FIRST_PREFLIGHT:
            need(all(not row["calls"] for row in group["rows"]), "unexpected older drive call")
            if group["arm"] == NFS:
                need(all(row["status"] == "NOT_RUN" for row in group["rows"]), "unverified drive revision")
        else:
            need(sha(source) == recorded, "source drift")
    return {name: pin for name, pin in sources.items() if name != DRIVE_MODULE}


def verify(folder, arm):
    data = read(folder / "results.json")
    plan = read(folder / "plan.json")
    need(data["arm"] == arm and data["benchmark"] == BENCHMARK, "wrong arm or benchmark")
    need(data["cache"] == "INELIGIBLE" and data["n"] == 1 and not data["verified_cold"], "cache or n changed")
    need(data["workers"] == data["seed"] == 1, "wrong preparation")
    need(data["profile"] == ("Disposable/WAL/OFF" if arm == NFS else "N/A"), "wrong profile")
    need(all(data[k] == v for k, v in plan.items() if k != "rows"), "identity changed after registration")
    need(len(data["rows"]) == len(plan["rows"]) == 9, "missing rows")
    check_sources(data)
    for case, row, registered in zip(build_cases(), data["rows"], plan["rows"], strict=True):
        need(registered == fresh(case), "registered matrix changed")
        need(
            all(
                row[k] == registered[k]
                for k in ("id", "command", "files", "budget_s", "prep_budget_s", "cache", "commit")
            ),
            "workload drift",
        )
        need(row == read(folder / (registered["id"] + ".json")), "row receipt mismatch")
        status = row["status"]
        need(status in STATES, "unknown outcome")
        need(row["cleanup"] in ("COMPLETE", "INCOMPLETE", "NOT_RUN"), "invalid cleanup")
        need(not any(c["op"] == "workspace.commit" for c in row["calls"]), "unexpected Commit")
        need(set(row["phase_ms"]) == set(PHASES) and row["phase_ms"]["Commit"] is None, "invalid phases")
        if status == "PASS":
            check_success(arm, case, row)
        else:
            need(row["reason"] and all(t is None for t in row["phase_ms"].values()), "invalid failure")
            if status == "NOT_RUN":
                need(
                    not row["calls"] and row["cleanup"] == "NOT_RUN" and not row["observed_ns"],
                    "unrun activity",
                )
    states = {r["cleanup"] for r in data["rows"]}
    expected = "INCOMPLETE" if "INCOMPLETE" in states else "COMPLETE" if "COMPLETE" in states else "NOT_RUN"
    need(data["cleanup"] == expected, "wrong cleanup rollup")
    return data


def counts(group):
    return ", ".join(f"{n} {s}" for s in STATES if (n := sum(r["status"] == s for r in group["rows"])))


def growth(values):
    if None in values:
        return "—"
    return "yes" if max(values) > 2 * min(values) and max(values) - min(values) > 5 else "no"


def ms(value):
    return "—" if value is None else f"{value:.3f}"


def safe_reason(text):
    return re.sub(r"[\da-fA-F]{24,}", "[redacted]", text).replace("|", "/").replace("\n", " ")[:200]


def table(*values):
    return "| " + " | ".join(map(str, values)) + " |"


def metadata(groups, build):
    body = [
        "## Run",
        "",
        table("Item", "Value"),
        table("---", "---"),
        table(
            "Suite",
            "fs-workspace-one-shot / tiny-files-read, [#219](https://github.com/Ephemeral-AI-Lab/layerfs-project/issues/219)",
        ),
        table("LayerFS", f"`{build['head']}` with local Windows changes, source tree `{build['tree']}`"),
        table(
            "Release",
            f"CLI `{build['files']['layerfs.exe']}`, daemon `{build['files']['layerfs-daemon.exe']}`",
        ),
        table(
            "Store",
            "SQLite Disposable / WAL / synchronous=OFF on NTFS for NFS only. Durable disabled and NOT_RUN",
        ),
        table(
            "Isolation",
            "One input per case. Each attempted NFS row owns one Store, Branch, Sandbox and Workspace. No container image or Linux bundle",
        ),
        table(
            "Harness",
            f"layerfs-benchmark `{BENCHMARK}` with the Windows adapter. One construction worker, seed 1",
        ),
        table(
            "Timing",
            "15 s for 1k and 10k, 25 s for 100k. Input generation and Store preparation each have a separate 25 s / 60 s / 300 s limit. Input disposal is separate",
        ),
        table(
            "Command",
            "Direct controls time Bash with pipefail. The NFS budget covers mounting, host execution, unmounting, Sandbox close and Store removal",
        ),
        table(
            "Verification",
            "Exit status, stderr and the natural T3 path count. No pre-walk or extra reads during a row",
        ),
        table(
            "Cache",
            "Generation can populate OS caches. Earlier phases can warm Store and daemon caches. No shared caches cleared",
        ),
        table(
            "Runner",
            "`python -IB fs-workspace-one-shot/tiny-files-read/src/run_windows.py --arm ARM --out NEW_DIR` with `--kit KIT` on Windows. ARM is `ntfs`, `wsl2-ext4` or `windows-nfs`",
        ),
        "",
        table(
            "Arm",
            "Host / Python",
            "CPUs",
            "UTC start",
            "Wall s",
            "Load 1m, start → end",
            "Free GiB, start → end",
        ),
        table("---", "---", "---:", "---", "---:", "---", "---"),
    ]
    for g in groups:
        a, b = g["start"], g["end"]
        load = " → ".join(
            f"{s['load_average_1min']:.2f}" if s["load_average_1min"] is not None else "unavailable"
            for s in (a, b)
        )
        body.append(
            table(
                LABELS[g["arm"]],
                a["os"] + " / " + a["python"],
                a["logical_cpu"],
                a["utc"],
                g["wall_s"],
                load,
                f"{a['disk_free_bytes'] / 2**30:.2f} → {b['disk_free_bytes'] / 2**30:.2f}",
            )
        )
    return body


def phases(groups):
    body = [
        "",
        "## Results",
        "",
        (
            "Times in milliseconds. A dash indicates an unavailable or inapplicable phase. "
            "Commit is NOT_RUN (read-only) on all nine Windows NFS rows."
        ),
        "",
    ]
    for g in groups:
        body += [
            f"### {LABELS[g['arm']]}",
            "",
            table("Case", "Size", *PHASES, "Outcome"),
            table("---", "---", "---:", "---:", "---:", "---:", "---"),
        ]
        for r in g["rows"]:
            values = [ms(r["phase_ms"][phase]) if phase != "Commit" else "NOT_RUN" for phase in PHASES]
            body.append(table(*r["id"].split("-"), *values, r["status"]))
        body.append("")
    body += [
        "### By size",
        "",
        "Growth requires the largest value to exceed twice the smallest and be more than 5 ms higher. Incomplete triplets have no verdict.",
        "",
        table("Arm", "Case", "Phase", "1k", "10k", "100k", "Grows with size?"),
        table("---", "---", "---", "---:", "---:", "---:", "---"),
    ]
    for g in groups:
        for offset in (0, 3, 6):
            rows = g["rows"][offset : offset + 3]
            for phase in PHASES if g["arm"] == NFS else ("Exec",):
                v = [r["phase_ms"][phase] for r in rows]
                body.append(table(LABELS[g["arm"]], rows[0]["id"][:2], phase, *map(ms, v), growth(v)))
    body += [
        "",
        "### Daemon memory",
        "",
        "Windows working set in bytes from the newly identified daemon. Idle readings follow setup and unmount. The peak covers the process lifetime through unmount.",
        "",
        table("Row", "Ready idle", "After unmount", "Peak through unmount"),
        table("---", "---:", "---:", "---:"),
    ]
    for r in groups[-1]["rows"]:
        mem = r["rss"] or {}
        missing = "NOT_RUN" if r["status"] == "NOT_RUN" else "UNAVAILABLE"
        items = [
            mem.get(point, {}).get("working_set_bytes", missing) for point in ("ready_idle", "unmounted_idle")
        ]
        peak = mem.get("unmounted_idle", {}).get("lifetime_peak_bytes", missing)
        body.append(table(r["id"], *items, peak))
    return body


def disposition(groups):
    body = ["", "## Observations", ""]
    for g in groups:
        walks = ", ".join(str(r["walk"]["paths"]) for r in g["rows"] if "walk" in r and r["status"] == "PASS")
        if walks:
            body.append(f"- {LABELS[g['arm']]} returned {walks} paths in the completed T3 cases.")
    if all(r["status"] == "NOT_RUN" for r in groups[-1]["rows"]):
        body.append(
            "- No Windows drive was mounted. Mount cost, client reads and daemon memory remain unmeasured."
        )
    body += [
        "",
        "## Failed and unrun rows",
        "",
        table("Arm", "Case", "Size", "Outcome", "Reason"),
        table("---", "---", "---", "---", "---"),
    ]
    issues = 0
    for g in groups:
        for r in g["rows"]:
            if r["status"] != "PASS":
                issues += 1
                body.append(
                    table(LABELS[g["arm"]], *r["id"].split("-"), r["status"], safe_reason(r["reason"]))
                )
    if not issues:
        body.append(table("All", "—", "—", "—", "None"))
    body += [
        "",
        "## Limitations",
        "",
        (
            "WSL2 runs on this Windows host on ext4. A LayerFS Linux Workspace remains unmeasured. "
            "Differences in OS, shell utilities, scheduling and cache state preclude performance ranking. "
            "The [macOS run](https://github.com/Ephemeral-AI-Lab/layerfs-benchmark/blob/7f801df209f78f5c0ebfacd8978807e7a7a3492e/result/2026-12-25/tiny-files-read/47cbcf6c4567d7705478aa56e2eeec27cc86f335/macos-nfs/report.md) has a different machine, Store profile and build."
        ),
        "",
        "## Cleanup",
        "",
    ]
    for g in groups:
        details = {
            "NOT_RUN": "No runtime resources acquired.",
            "INCOMPLETE": "See private receipts for retained resources.",
            "COMPLETE": "All acquired resources released.",
        }[g["cleanup"]]
        body.append(f"- {LABELS[g['arm']]} — Cleanup: {g['cleanup']}. {details}")
    return body


def render(groups):
    ntfs, wsl, nfs = groups
    need([g["arm"] for g in groups] == list(ARMS), "wrong group order")
    need(check_sources(ntfs) == check_sources(wsl) == check_sources(nfs), "different runner revisions")
    build = nfs["host"]["build"]
    need(build == ntfs["host"]["build"] and build["tree"] == BUILD, "mismatched Windows builds")
    need(ntfs["host"]["tools"] == nfs["host"]["tools"], "different Windows toolchains")
    need(re.fullmatch("[a-f0-9]{40}", build["head"]), "missing full product commit")
    completion = date.fromisoformat(max(g["end"]["utc"][:10] for g in groups))
    body = [
        f"# tiny-files-read — {completion} / Windows NFS",
        "",
        f"**Windows NFS has {counts(nfs)}. NTFS has {counts(ntfs)}. WSL2 ext4 has {counts(wsl)}.**",
        "",
        (
            "Local diagnostic preview. Caches are uncontrolled (INELIGIBLE). Each attempted case has one sample. "
            "Each direct control runs the same Bash command on its own filesystem, without LayerFS."
        ),
        "",
    ]
    body += metadata(groups, build) + phases(groups) + disposition(groups)
    return Path(str(completion)) / "tiny-files-read" / build["head"] / NFS / "report.md", "\n".join(
        body
    ) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arm in ARMS:
        parser.add_argument("--" + arm, type=Path, required=True)
    parser.add_argument("--result-root", type=Path, required=True)
    args = parser.parse_args()
    groups = [verify(getattr(args, arm.replace("-", "_")), arm) for arm in ARMS]
    relative, body = render(groups)
    folder = args.result_root.resolve(strict=True)
    for part in relative.parts[:-1]:
        folder = folder / part
        if folder.is_symlink() or folder.resolve() != folder:
            raise ValueError("redirected report location")
        folder.mkdir(exist_ok=True)
    path = folder / "report.md"
    with path.open("x", encoding="utf-8", newline="\n") as fp:
        fp.write(body)
    print(path)


if __name__ == "__main__":
    main()
