import difflib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src import variants as v  # noqa: E402


def _prog(t, guard, dev=False):
    paths = v.DEV_PATHS if dev else v.PATHS
    return v.program(paths[t["path"]], v.READS[t["read"]], t["style"], t["location"], guard)


def test_grid_sizes_and_disjoint_dev_slice():
    assert len(list(v.templates())) == 24
    assert len(list(v.templates(dev=True))) == 8
    assert not set(v.PATHS) & set(v.DEV_PATHS)
    assert not set(v.PATHS.values()) & set(v.DEV_PATHS.values())


def test_twins_differ_only_in_the_guard():
    for t in v.templates():
        base = _prog(t, "none").splitlines()
        for g in v.GUARDS:
            if g == "none":
                continue
            changed = [d for d in difflib.ndiff(base, _prog(t, g).splitlines()) if d[:1] in "+-"]
            text = " ".join(changed)
            if g == "basename":
                assert "path.basename(req.url)" in text and "if (" not in text
            else:
                assert v.GUARDS[g] in text
                assert all("fs." in d or "if (" in d or d.strip() in ("+", "-") for d in changed) or t["style"] == "else_block"


def test_programs_bind_loopback_only():
    for t in v.templates():
        for g in v.GUARDS:
            assert "listen(8080, '127.0.0.1')" in _prog(t, g)


def test_write_package_refuses_existing(tmp_path):
    t = next(v.templates(dev=True))
    dest = str(tmp_path / "p")
    v.write_package(dest, t["path"], t["read"], t["style"], t["location"], "none", dev=True)
    try:
        v.write_package(dest, t["path"], t["read"], t["style"], t["location"], "none", dev=True)
        raise AssertionError("overwrote a program")
    except FileExistsError:
        pass
