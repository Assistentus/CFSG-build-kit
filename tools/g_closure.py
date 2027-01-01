#!/usr/bin/env python3
"""g_closure.py — замыкание импортов порта по библиотекам и проверка на panic-модули CFSG.

Механика сервера lean-eval (evaluate_submission._restore_dependency_caches →
fetch_dependency_caches.py): цель восстановления = ВСЕ модули библиотек
(CFSG, CFSGWithCertificates, Certificates, Comparator, TauCeti, Stacks), которые
напрямую импортируются любым .lean-файлом воркспейса; lake --no-build build
собирает их транзитивные зависимости. Если в замыкании есть модуль из списка
18 panic-модулей v4.36.0 — restore падает ещё до элаборации Submission.

Что делает:
  1) парсит import-заголовки .lean-файлов воркспейса (без .lake);
  2) строит граф импортов по исходникам пакетов (по умолчанию cfsg-build);
  3) считает транзитивное замыкание от библиотечных импортов воркспейса;
  4) пересекает с panic-листом и печатает кратчайшие цепочки target → panic.

CLI:
  python3 -I scripts/graph/g_closure.py --ws <workspace> [--cfsg /mnt/data/q-reloc/cfsg-build]
      [--panic tmp/issue/panic_modules.txt] [--json]
  python3 -I scripts/graph/g_closure.py --modules CFSG.Permutation.FiveTransitive ...
"""
from __future__ import annotations
import argparse, json, os, re, sys
from collections import deque

LIB_ROOTS = ("CFSG", "CFSGWithCertificates", "Certificates", "Comparator", "TauCeti", "Stacks")
IMP_RE = re.compile(r"^\s*(?:(?:public|private|meta)\s+)*import\s+(?:all\s+)?([A-Za-z0-9_.']+)")
CFSG_DEFAULT = "/mnt/data/q-reloc/cfsg-build"
PANIC_DEFAULT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                             "slices", "restore_failed_modules.txt")


def load_panic(path: str) -> set[str]:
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
                        elif line.startswith(("theorem", "lemma", "def", "namespace", "end ", "section")) and deps:
                            # заголовки импортов идут в начале файла; для скорости режем на первом объявлении
                            pass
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
    """BFS от targets; parent — для восстановления кратчайшей цепочки до panic."""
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


def analyze(ws: str | None, targets: list[str], cfsg_root: str, panic_path: str,
            graph: dict | None = None) -> dict:
    if ws and not os.path.isdir(ws):
        raise FileNotFoundError(f"workspace not found: {ws}")
    if not ws and not targets:
        raise ValueError("нужен workspace или список modules")
    panic = load_panic(panic_path)
    if graph is None:
        graph = load_graph(cfsg_root)
    ws_files = {}
    if ws:
        t2, ws_files = workspace_imports(ws)
        for t in t2:
            if t not in targets:
                targets = targets + [t]
    seen, parent = closure(targets, graph)
    hits = sorted(seen & panic)
    # модули из panic, которых нет в дереве исходников (нет файла) — тоже сигнал
    missing = sorted(t for t in targets if t not in graph and not t.startswith("TauCeti"))
    return {
        "workspace": ws,
        "targets": targets,
        "targets_missing_source": missing,
        "closure_size": len(seen),
        "panic_modules_in_closure": hits,
        "panic_paths": {h: parent.get(h) for h in hits},
        "safe": not hits,
        "ws_files": len(ws_files),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ws")
    ap.add_argument("--modules", nargs="*", default=[])
    ap.add_argument("--cfsg", default=CFSG_DEFAULT)
    ap.add_argument("--panic", default=PANIC_DEFAULT)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if not a.ws and not a.modules:
        ap.error("нужен --ws или --modules")
    r = analyze(a.ws, list(a.modules), a.cfsg, a.panic)
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=1))
    else:
        print(f"ws={r['workspace']} files={r['ws_files']} targets={len(r['targets'])} "
              f"closure={r['closure_size']} safe={r['safe']} panic={len(r['panic_modules_in_closure'])}")
        for t in r["targets"]:
            print("  target:", t)
        for h in r["panic_modules_in_closure"]:
            p = r["panic_paths"].get(h) or []
            print("  PANIC:", h, "<= " + " -> ".join(p[:4]) + (" -> ... -> " + p[-1] if len(p) > 4 else ""))
    return 0 if r["safe"] else 1


if __name__ == "__main__":
    sys.exit(main())
