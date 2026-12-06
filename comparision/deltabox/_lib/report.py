#!/usr/bin/env python3
"""Render a comparison suite's JSON result as `report.md` tables.

    python3 comparision/deltabox/_lib/report.py <storage.json|speed.json> <report.md> [--notes notes.md]

The bold outcome line, run table and result tables are generated; the
observations come from `--notes` (written after reading the tables), so the
generated numbers and the prose stay separate.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

MB = 1_000_000


def mb(n: int | float | None) -> str:
    return "—" if n is None else f"{n / MB:,.2f}"


def ratio(a: float | None, b: float | None) -> str:
    return "—" if not a or not b else f"{a / b:,.1f}×"


def ms(v: float | None) -> str:
    return "—" if v is None else f"{v:,.1f}"


def run_table(d: dict) -> list[str]:
    i = d["identity"]
    return [
        "| Item | Value |",
        "| --- | --- |",
        f"| Image | `{i['image']}` |",
        f"| LayerFS | source `{i['layerfs_source']}`; `{i['layerfs_version']}`; CLI sha256 `{i['layerfs_sha256'][:16]}…`, daemon `{i['layerfs_daemon_sha256'][:16]}…` |",
        f"| deltabox-lite | source `{i['deltabox_source']}`; `{i['deltabox_version']}`; sha256 `{i['deltabox_sha256'][:16]}…` |",
        f"| Git | `{i['git_version']}` |",
        f"| Machine | Docker Desktop VM, kernel `{i['kernel']}` `{i['machine']}`, {i['cpus']} CPUs, {i['memory'].get('MemTotal', '?')}; shared with other agents |",
        f"| Work folder | `{i['work_fs']}` |",
        f"| User | `{i['user']}` |",
        f"| Load (VM, 1/5/15 min) | start `{' '.join(i['loadavg_start'].split()[:3])}`" + (f", end `{' '.join(d['loadavg_end'].split()[:3])}`" if d.get("loadavg_end") else "") + " |",
        f"| Inputs built | {d['inputs_s']} s (not timed against any arm) |",
    ]


def storage(d: dict) -> list[str]:
    floor = d["floor"]["stats"]
    rows = d["rows"]
    ok = sum(1 for r in rows for a in ("git", "layerfs", "deltabox") if r[a]["ok"])
    n = len(rows) * 3
    out = [f"**{ok} of {n} rows ran; {n - ok} failed.** Nothing is timed.", "", "## Run", "", *run_table(d), ""]
    out += [
        "## Headline: bytes at rest after the last accept",
        "",
        "MB = 10⁶ bytes. *Logical* is the sum of every accepted state's file bytes (the starting tree counts as one state).",
        "",
        "| Case | States | Logical MB | LayerFS Store MB | deltabox-lite alone MB | deltabox-lite + Git MB | Logical ÷ LayerFS | Logical ÷ (deltabox-lite + Git) |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in rows:
        g, l, x = r["git"], r["layerfs"], r["deltabox"]
        lfs = l["stats"]["file_bytes"] - floor["file_bytes"] if l["ok"] else None
        alone = x["live_tree"]["apparent"] + x["state_after_stop"]["apparent"] if x["ok"] else None
        withgit = g["live_tree_apparent"] + g["git_dir"] if g["ok"] else None
        logical = g.get("logical")
        out.append(
            f"| {r['case']} | {g.get('states', '—')} | {mb(logical)} | {mb(lfs)} | {mb(alone)} | {mb(withgit)} | {ratio(logical, lfs)} | {ratio(logical, withgit)} |"
        )
    out += [
        "",
        "- **LayerFS Store** = the Store's database pages (`store get --with stats` `file_bytes`) less an empty Store with one empty project "
        f"({floor['file_bytes']:,} B), read after every Workspace is unmounted and the host daemon has exited. It holds every accepted state; nothing else is on disk.",
        "- **deltabox-lite alone** = the project folder (the live tree) plus its state folder after `session stop`. It keeps only the latest state: no history.",
        "- **deltabox-lite + Git** = the live tree plus `.git` after one commit per accepted state and `git repack -a -d -f --window=10 --depth=50`: the cheapest way to keep the same history beside deltabox-lite.",
        "",
        "## Parts",
        "",
        "| Case | Whole-file unique MB | LayerFS packs (`stored_bytes`) MB | LayerFS db + WAL on disk MB | Git pack + idx MB | live tree MB | deltabox-lite pending undo, peak MB | deltabox-lite state after stop MB |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in rows:
        g, l, x = r["git"], r["layerfs"], r["deltabox"]
        out.append(
            "| {c} | {wfu} | {st} | {disk} | {pack} | {live} | {peak} | {after} |".format(
                c=r["case"],
                wfu=mb(g.get("whole_file_unique")),
                st=mb(l["stats"]["stored_bytes"] - floor["stored_bytes"]) if l["ok"] else "—",
                disk=mb(l["db"] + l["wal"] - d["floor"]["db"] - d["floor"]["wal"]) if l["ok"] else "—",
                pack=mb(g.get("pack_idx")),
                live=mb(g.get("live_tree_apparent")),
                peak=mb(x["peak_state"]["apparent"]) if x["ok"] else "—",
                after=mb(x["state_after_stop"]["apparent"]) if x["ok"] else "—",
            )
        )
    out += [
        "",
        "- *Whole-file unique* = distinct file contents across all states: what keeping each changed file whole would cost (overlayfs-style copy-up), before compression.",
        "- *Pending undo, peak* = deltabox-lite's state folder (apparent bytes) at the largest step boundary, after a change and before its accept.",
        "",
        "## Cases",
        "",
        "| Case | Workload | Isolates | From |",
        "| --- | --- | --- | --- |",
    ]
    for r in rows:
        out.append(f"| {r['case']} | {r['description']} | {r['isolates']} | {r['origin']} |")
    return out


ARM_ORDER = ("shell", "deltabox-run", "deltabox-session", "layerfs-kept", "layerfs-oneshot")
ARM_NAME = {
    "shell": "plain shell (no tool)",
    "deltabox-run": "deltabox-lite `run --commit/--abort` (one-shot)",
    "deltabox-session": "deltabox-lite session (`exec` + `commit`)",
    "layerfs-kept": "LayerFS, Workspace kept mounted",
    "layerfs-oneshot": "LayerFS one-shot (mount, command, commit, unmount)",
}


def speed(d: dict) -> list[str]:
    rows = d["rows"]
    n = sum(len(r["arms"]) for r in rows)
    ok = sum(1 for r in rows for a in r["arms"].values() if a["ok"])
    over = [f"{r['case']} {k}: {o}" for r in rows for k, a in r["arms"].items() for o in a.get("over_budget", [])]
    out = [
        f"**{ok} of {n} rows ran; {n - ok} failed; all times are diagnostics** (one sample per case and arm, warm from each arm's own setup writes).",
        "",
        "## Run",
        "",
        *run_table(d),
        "",
    ]
    for r in rows:
        out += [f"## {r['case']}: {r['description']}", ""]
        arms = [a for a in ARM_ORDER if a in r["arms"]]
        first = next((r["arms"][a] for a in arms if r["arms"][a]["ok"]), {})
        if "per_call_ms" in first:
            out += [
                "| Arm | Calls | Per call median ms | min | max | first | Per-step medians ms | Setup ms | Peak RSS MiB |",
                "| --- | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: |",
            ]
            for a in arms:
                v = r["arms"][a]
                if not v["ok"]:
                    out.append(f"| {ARM_NAME[a]} | FAILED: {_cell(v['reason'], 120)} |||||||| ")
                    continue
                pc = v["per_call_ms"]
                ops = ", ".join(f"{k} {ms(x)}" for k, x in v["per_op_median_ms"].items())
                single = ", ".join(f"{k} {ms(x)}" for k, x in v["single_ms"].items()) or "—"
                rss = v.get("daemon_peak_rss_kib") or v.get("helper_peak_rss_kib")
                out.append(
                    f"| {ARM_NAME[a]} | {v['calls']} | **{ms(pc['median'])}** | {ms(pc['min'])} | {ms(pc['max'])} | {ms(pc['first'])} | {ops} | {single} | {'—' if rss is None else f'{rss / 1024:,.1f}'} |"
                )
        else:
            out += ["| Arm | Steps, ms | Peak RSS MiB |", "| --- | --- | ---: |"]
            for a in arms:
                v = r["arms"][a]
                if not v["ok"]:
                    out.append(f"| {ARM_NAME[a]} | FAILED: {_cell(v['reason'], 160)} | |")
                    continue
                steps = "; ".join(f"{k} **{ms(x)}**" for k, x in v["single_ms"].items())
                if "init_s" in v:
                    steps += f" (setup: project init {v['init_s']:.2f} s)"
                rss = v.get("daemon_peak_rss_kib") or v.get("helper_peak_rss_kib")
                out.append(f"| {ARM_NAME[a]} | {steps} | {'—' if rss is None else f'{rss / 1024:,.1f}'} |")
        out.append("")
    out += ["## Commands over the 15 s budget", ""]
    out += [f"- {o}" for o in over] or ["- none"]
    return out


def _cell(text: str, limit: int) -> str:
    """One table cell: whitespace collapsed, pipes escaped, cut to `limit` characters."""
    return " ".join(text.split())[:limit].replace("|", "\\|")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("result", type=Path)
    ap.add_argument("report", type=Path)
    ap.add_argument("--title", required=True)
    ap.add_argument("--notes", type=Path)
    args = ap.parse_args()
    d = json.loads(args.result.read_text())
    body = storage(d) if d["suite"] == "deltabox-storage" else speed(d)
    lines = [f"# {args.title}", "", *body, ""]
    if args.notes:
        lines += [args.notes.read_text().rstrip(), ""]
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
