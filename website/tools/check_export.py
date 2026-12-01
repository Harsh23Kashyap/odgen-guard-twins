"""Check a twin comparison exported from the site.

Usage: python3 website/tools/check_export.py <export.json>   (run from the package folder)

Accepts the file only if its data_sha256 names the data the site served, every claim id exists in claims.json,
and every verdict it states matches both website/dist/data.json and the raw detections.json of each run.
"""
import hashlib
import json
import os
import sys

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RUN_DIRS = {"seed0": "eval-seed0", "seed1": "eval-seed1", "rerun": "eval-seed0-rerun"}


def main(path):
    exp = json.load(open(path))
    problems = []
    data_path = os.path.join(PKG, "website", "dist", "data.json")
    if not os.path.exists(data_path):
        data_path = os.path.join(PKG, "website", "public", "data.json")
    data = json.load(open(data_path))
    body = {k: v for k, v in data.items() if k != "data_sha256"}
    if hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest() != data["data_sha256"]:
        problems.append("served data.json does not match its own data_sha256")
    for key in ("schema", "package_version", "data_sha256", "claim_ids", "exported_at", "template", "twins"):
        if key not in exp:
            problems.append(f"export lacks {key}")
    if problems:
        return problems
    if exp["schema"] != 1 or exp["package_version"] != data["package_version"]:
        problems.append("schema or package_version differs from the served data")
    if exp["data_sha256"] != data["data_sha256"]:
        problems.append("data_sha256 differs from the served data")
    claim_ids = {c["id"] for c in json.load(open(os.path.join(PKG, "claims.json")))["claims"]}
    problems += [f"unknown claim id {c}" for c in exp["claim_ids"] if c not in claim_ids]
    if not exp["claim_ids"]:
        problems.append("export names no claims")
    raw = {}
    for key, run in RUN_DIRS.items():
        with open(os.path.join(PKG, "results", "runs", run, "detections.json")) as f:
            raw[key] = {r["program"]: r for r in json.load(f)["records"]}
    shown = {p["program"]: p for p in data["programs"]}
    if len(exp["twins"]) != 2:
        problems.append("a comparison needs exactly 2 twins")
    for twin in exp["twins"]:
        name = f"{exp['template']}__{twin.get('guard')}"
        if name not in shown:
            problems.append(f"{name} is not a program in the data")
            continue
        for key in RUN_DIRS:
            stated = twin.get("reported", {}).get(key)
            if stated is not shown[name]["detected"][key] or stated is not raw[key][name]["detected"]:
                problems.append(f"{name} {key}: stated {stated}, data {shown[name]['detected'][key]}, raw {raw[key][name]['detected']}")
        if twin.get("guard_line") is not None and twin["guard_line"] not in shown[name]["source"]:
            problems.append(f"{name}: guard_line is not in the program source")
    same = all(exp["twins"][0]["reported"][k] == exp["twins"][1]["reported"][k] for k in RUN_DIRS) if len(exp["twins"]) == 2 else None
    if exp.get("same_verdict") is not same:
        problems.append(f"same_verdict {exp.get('same_verdict')} but the twins say {same}")
    return problems


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    found = main(sys.argv[1])
    for p in found:
        print("FAIL", p)
    print("export check", "FAIL" if found else "PASS")
    sys.exit(1 if found else 0)
