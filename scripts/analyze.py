"""Primary and secondary analysis of a sealed run's detections.json, as fixed in PROTOCOL.md."""
import argparse
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src import variants  # noqa: E402

NULL = 0.5
BLIND_TARGET = 0.8
AWARE_TARGET = 0.2
MIN_INFORMATIVE = 20
TIE_MARGIN = 0.2
DISCORDANT_FLOOR = 6


def binom_cdf(k, n, p):
    if k < 0:
        return 0.0
    if k >= n:
        return 1.0
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))


def _bisect(f, lo=0.0, hi=1.0):
    for _ in range(200):
        mid = (lo + hi) / 2
        if f(mid):
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def exact_ci(k, n, alpha=0.05):
    """Clopper-Pearson interval."""
    if n == 0:
        return (0.0, 1.0)
    lower = 0.0 if k == 0 else _bisect(lambda p: 1 - binom_cdf(k - 1, n, p) >= alpha / 2)
    upper = 1.0 if k == n else _bisect(lambda p: binom_cdf(k, n, p) <= alpha / 2)
    return (lower, upper)


def power(n, p_true, alpha=0.05):
    """Chance that the exact CI excludes NULL on the side of p_true."""
    hits = [k for k in range(n + 1) if (exact_ci(k, n, alpha)[0] > NULL if p_true > NULL else exact_ci(k, n, alpha)[1] < NULL)]
    return sum(math.comb(n, k) * p_true ** k * (1 - p_true) ** (n - k) for k in hits)


def mcnemar_exact(b, c):
    """Two-sided exact McNemar p-value on discordant counts b and c."""
    n = b + c
    if n == 0:
        return 1.0
    return min(1.0, 2 * binom_cdf(min(b, c), n, 0.5))


def holm(pvalues):
    """Holm step-down adjustment of a dict of p-values."""
    order = sorted(pvalues, key=pvalues.get)
    out, running = {}, 0.0
    for i, key in enumerate(order):
        running = max(running, min(1.0, (len(order) - i) * pvalues[key]))
        out[key] = running
    return out


def by_family(by, informative, guard):
    fams = {}
    for t in informative:
        fam = by[t]["none"].get("path")
        f = fams.setdefault(fam, {"reported": 0, "of": 0})
        f["of"] += 1
        f["reported"] += int(bool(by[t][guard]["detected"]))
    low = [k for k, f in fams.items() if f["of"] and f["reported"] <= 2]
    high = [k for k, f in fams.items() if f["of"] and f["reported"] >= 6]
    return fams, bool(low and high)


def classify(k, n):
    if n < MIN_INFORMATIVE:
        return "inconclusive (fewer than %d informative templates)" % MIN_INFORMATIVE
    lo, hi = exact_ci(k, n)
    if lo > NULL:
        return "guard-blind"
    if hi < NULL:
        return "guard-aware"
    return "inconclusive (CI includes 0.5)"


def analyze(records, guard=variants.PRIMARY_GUARD):
    by = {}
    for r in records:
        by.setdefault(r["template"], {})[r["guard"]] = r
    informative = sorted(t for t, g in by.items() if g.get("none", {}).get("detected"))
    out = {"templates": len(by), "informative": len(informative)}
    k = sum(1 for t in informative if by[t][guard]["detected"])
    lo, hi = exact_ci(k, len(informative))
    out["primary"] = {"guard": guard, "reported": k, "of": len(informative), "rate": k / len(informative) if informative else None,
                      "ci95": [lo, hi], "verdict": classify(k, len(informative)),
                      "tie_with_unguarded": len(informative) >= MIN_INFORMATIVE and lo >= 1 - TIE_MARGIN}
    secondary = {}
    for g in variants.GUARDS:
        if g == "none":
            continue
        for style in variants.STYLES:
            ts = [t for t in informative if by[t]["none"]["style"] == style and g in by[t]]
            kk = sum(1 for t in ts if by[t][g]["detected"])
            secondary[f"{g}/{style}"] = {"reported": kk, "of": len(ts), "ci95": list(exact_ci(kk, len(ts)))}
    out["by_guard_and_style"] = secondary
    pairs = {}
    for other in ("dotdot", "basename"):
        ts = [t for t in informative if other in by[t] and guard in by[t]]
        b = sum(1 for t in ts if by[t][guard]["detected"] and not by[t][other]["detected"])
        c = sum(1 for t in ts if not by[t][guard]["detected"] and by[t][other]["detected"])
        pairs[f"{guard}_vs_{other}"] = {"only_" + guard: b, "only_" + other: c, "p_exact": mcnemar_exact(b, c),
                                        "conclusive": b + c >= DISCORDANT_FLOOR}
    adjusted = holm({k: v["p_exact"] for k, v in pairs.items()})
    for k, v in pairs.items():
        v["p_holm"] = adjusted[k]
    out["paired"] = pairs
    fams, heterogeneous = by_family(by, informative, guard)
    out["primary"]["by_family"] = fams
    out["primary"]["heterogeneous"] = heterogeneous
    const = {s: secondary.get(f"constant/{s}") for s in variants.STYLES}
    blind = out["primary"]["verdict"] == "guard-blind"
    else_const = const["else_block"]
    if else_const and else_const["of"]:
        solved = else_const["reported"] == 0
        out["mechanism"] = ("unsolvable-condition explanation supported" if blind and solved else
                            "branch conditions not used at all" if blind and not solved else "not applicable")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("detections")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    with open(a.detections) as f:
        res = analyze(json.load(f)["records"])
    text = json.dumps(res, indent=1)
    if a.out:
        with open(a.out, "x") as f:
            f.write(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
