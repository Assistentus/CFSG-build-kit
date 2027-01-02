"""gen_sparse.py: sparse-checkout list for a pack (closure + data files + precompiled libs)."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import gen_sparse  # noqa: E402


def _cfsg(tmp_path):
    root = tmp_path / "cfsg"
    (root / "CFSG" / "A").mkdir(parents=True)
    (root / "CFSG" / "Data").mkdir(parents=True)
    (root / "Certificates" / "Data" / "Native").mkdir(parents=True)
    (root / "lakefile.toml").write_text(
        'name = "cfsg"\n\n[[lean_lib]]\nname = "Certificates.Data.Native"\n'
        'globs = ["Certificates.Data.Native", "Certificates.Data.Native.X"]\nprecompileModules = true\n',
        encoding="utf-8")
    (root / "CFSG.lean").write_text("import CFSG.A.Top\n", encoding="utf-8")
    (root / "CFSG" / "A" / "Top.lean").write_text(
        'module\nimport CFSG.Data.Tab\nimport Certificates.Data.Native.Y\n#load_decls "CFSG/A/top.txt"\n'
        '#kc_repo #kc_items_root CFSG.KBData.T "CFSG/A/root.items" 2 7\n', encoding="utf-8")
    (root / "CFSG" / "A" / "top.txt").write_text("x\n", encoding="utf-8")
    (root / "CFSG" / "Data" / "Tab.lean").write_text(
        'def s : String := include_str "t.txt"\ndef b : ByteArray := include_bytes "t.bin"\n', encoding="utf-8")
    (root / "CFSG" / "Data" / "t.txt").write_text("x\n", encoding="utf-8")
    (root / "CFSG" / "Data" / "t.bin").write_text("x\n", encoding="utf-8")
    (root / "Certificates" / "Data" / "Native" / "Y.lean").write_text(
        'def s : String := include_str "y.txt"\n', encoding="utf-8")   # вне замыкания, но в precompile-библиотеке
    (root / "Certificates" / "Data" / "Native" / "y.txt").write_text("x\n", encoding="utf-8")
    return root


def _run(tmp_path, root):
    packs = tmp_path / "packs"
    packs.mkdir()
    (packs / "t.txt").write_text("# c\nCFSG.A.Top\n\n", encoding="utf-8")
    slices = tmp_path / "slices"
    slices.mkdir()
    nmods, npaths = gen_sparse.generate("t", str(root), root=str(tmp_path))
    assert (nmods, npaths) == (3, 12)  # closure 2 + 1 module of the precompiled lib
    return (slices / "sparse_t.txt").read_text().splitlines()


def test_sparse_list_contents(tmp_path):
    lines = _run(tmp_path, _cfsg(tmp_path))
    assert lines[0] == "/lakefile.toml"
    for p in ("/CFSG.lean", "/CFSG/A/Top.lean", "/CFSG/Data/Tab.lean", "/CFSG/A/top.txt", "/CFSG/A/root.items",
              "/CFSG/Data/t.txt", "/CFSG/Data/t.bin",
              "/Certificates/Data/Native/Y.lean", "/Certificates/Data/Native/y.txt"):
        assert p in lines, p
    assert lines.count("/lakefile.toml") == 1 and len(lines) == len(set(lines))


def test_repo_packs_have_slices():
    """Каждый packs/<p>.txt: цели — валидные имена модулей, есть slices/sparse_<p>.txt, и все цели
    из замыкания (по списку) присутствуют в нём как исходники."""
    for pack in sorted(os.listdir(os.path.join(ROOT, "packs"))):
        name = pack[:-4]
        targets = [l.strip() for l in open(os.path.join(ROOT, "packs", pack), encoding="utf-8")
                   if l.strip() and not l.startswith("#")]
        assert targets, name
        assert all(t and " " not in t for t in targets), name
        sparse = os.path.join(ROOT, "slices", f"sparse_{name}.txt")
        assert os.path.isfile(sparse), f"no sparse list for pack {name}"
        have = set(open(sparse, encoding="utf-8").read().split())
        missing = [t for t in targets if "/" + t.replace(".", "/") + ".lean" not in have]
        assert not missing, f"{name}: {missing[:3]}"
