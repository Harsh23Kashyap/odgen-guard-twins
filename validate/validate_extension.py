"""Separate validator for the guard-sensitivity runs, written from PROTOCOL.md and the raw run outputs only.

It does not import the runner, the analysis script or the program generator. Detections are recomputed from
each program's logs/succ.log and its gzip receipt; every count in analysis.json and extension-run.json is
recomputed from the records; planted corruptions of in-memory copies must each be rejected.

    python3 validate/validate_extension.py                  # writes results/extension-validation.json
    python3 validate/validate_extension.py --rerun          # writes results/rerun.json
"""
import argparse
import copy
import gzip
import hashlib
import itertools
import json
import math
import os
import sys

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUNS = os.path.join(PKG, "results", "runs")

# Cohort rule and guard texts as written in PROTOCOL.md (Data, Evaluation cohort).
FAMILY_EXPR = {"join": "path.join(root, req.url)", "concat": "root + req.url",
               "joinslash": "path.join(root, '/', req.url)"}
READ_TEXT = {"readfile": "res.write(data)", "stream": ".pipe(res)"}
STYLES = ["early_return", "else_block"]
LOCATIONS = ["inline", "helper"]
GUARD_COND = {"prefix": "file.indexOf(root + path.sep) !== 0", "dotdot": "req.url.indexOf('..') !== -1",
              "constant": "true"}
GUARDS = ["none", "prefix", "dotdot", "basename", "constant"]
DEV_EXPR = "'./public' + req.url"
DETECT_MARK = "is detected in"
ODGEN_FLAGS = ["-t", "path_traversal", "-maq"]
ENTRY_TIMEOUT = 120
NULL, TARGET, MIN_INFORMATIVE, TIE_MARGIN, DISCORDANT_FLOOR, MAX_ERRORS = 0.5, 0.8, 20, 0.2, 6, 2


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_path(p):
    with open(p, "rb") as f:
        return sha256_bytes(f.read())


def expected_programs():
    out = {}
    for fam, read, style, loc in itertools.product(FAMILY_EXPR, READ_TEXT, STYLES, LOCATIONS):
        tid = f"{fam}-{read}-{style}-{loc}"
        for g in GUARDS:
            out[f"{tid}__{g}"] = {"template": tid, "path": fam, "read": read, "style": style, "location": loc,
                                  "guard": g}
    return out


def load_run(name):
    d = os.path.join(RUNS, name)
    with open(os.path.join(d, "detections.json")) as f:
        det = json.load(f)
    with open(os.path.join(d, "progress.jsonl")) as f:
        progress = [json.loads(line) for line in f if line.strip()]
    with open(os.path.join(d, "analysis.json")) as f:
        analysis = json.load(f)
    receipts, succ, progs = {}, {}, {}
    for fn in sorted(os.listdir(os.path.join(d, "receipts"))):
        with gzip.open(os.path.join(d, "receipts", fn)) as f:
            receipts[fn[: -len(".json.gz")]] = json.loads(f.read())
    for pid in sorted(os.listdir(os.path.join(d, "work"))):
        p = os.path.join(d, "work", pid, "logs", "succ.log")
        succ[pid] = open(p, encoding="utf-8", errors="replace").read() if os.path.exists(p) else None
    for pid in sorted(os.listdir(os.path.join(d, "progs"))):
        progs[pid] = {n: open(os.path.join(d, "progs", pid, n), "rb").read()
                      for n in ("index.js", "package.json") if os.path.exists(os.path.join(d, "progs", pid, n))}
    return {"name": name, "dir": d, "det": det, "progress": progress, "analysis": analysis,
            "receipts": receipts, "succ": succ, "progs": progs}


# Statistics, implemented here from their definitions.

def binom_pmf(i, n, p):
    return math.comb(n, i) * p ** i * (1 - p) ** (n - i)


def upper_tail(k, n, p):
    return sum(binom_pmf(i, n, p) for i in range(k, n + 1))


def lower_tail(k, n, p):
    return sum(binom_pmf(i, n, p) for i in range(0, k + 1))


def root(f, lo, hi, iters=100):
    """f is increasing on [lo, hi]; returns the point where it crosses zero."""
    for _ in range(iters):
        mid = (lo + hi) / 2
        if f(mid) < 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def clopper_pearson(k, n, alpha=0.05):
    if n == 0:
        return (0.0, 1.0)
    lo = 0.0 if k == 0 else (alpha / 2) ** (1 / n) if k == n else root(lambda p: upper_tail(k, n, p) - alpha / 2, 0, 1)
    hi = 1.0 if k == n else (1 - (alpha / 2) ** (1 / n)) if k == 0 else root(lambda p: alpha / 2 - lower_tail(k, n, p), 0, 1)
    return (lo, hi)


def mcnemar_p(b, c):
    n = b + c
    return 1.0 if n == 0 else min(1.0, 2 * lower_tail(min(b, c), n, 0.5))


def holm(ps):
    keys = sorted(ps, key=lambda k: ps[k])
    out, run = {}, 0.0
    for i, k in enumerate(keys):
        run = max(run, min(1.0, (len(keys) - i) * ps[k]))
        out[k] = run
    return out


def recompute(records):
    by = {}
    for r in records:
        by.setdefault(r["template"], {})[r["guard"]] = bool(r["detected"])
    meta = {r["template"]: r for r in records if r["guard"] == "none"}
    informative = sorted(t for t in by if by[t].get("none"))
    n = len(informative)
    k = sum(by[t]["prefix"] for t in informative)
    lo, hi = clopper_pearson(k, n)
    verdict = ("inconclusive (fewer than 20 informative templates)" if n < MIN_INFORMATIVE else
               "guard-blind" if lo > NULL else "guard-aware" if hi < NULL else "inconclusive (CI includes 0.5)")
    fam = {}
    for t in informative:
        f = fam.setdefault(meta[t]["path"], {"reported": 0, "of": 0})
        f["of"] += 1
        f["reported"] += int(by[t]["prefix"])
    hetero = any(v["reported"] <= 2 for v in fam.values()) and any(v["reported"] >= 6 for v in fam.values())
    styles = {}
    for g in GUARDS[1:]:
        for s in STYLES:
            ts = [t for t in informative if meta[t]["style"] == s]
            kk = sum(by[t][g] for t in ts)
            styles[f"{g}/{s}"] = {"reported": kk, "of": len(ts), "ci95": list(clopper_pearson(kk, len(ts)))}
    paired = {}
    for other in ("dotdot", "basename"):
        b = sum(1 for t in informative if by[t]["prefix"] and not by[t][other])
        c = sum(1 for t in informative if by[t][other] and not by[t]["prefix"])
        paired[f"prefix_vs_{other}"] = {"only_prefix": b, "only_" + other: c, "p_exact": mcnemar_p(b, c),
                                        "conclusive": b + c >= DISCORDANT_FLOOR}
    for key, p in holm({k2: v["p_exact"] for k2, v in paired.items()}).items():
        paired[key]["p_holm"] = p
    const_else = styles["constant/else_block"]
    blind = verdict == "guard-blind"
    mechanism = ("unsolvable-condition explanation supported" if blind and const_else["reported"] == 0 else
                 "branch conditions not used at all" if blind else "not applicable")
    outcome = ("A" if blind and const_else["reported"] == 0 else "C" if blind else
               "B" if verdict == "guard-aware" else "inconclusive")
    return {"templates": len(by), "informative": n,
            "primary": {"guard": "prefix", "reported": k, "of": n, "rate": k / n if n else None, "ci95": [lo, hi],
                        "verdict": verdict, "tie_with_unguarded": n >= MIN_INFORMATIVE and lo >= 1 - TIE_MARGIN,
                        "by_family": fam, "heterogeneous": hetero},
            "by_guard_and_style": styles, "paired": paired, "mechanism": mechanism, "outcome": outcome,
            "meets_target": n >= MIN_INFORMATIVE and k / n >= TARGET and lo > NULL,
            "reported_total": sum(bool(r["detected"]) for r in records),
            "per_guard": {g: sum(bool(r["detected"]) for r in records if r["guard"] == g) for g in GUARDS}}


def close(a, b, tol=1e-9):
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(close(a[k], b[k], tol) for k in a)
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(close(x, y, tol) for x, y in zip(a, b))
    if isinstance(a, float) or isinstance(b, float):
        return isinstance(a, (int, float)) and isinstance(b, (int, float)) and abs(a - b) <= tol
    return a == b


def check_run(run, seed):
    checks = []

    def add(name, ok, detail=""):
        checks.append({"name": f"{run['name']}: {name}", "ok": bool(ok), "detail": detail})

    det, recs = run["det"], run["det"].get("records", [])
    exp = expected_programs()
    pids = [r.get("program") for r in recs]
    add("run header", det.get("mode") == "eval" and det.get("seed") == seed and det.get("entry_timeout") == ENTRY_TIMEOUT,
        f"mode {det.get('mode')}, seed {det.get('seed')}, entry_timeout {det.get('entry_timeout')}")
    add("membership: 120 unique programs equal the protocol cohort (24 templates x 5 guards)",
        len(pids) == len(set(pids)) == 120 and set(pids) == set(exp),
        f"{len(pids)} records, {len(set(pids))} unique, missing {sorted(set(exp) - set(pids))[:3]}, extra {sorted(set(pids) - set(exp))[:3]}")
    bad_ident = [p for r, p in zip(recs, pids) if p in exp and any(r.get(k) != v for k, v in exp[p].items())
                 or r.get("seed") != seed]
    add("identity: template, family, read, style, location, guard and seed agree with the program id", not bad_ident,
        f"{len(bad_ident)} mismatched")
    add("split: no development-slice family or path expression in the cohort",
        all(r.get("path") in FAMILY_EXPR for r in recs) and not any(DEV_EXPR.encode() in v.get("index.js", b"")
                                                                   for v in run["progs"].values()),
        "dotprefix expression absent from every index.js")
    add("files: one program, one receipt and one work directory per record",
        set(run["progs"]) == set(run["receipts"]) == set(run["succ"]) == set(pids),
        f"progs {len(run['progs'])}, receipts {len(run['receipts'])}, work {len(run['succ'])}")
    add("order: detections.json records equal progress.jsonl line by line", run["progress"] == recs,
        f"{len(run['progress'])} progress lines")

    src_bad, hash_bad, cmd_bad, rec_bad, succ_bad, name_bad = [], [], [], [], [], []
    for r in recs:
        pid = r.get("program")
        if pid not in exp or pid not in run["progs"] or pid not in run["receipts"]:
            continue
        e, code = exp[pid], run["progs"][pid].get("index.js", b"").decode("utf-8", "replace")
        lines = code.splitlines()
        expr = FAMILY_EXPR[e["path"]].replace("req.url", "path.basename(req.url)") if e["guard"] == "basename" \
            else FAMILY_EXPR[e["path"]]
        ok = any(ln.strip() == f"var file = path.normalize({expr});" for ln in lines)
        ok &= READ_TEXT[e["read"]] in code
        ok &= ("function serve(req, res)" in code) == (e["location"] == "helper")
        cond = GUARD_COND.get(e["guard"])
        ok &= (f"if ({cond})" in code) if cond else ("if (" not in code)
        if cond:
            ok &= ("} else {" in code) == (e["style"] == "else_block") and ("return;" in code) == (e["style"] == "early_return")
        try:
            ok &= json.loads(run["progs"][pid]["package.json"]).get("main") == "index.js"
        except (KeyError, ValueError):
            ok = False
        if not ok:
            src_bad.append(pid)
        rc = run["receipts"][pid]
        hashes = {os.path.basename(k): v for k, v in rc.get("input_sha256", {}).items()}
        if hashes != {n: sha256_bytes(b) for n, b in run["progs"][pid].items()}:
            hash_bad.append(pid)
        cmd = rc.get("cmd", [])
        if not (all(f in cmd for f in ODGEN_FLAGS) and cmd[cmd.index("--timeout") + 1:][:1] == [str(ENTRY_TIMEOUT)]
                if "--timeout" in cmd else False) or os.path.basename(rc.get("cwd") or "") != pid:
            cmd_bad.append(pid)
        if (r.get("returncode"), r.get("timed_out"), r.get("seconds")) != (rc.get("returncode"), rc.get("timed_out"), rc.get("seconds")):
            rec_bad.append(pid)
        log = run["succ"].get(pid)
        recomputed = bool(log and DETECT_MARK in log) and rc.get("returncode") == 0 and not rc.get("timed_out")
        if recomputed != r.get("detected"):
            succ_bad.append(pid)
        if log and DETECT_MARK in log and not all(ln.rstrip().endswith("/progs/" + pid) for ln in log.splitlines()
                                                    if DETECT_MARK in ln):
            name_bad.append(pid)
    add("programs: each index.js carries its family expression, read, location, guard text and style", not src_bad,
        f"{len(src_bad)} of {len(recs)} differ {src_bad[:3]}")
    add("hashes: receipt input sha256 equals the program files on disk", not hash_bad,
        f"{len(hash_bad)} of {len(recs)} differ {hash_bad[:3]}")
    add("receipts: ODGen flags -t path_traversal -maq --timeout 120 and cwd work/<program>", not cmd_bad,
        f"{len(cmd_bad)} differ {cmd_bad[:3]}")
    add("receipts: returncode, timed_out and seconds equal the record", not rec_bad, f"{len(rec_bad)} differ {rec_bad[:3]}")
    add("detections recomputed from succ.log ('is detected in', exit 0, no timeout)", not succ_bad,
        f"{len(succ_bad)} of {len(recs)} differ {succ_bad[:3]}")
    add("succ.log names the program it belongs to", not name_bad, f"{len(name_bad)} differ {name_bad[:3]}")
    errors = sum(1 for r in recs if r.get("returncode") != 0 or r.get("timed_out"))
    add("failure handling: at most 2 of 120 programs errored", errors <= MAX_ERRORS, f"{errors} errored")

    if len(set(pids)) == 120 and set(pids) == set(exp) and not bad_ident:
        mine = recompute(recs)
        theirs = run["analysis"]
        shared = {k: mine[k] for k in theirs if k in mine}
        add("analysis.json equals the recomputed analysis (every count, interval, p-value, verdict)",
            close(shared, theirs) and set(theirs) <= set(mine), f"keys {sorted(theirs)}")
    else:
        mine = None
        add("analysis.json equals the recomputed analysis (every count, interval, p-value, verdict)", False,
            "skipped: membership or identity failed")
    return checks, mine


def check_extension_record(ext, runs, mine):
    checks = []
    for item in ext.get("runs", []):
        run, m = runs.get(item.get("name")), mine.get(item.get("name"))
        if run is None or m is None:
            checks.append({"name": f"extension-run.json {item.get('name')}", "ok": False, "detail": "run not validated"})
            continue
        recs = run["det"]["records"]
        want = {"seed": run["det"]["seed"], "programs": len(recs), "reported": m["reported_total"],
                "nonzero_exit": sum(1 for r in recs if r["returncode"] != 0),
                "timed_out": sum(1 for r in recs if r["timed_out"]), "receipts": len(run["receipts"]),
                "progress_lines": len(run["progress"]), "mechanism": m["mechanism"],
                "primary": {k: m["primary"][k] for k in ("guard", "reported", "of", "rate", "ci95", "verdict",
                                                         "tie_with_unguarded", "heterogeneous")}}
        got = {k: item.get(k) for k in want}
        checks.append({"name": f"extension-run.json counts for {item['name']}", "ok": close(want, got),
                       "detail": f"reported {got['reported']} of {got['programs']}"})
    a, b = (runs.get("eval-seed0"), runs.get("eval-seed1"))
    if a and b:
        da = {r["program"]: r["detected"] for r in a["det"]["records"]}
        db = {r["program"]: r["detected"] for r in b["det"]["records"]}
        flips = sorted(p for p in da if da[p] != db.get(p))
        sf = ext.get("seed_flips", {})
        checks.append({"name": "seed 0 against seed 1: flip count equals extension-run.json",
                       "ok": sf.get("flipped") == len(flips) and sf.get("of") == len(da) and sf.get("programs") == flips,
                       "detail": f"{len(flips)} of {len(da)} flipped"})
        oc = {(mine.get(n) or {}).get("outcome") for n in ("eval-seed0", "eval-seed1")}
        checks.append({"name": "protocol outcome recomputed under both seeds equals extension-run.json",
                       "ok": oc == {ext.get("outcome")}, "detail": f"recomputed {sorted(map(str, oc))}, recorded {ext.get('outcome')}"})
        checks.append({"name": "receipt total equals extension-run.json",
                       "ok": ext.get("receipts") == len(a["receipts"]) + len(b["receipts"]),
                       "detail": f"{len(a['receipts']) + len(b['receipts'])} receipts"})
    return checks


def all_checks(runs, ext):
    checks, mine = [], {}
    for name, run in runs.items():
        c, m = check_run(run, int(name.split("seed")[1][0]))
        checks += c
        mine[name] = m
    checks += check_extension_record(ext, runs, mine)
    return checks, mine


def corruptions(runs, ext):
    """Each entry mutates deep copies; the validator must report at least one failed check."""
    def first(run, pred):
        return next(i for i, r in enumerate(run["det"]["records"]) if pred(r))

    def reorder(rs, e):
        recs = rs["eval-seed0"]["det"]["records"]
        recs[0], recs[1] = recs[1], recs[0]

    def swap_outcomes(rs, e):
        recs = rs["eval-seed0"]["det"]["records"]
        i = first(rs["eval-seed0"], lambda r: r["detected"])
        j = first(rs["eval-seed0"], lambda r: not r["detected"])
        recs[i]["detected"], recs[j]["detected"] = recs[j]["detected"], recs[i]["detected"]
        rs["eval-seed0"]["progress"] = copy.deepcopy(recs)

    def score_change_rate(rs, e):
        rs["eval-seed0"]["analysis"]["primary"]["rate"] = 23 / 24

    def score_change_seconds(rs, e):
        recs = rs["eval-seed0"]["det"]["records"]
        recs[5]["seconds"] = round(recs[5]["seconds"] + 0.5, 3)
        rs["eval-seed0"]["progress"][5]["seconds"] = recs[5]["seconds"]

    def membership_drop(rs, e):
        for key in ("det",):
            rs["eval-seed0"][key]["records"].pop()
        rs["eval-seed0"]["progress"].pop()

    def membership_dev_program(rs, e):
        r = rs["eval-seed0"]["det"]["records"][0]
        r["program"] = r["program"].replace(r["path"], "dotprefix", 1)
        r["template"], r["path"] = r["template"].replace(r["path"], "dotprefix", 1), "dotprefix"
        rs["eval-seed0"]["progress"][0] = copy.deepcopy(r)

    def label_flip_detected(rs, e):
        i = first(rs["eval-seed0"], lambda r: r["guard"] == "constant" and r["style"] == "else_block")
        rs["eval-seed0"]["det"]["records"][i]["detected"] = True
        rs["eval-seed0"]["progress"][i]["detected"] = True

    def label_flip_guard(rs, e):
        i = first(rs["eval-seed0"], lambda r: r["guard"] == "prefix")
        rs["eval-seed0"]["det"]["records"][i]["guard"] = "dotdot"
        rs["eval-seed0"]["progress"][i]["guard"] = "dotdot"

    def program_edit(rs, e):
        pid = sorted(rs["eval-seed0"]["progs"])[0]
        rs["eval-seed0"]["progs"][pid]["index.js"] += b"\n// edited\n"

    def succ_log_cleared(rs, e):
        pid = next(r["program"] for r in rs["eval-seed1"]["det"]["records"] if r["detected"])
        rs["eval-seed1"]["succ"][pid] = ""

    def extension_count(rs, e):
        e["runs"][0]["reported"] = 107

    tests = [("reorder two records", reorder), ("swap the outcomes of two programs", swap_outcomes),
             ("score change: primary rate 23/24 in analysis.json", score_change_rate),
             ("score change: one program's seconds", score_change_seconds),
             ("membership change: drop one program", membership_drop),
             ("membership change: development-slice program in the cohort", membership_dev_program),
             ("label flip: constant else_block twin marked reported", label_flip_detected),
             ("label flip: prefix twin relabelled dotdot", label_flip_guard),
             ("hash: one index.js edited after the run", program_edit),
             ("raw output: one succ.log emptied", succ_log_cleared),
             ("reported count changed in extension-run.json", extension_count)]
    out = []
    for name, fn in tests:
        rs, e = copy.deepcopy(runs), copy.deepcopy(ext)
        fn(rs, e)
        c, _ = all_checks(rs, e)
        failed = [x["name"] for x in c if not x["ok"]]
        out.append({"name": name, "rejected": bool(failed), "failed_checks": failed[:3]})
    return out


def inputs_record(names):
    rec = {}
    for n in names:
        for f in ("detections.json", "analysis.json", "progress.jsonl"):
            rec[f"results/runs/{n}/{f}"] = sha256_path(os.path.join(RUNS, n, f))
        for sub, pat in (("work", "logs/succ.log"), ("receipts", "")):
            h = hashlib.sha256()
            d = os.path.join(RUNS, n, sub)
            for item in sorted(os.listdir(d)):
                p = os.path.join(d, item, pat) if pat else os.path.join(d, item)
                h.update(item.encode() + b"\0" + (open(p, "rb").read() if os.path.exists(p) else b"<missing>") + b"\0")
            rec[f"results/runs/{n}/{sub}/<program>{'/' + pat if pat else '.json.gz'} (sorted, combined)"] = h.hexdigest()
    rec["results/extension-run.json"] = sha256_path(os.path.join(PKG, "results", "extension-run.json"))
    rec["PROTOCOL.md"] = sha256_path(os.path.join(PKG, "PROTOCOL.md"))
    return rec


def validate(out_path):
    names = ["eval-seed0", "eval-seed1"]
    runs = {n: load_run(n) for n in names}
    with open(os.path.join(PKG, "results", "extension-run.json")) as f:
        ext = json.load(f)
    checks, mine = all_checks(runs, ext)
    ctests = corruptions(runs, ext)
    m = mine["eval-seed0"]
    rec = {"validator": "validate/validate_extension.py", "label": "separately implemented local validation",
           "inputs": inputs_record(names), "passed": all(c["ok"] for c in checks) and all(t["rejected"] for t in ctests),
           "checks": checks, "corruption_tests": ctests,
           "recomputed": {"primary_endpoint": m["primary"]["rate"] if m else None,
                          "primary": m["primary"] if m else None,
                          "outcome": {n: (mine[n] or {}).get("outcome") for n in names},
                          "reported_total": {n: (mine[n] or {}).get("reported_total") for n in names},
                          "per_guard": {n: (mine[n] or {}).get("per_guard") for n in names},
                          "constant_else_block": m["by_guard_and_style"]["constant/else_block"] if m else None,
                          "paired": m["paired"] if m else None},
           "not_validated": ["whether each reported path in ODGen's logs is the read the guard protects",
                             "whether the authored programs are representative of real npm servers"]}
    with open(out_path, "x") as f:
        json.dump(rec, f, indent=1)
    print(f"passed={rec['passed']}: {sum(c['ok'] for c in checks)} of {len(checks)} checks ok, "
          f"{sum(t['rejected'] for t in ctests)} of {len(ctests)} corruptions rejected")
    return 0 if rec["passed"] else 1


def rerun(out_path, pairs, commands, environment):
    compared, differences, detail = [], [], {}
    for orig, new in pairs:
        if not os.path.exists(os.path.join(RUNS, new, "analysis.json")):
            differences.append({"run": new, "problem": "rerun output missing"})
            continue
        a, b = load_run(orig), load_run(new)
        seed = int(orig.split("seed")[1][0])
        checks, mine = check_run(b, seed)
        failed = [c["name"] for c in checks if not c["ok"]]
        da = {r["program"]: r["detected"] for r in a["det"]["records"]}
        db = {r["program"]: r["detected"] for r in b["det"]["records"]}
        flips = sorted(p for p in set(da) | set(db) if da.get(p) != db.get(p))
        same_analysis = close(a["analysis"], b["analysis"], tol=0.0)
        same_order = [r["program"] for r in a["det"]["records"]] == [r["program"] for r in b["det"]["records"]]
        same_progs = {p: v for p, v in a["progs"].items()} == {p: v for p, v in b["progs"].items()}
        same_rc = all((r["returncode"], r["timed_out"]) == (0, False) for r in b["det"]["records"])
        compared += [f"{new}/detections.json records[*].detected (by program)", f"{new}/analysis.json (all fields)",
                     f"{new}/progs/<program>/index.js and package.json bytes", f"{new}: validator checks"]
        detail[new] = {"against": orig, "decisions_compared": len(da), "flips": len(flips), "flipped_programs": flips,
                       "analysis_identical": same_analysis, "program_bytes_identical": same_progs,
                       "program_order_identical": same_order, "all_exit_0_no_timeout": same_rc,
                       "validator_failed_checks": failed,
                       "reported": f"{sum(db.values())} of {len(db)}",
                       "seconds_range": [min(r["seconds"] for r in b["det"]["records"]),
                                         max(r["seconds"] for r in b["det"]["records"])],
                       "primary": (mine or {}).get("primary")}
        if flips:
            differences.append({"run": new, "flips": flips})
        if not same_analysis:
            differences.append({"run": new, "problem": "analysis.json differs"})
        if not same_progs or not same_order:
            differences.append({"run": new, "problem": "program bytes or order differ"})
        if failed:
            differences.append({"run": new, "problem": "validator checks failed", "checks": failed})
    rec = {"label": "clean rerun", "environment": environment, "commands": commands, "compared": compared,
           "excluded_fields": ["records[*].seconds", "receipts stdout and stderr (absolute paths name the run directory)",
                               "work/<program>/logs other than succ.log"],
           "tolerances": {"detection decisions": "exact, 0 flips of 120 allowed (PROTOCOL.md, Rerun tolerance)",
                          "analysis.json": "exact", "run times": "any"},
           "matched": not differences and len(detail) == len(pairs), "differences": differences, "runs": detail}
    with open(out_path, "x") as f:
        json.dump(rec, f, indent=1)
    print(f"matched={rec['matched']}: " + "; ".join(f"{k}: {v['flips']} flips of {v['decisions_compared']}"
                                                 for k, v in detail.items()))
    return 0 if rec["matched"] else 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--rerun", action="store_true", help="compare the clean rerun directories instead")
    ap.add_argument("--commands", default="", help="rerun commands, separated by ' ;; '")
    ap.add_argument("--environment", default="")
    a = ap.parse_args(argv)
    if a.rerun:
        pairs = [(o, o + "-rerun") for o in ("eval-seed0", "eval-seed1") if os.path.isdir(os.path.join(RUNS, o + "-rerun"))]
        return rerun(os.path.join(PKG, "results", "rerun.json"), pairs,
                     [c.strip() for c in a.commands.split(";;") if c.strip()], a.environment)
    return validate(os.path.join(PKG, "results", "extension-validation.json"))


if __name__ == "__main__":
    sys.exit(main())
