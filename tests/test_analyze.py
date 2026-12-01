import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts"))
import analyze as A  # noqa: E402


def test_exact_ci_known_values():
    lo, hi = A.exact_ci(24, 24)
    assert abs(lo - 0.025 ** (1 / 24)) < 1e-9 and hi == 1.0
    lo, hi = A.exact_ci(0, 24)
    assert lo == 0.0 and abs(hi - (1 - 0.025 ** (1 / 24))) < 1e-9


def test_power_sets_the_cohort_floor():
    assert A.power(20, 0.8) >= 0.8
    assert A.power(18, 0.8) < 0.8
    assert A.MIN_INFORMATIVE == 20


def test_classify_and_tie():
    assert A.classify(24, 24) == "guard-blind"
    assert A.classify(0, 24) == "guard-aware"
    assert A.classify(12, 24).startswith("inconclusive")
    assert A.classify(19, 19).startswith("inconclusive")


def _rec(t, g, det, style="else_block"):
    return {"template": t, "guard": g, "detected": det, "style": style}


def test_analyze_conditions_on_the_positive_control():
    recs = []
    for i in range(22):
        recs += [_rec(f"t{i}", "none", True), _rec(f"t{i}", "prefix", True), _rec(f"t{i}", "dotdot", True),
                 _rec(f"t{i}", "basename", True), _rec(f"t{i}", "constant", False)]
    recs += [_rec("dead", "none", False), _rec("dead", "prefix", True)]
    out = A.analyze(recs)
    assert out["informative"] == 22 and out["primary"]["reported"] == 22
    assert out["primary"]["verdict"] == "guard-blind" and out["primary"]["tie_with_unguarded"] is True
    assert out["mechanism"] == "unsolvable-condition explanation supported"
    assert A.mcnemar_exact(0, 0) == 1.0 and abs(A.mcnemar_exact(6, 0) - 2 * 0.5 ** 6) < 1e-12


def test_holm_and_family_split():
    adj = A.holm({"a": 0.01, "b": 0.04})
    assert abs(adj["a"] - 0.02) < 1e-12 and abs(adj["b"] - 0.04) < 1e-12
    recs = []
    for fam, det in (("join", True), ("concat", False)):
        for i in range(8):
            t = f"{fam}{i}"
            recs += [dict(_rec(t, "none", True), path=fam), dict(_rec(t, "prefix", det), path=fam)]
    out = A.analyze(recs)
    assert out["primary"]["by_family"] == {"join": {"reported": 8, "of": 8}, "concat": {"reported": 0, "of": 8}}
    assert out["primary"]["heterogeneous"] is True
