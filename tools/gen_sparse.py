#!/usr/bin/env python3
"""gen_sparse.py — generate slices/sparse_<pack>.txt: the sparse CFSG checkout for a pack.

The list contains: Lake root files, sources of every module in the import closure of the pack
(targets, plus every `precompileModules` library they touch — Lake builds those as a whole), and
the data files those sources refer to (`include_str`, `include_str_chunks`, `include_bytes`,
`readFile` — relative to the module; `#kc_*` and `#load_decls` — relative to the package root, i.e. cwd) — otherwise Lake fails with "no such file".

Usage: python3 tools/gen_sparse.py <pack> --cfsg-root <full CFSG checkout>
"""
import argparse
import os
import re
import sys
import tomllib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import g_closure  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_RE = re.compile(   # paths relative to the module's directory
    r"(?:include_str_chunks|include_str|include_bytes|readFile)\s+((?:\"[^\"]+\"\s*)+)")
ROOT_RE = re.compile(   # paths relative to the package root (= process cwd): `#load_decls` and any `#kc_*` line
    r"^\s*(?:#load_decls|#kc_[A-Za-z0-9_]+)\b[^\"]*?((?:\"[^\"]+\"\s*)+)", re.M)
STR_RE = re.compile(r"\"([^\"]+)\"")


def data_files(src_dir: str, mods) -> set[str]:
    """Non-Lean files referenced from the sources of `mods` (repo-relative paths)."""
    out = set()
    for m in sorted(mods):
        p = os.path.join(src_dir, m.replace(".", "/") + ".lean")
        if not os.path.isfile(p):
            continue
        d = os.path.dirname(p)  # data paths are relative to the module's directory
        with open(p, encoding="utf-8", errors="replace") as f:
            text = f.read()
            for mm in DATA_RE.finditer(text):
                for s in STR_RE.findall(mm.group(0)):
                    out.add(os.path.relpath(os.path.normpath(os.path.join(d, s)), src_dir))
            for mm in ROOT_RE.finditer(text):
                for q in STR_RE.findall(mm.group(1)):
                    out.add(os.path.normpath(q))
    return out


def expand_precompiled(mods: set, graph: dict, cfsg_root: str) -> set:
    """Libraries with precompileModules=true are built as a whole: add all their modules."""
    with open(os.path.join(cfsg_root, "lakefile.toml"), "rb") as f:
        lakefile = tomllib.load(f)
    mods = set(mods)
    for lib in lakefile.get("lean_lib", []):
        if not lib.get("precompileModules"):
            continue
        globs = lib.get("globs", [lib["name"]])

        def in_glob(m):  # glob "X" = the module itself; "X.**" / "X.*" = with a dot prefix
            return any(m == x or m.startswith(x + ".") for x in globs)

        if any(in_glob(m) for m in mods):
            mods |= {m for m in graph if in_glob(m)}
    return mods


def generate(pack: str, cfsg_root: str, root: str = ROOT) -> tuple[int, int]:
    """Writes <root>/slices/sparse_<pack>.txt; returns (closure size, number of paths)."""
    targets = [l.strip() for l in open(os.path.join(root, "packs", pack + ".txt"))
               if l.strip() and not l.startswith("#")]
    graph = g_closure.load_graph(cfsg_root)
    mods, _ = g_closure.closure(targets, graph)
    mods = expand_precompiled(mods, graph, cfsg_root)
    lines = ["/lakefile.toml", "/lake-manifest.json", "/lean-toolchain"]
    for d in sorted(os.listdir(cfsg_root)):
        if d.endswith(".lean"):
            lines.append("/" + d)
    lines += sorted("/" + m.replace(".", "/") + ".lean" for m in mods)
    lines += sorted("/" + p for p in data_files(cfsg_root, mods))
    out = os.path.join(root, "slices", "sparse_" + pack + ".txt")
    with open(out, "w") as f:
        f.write("\n".join(lines) + "\n")
    return len(mods), len(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pack", help="pack name: targets are read from packs/<pack>.txt")
    ap.add_argument("--cfsg-root", required=True, help="full (non-sparse) checkout of CFSG")
    a = ap.parse_args()
    nmods, npaths = generate(a.pack, a.cfsg_root)
    print(f"slices/sparse_{a.pack}.txt: {nmods} modules in closure, {npaths} paths")
    return 0


if __name__ == "__main__":
    sys.exit(main())
