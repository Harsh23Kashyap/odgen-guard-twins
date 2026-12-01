"""Compare every field in dist/data.json back to claims.json and results/. Exit 1 on any difference.

Written separately from project_data.py: it reads the raw run files again and does not import the builder.
"""
import hashlib
import json
import os
import re
import sys

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DIST = os.path.join(os.path.dirname(__file__), "..", "dist", "data.json")
RUN_DIRS = {"seed0": "eval-seed0", "seed1": "eval-seed1", "rerun": "eval-seed0-rerun"}


def main():
    data = json.load(open(DIST))
    problems = []
    body = {k: v for k, v in data.items() if k != "data_sha256"}
    if hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest() != data.get("data_sha256"):
        problems.append("data_sha256 does not match the data body")

    claims = {c["id"]: c for c in json.load(open(os.path.join(PKG, "claims.json")))["claims"]}
    if sorted(c["id"] for c in data["claims"]) != sorted(claims):
        problems.append("claim ids differ from claims.json")
    for c in data["claims"]:
        src = claims.get(c["id"])
        if not src:
            problems.append(f"claim {c['id']} not in claims.json")
        elif any(src[k] != c[k] for k in ("text", "label", "display_values")):
            problems.append(f"claim {c['id']} differs from claims.json")

    raw = {}
    for key, run in RUN_DIRS.items():
        with open(os.path.join(PKG, "results", "runs", run, "detections.json")) as f:
            raw[key] = {r["program"]: r for r in json.load(f)["records"]}
    shown = {p["program"]: p for p in data["programs"]}
    if set(shown) != set(raw["seed0"]) or len(data["programs"]) != 120:
        problems.append("program set differs from eval-seed0/detections.json")
    for name, p in shown.items():
        for key in RUN_DIRS:
            r = raw[key].get(name)
            if r is None:
                problems.append(f"{name} missing from {key}")
                continue
            if p["detected"][key] != r["detected"] or p["returncode"][key] != r["returncode"] or p["timed_out"][key] != r["timed_out"]:
                problems.append(f"{name} {key} decision differs from detections.json")
            log = os.path.join(PKG, "results", "runs", RUN_DIRS[key], "work", name, "logs", "succ.log")
            text = open(log, encoding="utf-8").read().strip() if os.path.exists(log) else ""
            if p["succ_log"][key] != re.sub(r"/\S*?(?=/results/runs/)", "<package>", text):
                problems.append(f"{name} {key} succ.log line differs")
            if bool(text) != r["detected"]:
                problems.append(f"{name} {key} succ.log disagrees with the detection flag")
        for field in ("template", "path", "read", "style", "location", "guard"):
            if p[field] != raw["seed0"][name][field]:
                problems.append(f"{name} {field} differs")
        src = open(os.path.join(PKG, "results", "runs", "eval-seed0", "progs", name, "index.js"), encoding="utf-8").read()
        if p["source"] != src:
            problems.append(f"{name} source differs from progs/{name}/index.js")

    analysis = json.load(open(os.path.join(PKG, "results", "runs", "eval-seed0", "analysis.json")))
    for bar in data["chart"]:
        rows = [r for r in raw["seed0"].values() if r["guard"] == bar["guard"] and (bar["style"] is None or r["style"] == bar["style"])]
        if (bar["reported"], bar["of"]) != (sum(r["detected"] for r in rows), len(rows)):
            problems.append(f"chart bar {bar['guard']} {bar['style']} differs from detections.json")
        if bar["style"]:
            a = analysis["by_guard_and_style"][f"{bar['guard']}/{bar['style']}"]
            if (a["reported"], a["of"]) != (bar["reported"], bar["of"]):
                problems.append(f"chart bar {bar['guard']} {bar['style']} differs from analysis.json")
    if data["hero"] not in shown:
        problems.append("hero program not in the data")

    for p in problems:
        print("FAIL", p)
    print("projection check", "FAIL" if problems else "PASS", f"({len(shown)} programs, {len(data['claims'])} claims, {len(data['chart'])} chart bars)")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
