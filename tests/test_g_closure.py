"""Тесты g_closure.py: замыкание импортов и детект panic-модулей CFSG."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import g_closure as gc  # noqa: E402


def _pkg(tmp_path):
    root = tmp_path / "cfsg"
    (root / "CFSG").mkdir(parents=True)
    (root / "Certificates" / "Kernel").mkdir(parents=True)
    (root / "CFSG" / "Safe.lean").write_text("module\npublic import Mathlib\n", encoding="utf-8")
    (root / "CFSG" / "Top.lean").write_text(
        "module\npublic import CFSG.Safe\nimport Certificates.Kernel.Bad\n", encoding="utf-8")
    (root / "Certificates" / "Kernel" / "Bad.lean").write_text("module\n", encoding="utf-8")
    panic = tmp_path / "panic.txt"
    panic.write_text("Certificates/Kernel/Bad.lean\n", encoding="utf-8")
    ws = tmp_path / "ws"
    (ws / "Submission").mkdir(parents=True)
    (ws / "Submission.lean").write_text("import CFSG.Safe\n", encoding="utf-8")
    return str(root), str(panic), str(ws)


def test_safe_workspace(tmp_path):
    root, panic, ws = _pkg(tmp_path)
    r = gc.analyze(ws, [], root, panic)
    assert r["safe"] is True
    assert r["closure_size"] == 2  # CFSG.Safe + Mathlib (не в графе)
    assert r["targets"] == ["CFSG.Safe"]


def test_unsafe_workspace_and_path(tmp_path):
    root, panic, ws = _pkg(tmp_path)
    (tmp_path / "ws" / "Submission.lean").write_text("import CFSG.Top\n", encoding="utf-8")
    r = gc.analyze(ws, [], root, panic)
    assert r["safe"] is False
    assert r["panic_modules_in_closure"] == ["Certificates.Kernel.Bad"]
    assert r["panic_paths"]["Certificates.Kernel.Bad"][-2:] == ["CFSG.Top", "Certificates.Kernel.Bad"]


def test_missing_workspace_raises(tmp_path):
    root, panic, _ = _pkg(tmp_path)
    try:
        gc.analyze(str(tmp_path / "nope"), [], root, panic)
    except FileNotFoundError:
        pass
    else:
        raise AssertionError("expected FileNotFoundError")
