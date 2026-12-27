"""Builds the benchmark indexes from the published reports.

Benchmarks live in batch folders, `<batch>/<benchmark>/`, each named for its
batch (fs-basic, fs-storage, …): any top-level folder with a README.md except
the ones in `NOT_SETS`. A batch's README.md starts with `# <batch>` (its folder
name), then `> run order: <n>`, then one line saying what it covers, and may
name its spec as `Spec: [<label>](<url>)`. The contents table lists batches by
run order. Each benchmark's README.md starts with

    # <name> — <what it measures>
    > group: <workspace|storage|file-calls> · measures: <speed|storage>

Reports are `result/<date>/<benchmark>/<full-layerfs-sha>/report.md`, or
`…/<full-layerfs-sha>/<campaign>/report.md` when one build has several
campaigns; a report's outcome is its first bold sentence. This script rewrites the
generated blocks only:

- root README.md, between `<!-- index:begin -->` and `<!-- index:end -->`:
  the table of contents, then one table per batch, each benchmark with
  its latest run;
- each benchmark README.md, between `<!-- runs:begin -->` and
  `<!-- runs:end -->`: every run, newest first.

Runs of one date are ordered by the commit that added their report (a
report not committed yet is newest); without git they keep path order.

A report whose outcome starts with "Superseded" is listed but never latest.

    python3 tools/readme_index.py          # rewrite the blocks
    python3 tools/readme_index.py --check  # exit 1 if any is stale
"""

import argparse
import re
import subprocess
import sys
from pathlib import Path

GROUPS = ("workspace", "storage", "file-calls")
SET_TITLE = re.compile(r"^# (\S+)$")
RUN_ORDER = re.compile(r"^> run order: (\d+)$")
SPEC = re.compile(r"Spec: (\[[^\]]+\]\([^)]+\))")
NOT_SETS = {"shared", "result", "tools", "image"}
MEASURES = ("speed", "storage")
HEADER = re.compile(r"^> group: (\S+) · measures: (.+)$")
TITLE = re.compile(r"^# (\S+) — (.+)$")
BOLD = re.compile(r"\*\*(.+?)\*\*", re.S)
LINK = re.compile(r"\[([^\]]+)\]\([^)]*\)")


class IndexProblem(Exception):
    pass


def benchmarks(root):
    """`{name: {batch, group, measures, checks}}` from each benchmark README."""
    found = {}
    for readme in sorted(r for s in set_folders(root) for r in s.glob("*/README.md")):
        name = readme.parent.name
        lines = readme.read_text(encoding="utf-8").splitlines()
        title = TITLE.match(lines[0]) if lines else None
        header = next((HEADER.match(line) for line in lines[1:4] if HEADER.match(line)), None)
        if not title or not header or title.group(1) != name:
            raise IndexProblem(f"{readme}: needs '# {name} — …' then '> group: … · measures: …'")
        group, measures = header.group(1), [m.strip() for m in header.group(2).split(",")]
        if group not in GROUPS:
            raise IndexProblem(f"{readme}: group {group!r} is not one of {', '.join(GROUPS)}")
        if name in found:
            raise IndexProblem(f"{readme}: {name} is also in {found[name]['readme']}; benchmark names are unique")
        unknown = [m for m in measures if m not in MEASURES]
        if unknown or not measures:
            raise IndexProblem(f"{readme}: measures {unknown or measures} not in {', '.join(MEASURES)}")
        batch = readme.parent.parent.name
        found[name] = {"batch": batch, "group": group, "path": f"{batch}/{name}", "measures": measures, "checks": title.group(2), "readme": readme}
    return found


def outcome(report):
    """The report's first bold sentence, links reduced to their text.

    A runner's bare verdict ("Diagnostic terminal: …") keeps the rest of its
    paragraph (row counts, execution outcomes, cleanup), so an INCOMPLETE
    cleanup is not read as failed rows.
    """
    text = report.read_text(encoding="utf-8")
    match = BOLD.search(text)
    if not match:
        raise IndexProblem(f"{report}: no bold outcome sentence")
    found = match.group(1)
    if found.startswith("Diagnostic terminal:"):
        rest = text[match.end():].split("\n\n", 1)[0].replace("**", "")
        found = f"{found} {rest}"
    return LINK.sub(r"\1", " ".join(found.split())).rstrip(".")


def added(root):
    """`{path: unix time}` of the commit that first added each report; empty without git."""
    try:
        log = subprocess.run(
            ["git", "-C", str(root), "log", "--diff-filter=A", "--format=@%ct", "--name-only", "--", "result"],
            capture_output=True, text=True, timeout=60, check=True,
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return {}
    times, when = {}, 0
    for line in log.splitlines():
        if line.startswith("@"):
            when = int(line[1:])
        elif line.strip():
            times[line.strip()] = when  # newest first, so the last one seen is the first add
    return times


def runs(root):
    """`{benchmark: [run, …]}` newest first; a run is `{date, sha, campaign, outcome, path}`."""
    found, times = {}, added(root)
    reports = sorted([*root.glob("result/*/*/*/report.md"), *root.glob("result/*/*/*/*/report.md")])
    for report in reports:
        path = report.relative_to(root)
        date, name, sha = path.parts[1:4]
        campaign = path.parts[4] if len(path.parts) == 6 else None
        found.setdefault(name, []).append({
            "date": date, "sha": sha, "campaign": campaign, "outcome": outcome(report), "path": path.as_posix(),
            "added": times.get(path.as_posix(), float("inf")) if times else 0,
        })
    for items in found.values():
        items.sort(key=lambda r: (r["date"], not r["outcome"].startswith("Superseded"), r["added"]), reverse=True)
    return found


def commit(run, width):
    label = f"`{run['sha'][:width]}`"
    return f"{label} ({run['campaign']})" if run["campaign"] else label


def latest(items):
    current = [r for r in items if not r["outcome"].startswith("Superseded")]
    return current[0] if current else None


def set_folders(root):
    """Top-level folders holding benchmarks: each has a README.md."""
    return sorted(
        d for d in root.iterdir()
        if d.is_dir() and not d.name.startswith(".") and d.name not in NOT_SETS and (d / "README.md").is_file()
    )


def batches(root):
    """`[{folder, order, about, spec}]` from each batch folder's README, by run order then name."""
    found = []
    for folder in set_folders(root):
        readme = folder / "README.md"
        text = readme.read_text(encoding="utf-8")
        lines = [line for line in text.splitlines() if line.strip()]
        title = SET_TITLE.match(lines[0]) if lines else None
        order = RUN_ORDER.match(lines[1]) if len(lines) > 1 else None
        if not title or title.group(1) != folder.name or not order or len(lines) < 3:
            raise IndexProblem(f"{readme}: needs '# {folder.name}', '> run order: <n>', then one line saying what it covers")
        spec = SPEC.search(text)
        found.append({"folder": folder.name, "order": int(order.group(1)), "about": lines[2], "spec": spec.group(1) if spec else "—"})
    return sorted(found, key=lambda b: (b["order"], b["folder"]))


def anchor(heading):
    """GitHub's anchor for a `## heading`: lower case, punctuation dropped, spaces to hyphens."""
    return re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-")


def root_block(found, all_runs, batch_list):
    toc = ["| Order | Batch | What it covers | Spec | Suites |", "| --- | --- | --- | --- | --- |"]
    tables = []
    for batch in batch_list:
        folder = batch["folder"]
        names = [n for n, b in found.items() if b["batch"] == folder]
        suites = ", ".join(f"[{n}]({found[n]['path']}/)" for n in names) or "—"
        toc.append(f"| {batch['order']} | [{folder}](#{anchor(folder)}) | {batch['about']} | {batch['spec']} | {suites} |")
        if not names:
            continue
        tables += [f"## {folder}", "", f"[{folder}/]({folder}/) · spec {batch['spec']}", "",
                   "| Benchmark | Group | Measures | What it measures | Latest run |", "| --- | --- | --- | --- | --- |"]
        for name in names:
            b, last = found[name], latest(all_runs.get(name, []))
            run = f"{last['date']} · {commit(last, 8)} · {last['outcome']} · [report]({last['path']})" if last else "none yet"
            tables.append(f"| [{name}]({b['path']}/) | {b['group']} | {', '.join(b['measures'])} | {b['checks']} | {run} |")
        tables.append("")
    return "\n".join(["## Contents", "", *toc, "", *tables]).rstrip("\n")


def runs_block(items):
    if not items:
        return "No published runs yet."
    out = ["| Date | LayerFS commit | Outcome | Report |", "| --- | --- | --- | --- |"]
    for r in items:
        out.append(f"| {r['date']} | {commit(r, 10)} | {r['outcome']} | [report](../../{r['path']}) |")
    return "\n".join(out)


def replace(path, tag, body):
    """`path`'s text with its `tag` block replaced by `body`."""
    text = path.read_text(encoding="utf-8")
    begin, end = f"<!-- {tag}:begin -->", f"<!-- {tag}:end -->"
    if text.count(begin) != 1 or text.count(end) != 1:
        raise IndexProblem(f"{path}: needs exactly one {begin} … {end} block")
    head, rest = text.split(begin)
    _, tail = rest.split(end)
    return f"{head}{begin}\n{body}\n{end}{tail}"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="report stale blocks, write nothing")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args(argv)
    try:
        found, all_runs = benchmarks(args.root), runs(args.root)
        orphans = sorted(set(all_runs) - set(found))
        if orphans:
            raise IndexProblem(f"reports for benchmarks with no README header: {', '.join(orphans)}")
        targets = [(args.root / "README.md", replace(args.root / "README.md", "index", root_block(found, all_runs, batches(args.root))))]
        targets += [(b["readme"], replace(b["readme"], "runs", runs_block(all_runs.get(n, [])))) for n, b in found.items()]
    except IndexProblem as error:
        print(f"readme_index: {error}", file=sys.stderr)
        return 2
    stale = [path for path, text in targets if path.read_text(encoding="utf-8") != text]
    if args.check:
        for path in stale:
            print(f"stale: {path.relative_to(args.root)}")
        return 1 if stale else 0
    for path, text in targets:
        if path in stale:
            path.write_text(text, encoding="utf-8", newline="\n")
    print(f"readme_index: {len(stale)} file(s) updated")
    return 0


if __name__ == "__main__":
    sys.exit(main())
