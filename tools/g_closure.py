#!/usr/bin/env python3
from __future__ import annotations
"""g_closure.py — import closure of a workspace and a check against modules that cannot be restored.

Mirrors what the lean-eval evaluation server restores
(`evaluate_submission._restore_dependency_caches` -> `fetch_dependency_caches.py`): the targets are
ALL library modules (`CFSG`, `CFSGWithCertificates`, `Certificates`, `Comparator`, `TauCeti`,
`Stacks`) directly imported by any `.lean` file of the workspace; `lake --no-build build` then
restores their transitive dependencies. If the closure contains a module from the blocker list,
the restore fails before `Submission` is even elaborated.

Two different lists live in `slices/` (do not confuse them):
  * `restore_failed_modules.txt` — 201 modules the published CFSG cache b78a4e29 does not restore
    (input hash missing from the mapping). Default blocker list.
  * `panic_modules.txt` — 18 modules that only print non-fatal compiler `PANIC` lines when built
    from source; informational, pass it explicitly with `--blockers` if you need it.

Usage:
  python3 tools/g_closure.py --ws <workspace> --cfsg <cfsg-checkout> [--blockers <list>] [--json]
  python3 tools/g_closure.py --modules CFSG.Permutation.FiveTransitive --cfsg <cfsg-checkout>
"""
import argparse, json, os, re, sys
from collections import deque

LIB_ROOTS = ("CFSG", "CFSGWithCertificates", "Certificates", "Comparator", "TauCeti", "Stacks")
IMP_RE = re.compile(r"^\s*(?:(?:public|private|meta)\s+)*import\s+(?:all\s+)?([A-Za-z0-9_.']+)")
BLOCKERS_DEFAULT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                              "slices", "restore_failed_modules.txt")


def load_blockers(path: str) -> set[str]:
    """One module per line (dotted name or `path/to.lean`); `#` starts a comment."""
    out = set()
    for ln in open(path, encoding="utf-8"):
        ln = ln.strip()
        if ln and not ln.startswith("#"):
            out.add(ln.removesuffix(".lean").replace("/", "."))
    return out


def load_graph(root: str) -> dict[str, set[str]]:
    """Граф импортов по исходникам пакета: module -> set(imported modules)."""
    mods: dict[str, set[str]] = {}
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in (".lake", ".git")]
        for f in fns:
            if not f.endswith(".lean"):
                continue
            p = os.path.join(dp, f)
            mod = os.path.relpath(p, root)[:-5].replace("/", ".")
            deps: set[str] = set()
            try:
                with open(p, encoding="utf-8", errors="ignore") as fh:
                    for line in fh:
                        m = IMP_RE.match(line)
                        if m:
                            deps.add(m.group(1))
            except OSError:
                pass
            mods[mod] = deps
    return mods


def workspace_imports(ws: str) -> tuple[list[str], dict[str, list[str]]]:
    """Возвращает (библиотечные цели, все импорты по файлам)."""
    targets: list[str] = []
    per_file: dict[str, list[str]] = {}
    for dp, dns, fns in os.walk(ws):
        dns[:] = [d for d in dns if d not in (".lake", ".git")]
        for f in sorted(fns):
            if not f.endswith(".lean"):
                continue
            p = os.path.join(dp, f)
            rel = os.path.relpath(p, ws)
            mod = rel[:-5].replace("/", ".")
            imps: list[str] = []
            try:
                with open(p, encoding="utf-8", errors="ignore") as fh:
                    for line in fh:
                        m = IMP_RE.match(line)
                        if m:
                            imps.append(m.group(1))
            except OSError:
                continue
            per_file[mod] = imps
            for im in imps:
                if any(im == r or im.startswith(r + ".") for r in LIB_ROOTS):
                    if im not in targets:
                        targets.append(im)
    return targets, per_file


def closure(targets: list[str], graph: dict[str, set[str]]) -> tuple[set[str], dict[str, list[str]]]:
    """BFS from targets; parent maps a module to a shortest path from a target."""
    seen: set[str] = set()
    parent: dict[str, list[str]] = {}
    q = deque()
    for t in targets:
        if t not in seen:
            seen.add(t); q.append(t); parent[t] = [t]
    while q:
        x = q.popleft()
        for d in graph.get(x, ()):
            if d not in seen:
                seen.add(d)
                parent[d] = parent[x] + [d]
                q.append(d)
    return seen, parent


def analyze(ws: str | None, targets: list[str], cfsg_root: str, blockers_path: str,
            graph: dict | None = None) -> dict:
    if ws and not os.path.isdir(ws):
        raise FileNotFoundError(f"workspace not found: {ws}")
    if not ws and not targets:
        raise ValueError("need a workspace or a module list")
    if graph is None and not os.path.isdir(cfsg_root):
        raise FileNotFoundError(f"CFSG sources not found: {cfsg_root}")
    blockers = load_blockers(blockers_path)
    if graph is None:
        graph = load_graph(cfsg_root)
    ws_files = {}
    if ws:
        t2, ws_files = workspace_imports(ws)
        for t in t2:
            if t not in targets:
                targets = targets + [t]
    seen, parent = closure(targets, graph)
    hits = sorted(seen & blockers)
    # targets without a source file are a signal too
    missing = sorted(t for t in targets if t not in graph and not t.startswith("TauCeti"))
    return {
        "workspace": ws,
        "targets": targets,
        "targets_missing_source": missing,
        "closure_size": len(seen),
        "blockers_in_closure": hits,
        "blocker_paths": {h: parent.get(h) for h in hits},
        "safe": not hits,
        "ws_files": len(ws_files),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ws", help="workspace directory (all .lean files are scanned)")
    ap.add_argument("--modules", nargs="*", default=[], help="library modules to start the closure from")
    ap.add_argument("--cfsg", required=True, help="path to a CFSG source checkout")
    ap.add_argument("--blockers", default=BLOCKERS_DEFAULT,
                    help="list of modules that must not appear in the closure (default: restore_failed)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if not a.ws and not a.modules:
        ap.error("need --ws or --modules")
    r = analyze(a.ws, list(a.modules), a.cfsg, a.blockers)
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=1))
    else:
        print(f"ws={r['workspace']} files={r['ws_files']} targets={len(r['targets'])} "
              f"closure={r['closure_size']} safe={r['safe']} blockers={len(r['blockers_in_closure'])}")
        for t in r["targets"]:
            print("  target:", t)
        for h in r["blockers_in_closure"]:
            p = r["blocker_paths"].get(h) or []
            print("  BLOCKED:", h, "<= " + " -> ".join(p[:4]) + (" -> ... -> " + p[-1] if len(p) > 4 else ""))
    return 0 if r["safe"] else 1


if __name__ == "__main__":
    sys.exit(main())
