# validate

`validate_extension.py` is the separate validator. It was written from PROTOCOL.md and the raw run outputs, and it imports none of src/, scripts/ or prt. It recomputes each detection from the program's logs/succ.log and gzip receipt, recomputes every count, interval and p-value in analysis.json and results/extension-run.json, and checks that planted corruptions of in-memory copies are rejected.

- `python3 -B validate/validate_extension.py` writes results/extension-validation.json. Result on 2026-12-01: 33 of 33 checks pass and 11 of 11 corruptions are rejected. Run on a copy of its inputs the same day, it wrote a byte-identical file.
- `--rerun` compares each `<run>-rerun` directory with its original and writes results/rerun.json.

Both modes refuse to overwrite their output file.
