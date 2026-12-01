"""Baseline: ODGen's path traversal query on real npm packages from the authors' list (development slice only)."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_odgen  # noqa: E402

CACHE = os.path.join(os.path.dirname(os.path.dirname(run_odgen.PKG)), "cache", "odgen-npm", "path_traversal")
SLICE = ["rollup-plugin-serve-favicon@0.4.7", "rollup-plugin-dev-server@0.4.3", "entryhttp@1.0.0"]


def main(name):
    out = os.path.join(run_odgen.PKG, "results", "baseline", name)
    os.makedirs(out, exist_ok=False)
    records = []
    for name in SLICE:
        res = run_odgen.run_one(os.path.join(CACHE, name, "package"), os.path.join(out, "work", name),
                                os.path.join(out, "receipts", name + ".json.gz"), 120, 0)
        rec = dict(package=name, **res)
        run_odgen.integrity.append_progress(os.path.join(out, "progress.jsonl"), rec)
        records.append(rec)
    with run_odgen.integrity.open_new(os.path.join(out, "detections.json")) as f:
        json.dump({"slice": SLICE, "entry_timeout": 120, "seed": 0, "records": records}, f, indent=1)
    print(json.dumps(records, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
