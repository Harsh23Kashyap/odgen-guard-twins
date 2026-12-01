import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts"))
import run_odgen  # noqa: E402
from prt import integrity  # noqa: E402


def test_missing_seal_is_a_problem(tmp_path):
    assert run_odgen.seal_problems(str(tmp_path)) == ["no seal at results/freeze.json"]


def test_changed_sealed_file_is_a_problem(tmp_path):
    (tmp_path / "PROTOCOL.md").write_text("a")
    integrity.seal(str(tmp_path), ["PROTOCOL.md"])
    assert run_odgen.seal_problems(str(tmp_path)) == []
    (tmp_path / "PROTOCOL.md").write_text("b")
    assert run_odgen.seal_problems(str(tmp_path)) == ["changed: PROTOCOL.md"]


def test_run_one_refuses_existing_work_dir(tmp_path):
    (tmp_path / "work").mkdir()
    with pytest.raises(FileExistsError):
        run_odgen.run_one(str(tmp_path), str(tmp_path / "work"), str(tmp_path / "r.json.gz"), 1, 0)


def test_main_refuses_existing_run_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(run_odgen, "PKG", str(tmp_path))
    (tmp_path / "results" / "dev" / "taken").mkdir(parents=True)
    with pytest.raises(FileExistsError):
        run_odgen.main(["--mode", "dev", "--name", "taken"])


def test_eval_mode_refuses_without_intact_seal(tmp_path, monkeypatch):
    monkeypatch.setattr(run_odgen, "seal_problems", lambda pkg=None: ["changed: PROTOCOL.md"])
    assert run_odgen.main(["--mode", "eval", "--name", "x"]) == 2


def test_detected_in_reads_succ_log(tmp_path):
    assert run_odgen.detected_in(str(tmp_path)) is False
    (tmp_path / "logs").mkdir()
    (tmp_path / "logs" / "succ.log").write_text("path_traversal is detected in /x\n")
    assert run_odgen.detected_in(str(tmp_path)) is True
