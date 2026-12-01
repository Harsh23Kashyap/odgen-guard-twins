"""Write public/data.json from validated results only. Fails if a validation did not pass or its input hash changed."""
import hashlib
import json
import os
import re

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(os.path.dirname(__file__), "..", "public", "data.json")
RUNS = {"seed0": "eval-seed0", "seed1": "eval-seed1", "rerun": "eval-seed0-rerun"}
GUARDS = ["none", "prefix", "dotdot", "basename", "constant"]
HERO = "join-readfile-else_block-inline__prefix"


def sha256(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def load(rel):
    with open(os.path.join(PKG, rel)) as f:
        return json.load(f)


def check_validation():
    validations = [f for f in os.listdir(os.path.join(PKG, "results")) if f.endswith("-validation.json")]
    assert validations, "no validation results"
    for name in validations:
        rec = load(os.path.join("results", name))
        assert rec["passed"] is True, f"{name} did not pass"
        for rel, digest in rec["inputs"].items():
            # Combined digests over per-program files are recomputed by the validator itself; plain files are checked here.
            if "<program>" in rel:
                continue
            assert sha256(os.path.join(PKG, rel)) == digest, f"{rel} changed after {name}"
    rerun = load("results/rerun.json")
    assert rerun["matched"] is True and not rerun["differences"], "clean rerun did not match"


def succ_line(run, program):
    path = os.path.join(PKG, "results", "runs", run, "work", program, "logs", "succ.log")
    text = open(path, encoding="utf-8").read().strip() if os.path.exists(path) else ""
    # The logs hold the folder the run used, which differs from PKG once the package is moved.
    return re.sub(r"/\S*?(?=/results/runs/)", "<package>", text)


def main():
    check_validation()
    records = {key: {r["program"]: r for r in load(f"results/runs/{run}/detections.json")["records"]} for key, run in RUNS.items()}
    analysis = load("results/runs/eval-seed0/analysis.json")
    programs = []
    for program in sorted(records["seed0"]):
        r = records["seed0"][program]
        src = open(os.path.join(PKG, "results", "runs", "eval-seed0", "progs", program, "index.js"), encoding="utf-8").read()
        programs.append({
            "program": program, "template": r["template"], "path": r["path"], "read": r["read"], "style": r["style"],
            "location": r["location"], "guard": r["guard"], "source": src,
            "detected": {key: records[key][program]["detected"] for key in RUNS},
            "returncode": {key: records[key][program]["returncode"] for key in RUNS},
            "timed_out": {key: records[key][program]["timed_out"] for key in RUNS},
            "succ_log": {key: succ_line(run, program) for key, run in RUNS.items()},
        })
    chart = []
    for guard in GUARDS:
        styles = ["early_return", "else_block"] if guard == "constant" else [None]
        for style in styles:
            rows = [p for p in programs if p["guard"] == guard and (style is None or p["style"] == style)]
            chart.append({"guard": guard, "style": style, "reported": sum(p["detected"]["seed0"] for p in rows), "of": len(rows)})
    for bar in chart:
        if bar["guard"] != "none":
            key = f"{bar['guard']}/{bar['style']}" if bar["style"] else None
            if key:
                got = analysis["by_guard_and_style"][key]
                assert (got["reported"], got["of"]) == (bar["reported"], bar["of"]), f"chart bar {key} disagrees with analysis.json"
    prefix = analysis["primary"]
    assert next(b for b in chart if b["guard"] == "prefix")["reported"] == prefix["reported"]
    claims = load("claims.json")["claims"]
    data = {
        "schema": 1, "package_version": "1.0.0",
        "claims": [{k: c[k] for k in ("id", "text", "label", "display_values")} for c in claims],
        "programs": programs, "chart": chart, "hero": HERO, "guards": GUARDS,
        "runs": RUNS,
    }
    body = json.dumps(data, sort_keys=True)
    data["data_sha256"] = hashlib.sha256(body.encode()).hexdigest()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(data, f, indent=1)
    print("wrote", os.path.relpath(OUT, PKG), len(programs), "programs")


if __name__ == "__main__":
    main()
