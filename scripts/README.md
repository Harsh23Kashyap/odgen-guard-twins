# scripts

- `run_odgen.py` runs ODGen's path traversal query (`-t path_traversal -maq --timeout 120`) once per program and writes results/runs/<name>/: progs, work, receipts, progress.jsonl and detections.json. `--mode eval` refuses to start unless every file sealed in results/freeze.json is unchanged, and both modes refuse to reuse a run directory. It expects Node.js 24 under /opt/homebrew/opt/node@24/bin and the ODGen clone in private/third_party/ODGen (environment/README.md).
- `analyze.py` computes the primary and secondary results fixed in PROTOCOL.md from one detections.json and writes analysis.json.
- `baseline_real.py` is the development-slice baseline: 3 real packages from the authors' path traversal list, read as npm tarballs from the shared cache.

`run_odgen.py` and `analyze.py` are sealed. Run commands are in README.md and codex-tasks.json.
