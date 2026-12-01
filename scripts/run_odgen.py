"""Run ODGen's path traversal query on every authored program and record one detection per program.

Dev mode writes under results/dev/ and needs no seal. Eval mode refuses to start unless results/freeze.json
exists and every sealed file is unchanged. Both modes refuse to reuse an output directory.
"""
import argparse
import json
import os
import sys

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLKIT = os.path.join(os.path.dirname(os.path.dirname(PKG)), "toolkit")
sys.path.insert(0, TOOLKIT)
sys.path.insert(0, PKG)
from prt import integrity  # noqa: E402
from src import variants  # noqa: E402

ODGEN = os.path.join(PKG, "private", "third_party", "ODGen", "odgen.py")
PYTHON = os.path.join(PKG, "environment", ".venv", "bin", "python")
NODE_DIR = "/opt/homebrew/opt/node@24/bin"


def seal_problems(pkg=PKG):
    if not os.path.exists(os.path.join(pkg, "results", "freeze.json")):
        return ["no seal at results/freeze.json"]
    return integrity.check_seal(pkg)


def detected_in(work_dir):
    path = os.path.join(work_dir, "logs", "succ.log")
    if not os.path.exists(path):
        return False
    with open(path) as f:
        return "is detected in" in f.read()


def run_one(prog_dir, work_dir, receipt_path, entry_timeout, seed):
    os.makedirs(work_dir, exist_ok=False)
    with open(os.path.join(work_dir, "list.txt"), "x") as f:
        f.write(prog_dir + "\n")
    cmd = [PYTHON, ODGEN, "-t", "path_traversal", "-maq", "--list", "list.txt", "--timeout", str(entry_timeout)]
    env = {"PATH": f"{NODE_DIR}:/usr/bin:/bin", "HOME": work_dir, "PYTHONHASHSEED": str(seed), "LANG": "C.UTF-8"}
    inputs = [os.path.join(prog_dir, n) for n in ("package.json", "index.js") if os.path.exists(os.path.join(prog_dir, n))]
    rec = integrity.run_with_receipt(cmd, receipt_path, cwd=work_dir, timeout=4 * entry_timeout + 60, env=env,
                                     inputs=inputs)
    return {"detected": detected_in(work_dir), "returncode": rec["returncode"], "timed_out": rec["timed_out"],
            "seconds": rec["seconds"]}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["dev", "eval"], required=True)
    ap.add_argument("--name", required=True, help="new run directory name")
    ap.add_argument("--seed", type=int, default=0, help="PYTHONHASHSEED for every ODGen process")
    ap.add_argument("--entry-timeout", type=int, default=120, help="ODGen --timeout, as in the artifact scripts")
    ap.add_argument("--guards", default=",".join(variants.GUARDS))
    a = ap.parse_args(argv)

    if a.mode == "eval":
        problems = seal_problems()
        if problems:
            print("refusing to run: " + "; ".join(problems), file=sys.stderr)
            return 2
        out = os.path.join(PKG, "results", "runs", a.name)
    else:
        out = os.path.join(PKG, "results", "dev", a.name)
    os.makedirs(out, exist_ok=False)
    guards = a.guards.split(",")
    records = []
    for t in variants.templates(dev=a.mode == "dev"):
        for g in guards:
            pid = f"{t['template']}__{g}"
            prog = variants.write_package(os.path.join(out, "progs", pid), t["path"], t["read"], t["style"],
                                          t["location"], g, dev=a.mode == "dev")
            res = run_one(prog, os.path.join(out, "work", pid), os.path.join(out, "receipts", pid + ".json.gz"),
                          a.entry_timeout, a.seed)
            rec = dict(t, guard=g, program=pid, seed=a.seed, **res)
            integrity.append_progress(os.path.join(out, "progress.jsonl"), rec)
            records.append(rec)
    with integrity.open_new(os.path.join(out, "detections.json")) as f:
        json.dump({"mode": a.mode, "seed": a.seed, "entry_timeout": a.entry_timeout, "records": records}, f, indent=1)
    print(f"{sum(r['detected'] for r in records)} of {len(records)} programs reported; output {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
