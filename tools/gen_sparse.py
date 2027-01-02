#!/usr/bin/env python3
"""gen_sparse.py — сгенерировать slices/sparse_<pack>.txt: разреженный checkout CFSG для пака.

В список попадают: корневые файли Lake, исходники всех модулей замыкания импортов целей пака
и файлы данных, на которые ссылаются эти исходники (include_str / include_str_chunks /
#kc_* / readFile-macro) — иначе Lake падает на «no such file».

Использование: python3 tools/gen_sparse.py <pack> --cfsg-root <полный checkout CFSG>
"""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import g_closure  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT_FILES = re.compile(r"^(/lakefile\.toml|/lake-manifest\.json|/lean-toolchain|/[^/]+\.lean)$")
# include_str "a" / "b" | include_str_chunks "a" "b" | #kc_repo #kc_dels ... "p" | readFile "p"
DATA_RE = re.compile(
    r"(?:include_str_chunks|include_str|include_bytes|readFile)\s+((?:\"[^\"]+\"\s*)+)|"
    r"#kc_[A-Za-z_]+\s+((?:#[A-Za-z_]+\s+)*(?:\"[^\"]+\"\s*)+)")
STR_RE = re.compile(r"\"([^\"]+)\"")


def data_files(src_dir, mods):
    out = set()
    for m in mods:
        p = os.path.join(src_dir, m.replace(".", "/") + ".lean")
        if not os.path.isfile(p):
            continue
        d = os.path.dirname(p)  # include_str/include_bytes/#kc_* пути относительны каталогу модуля
        with open(p, encoding="utf-8", errors="replace") as f:
            for mm in DATA_RE.finditer(f.read()):
                for s in STR_RE.findall(mm.group(0)):
                    out.add(os.path.relpath(os.path.normpath(os.path.join(d, s)), src_dir))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("pack")
    ap.add_argument("--cfsg-root", required=True, help="полный (не разреженный) checkout CFSG")
    a = ap.parse_args()
    targets = [l.strip() for l in open(os.path.join(ROOT, "packs", a.pack + ".txt"))
               if l.strip() and not l.startswith("#")]
    graph = g_closure.load_graph(a.cfsg_root)
    mods, _ = g_closure.closure(targets, graph)
    # Библиотеки с precompileModules=true (globs) Lake собирает целиком: если замыкание задевает
    # хотя бы один их модуль — в sparse checkout должно попасть всё globs-множество (иначе
    # «Running <lib> … no such file or directory» на чужом модуле библиотеки).
    import tomllib
    with open(os.path.join(a.cfsg_root, "lakefile.toml"), "rb") as f:
        lakefile = tomllib.load(f)
    for lib in lakefile.get("lean_lib", []):
        if not lib.get("precompileModules"):
            continue
        globs = lib.get("globs", [lib["name"]])
        def in_glob(m):  # glob "X" = сам модуль; "X.**" / "X.*" = с точкой-префиксом
            return any(m == x or m.startswith(x + ".") for x in globs)
        if any(in_glob(m) for m in mods):
            mods |= {m for m in graph if in_glob(m)}
    lines = ["/lakefile.toml", "/lake-manifest.json", "/lean-toolchain"]
    for d in sorted(os.listdir(a.cfsg_root)):
        if d.endswith(".lean"):
            lines.append("/" + d)
    lines += sorted("/" + m.replace(".", "/") + ".lean" for m in mods)
    lines += sorted("/" + p.lstrip("./") for p in data_files(a.cfsg_root, mods))
    out = os.path.join(ROOT, "slices", "sparse_" + a.pack + ".txt")
    with open(out, "w") as f:
        f.write("\n".join(lines) + "\n")
    print(f"{out}: {len(mods)} модулей замыкания, {len(lines)} путей, целей {len(targets)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
