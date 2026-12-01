# tests

15 pytest tests: 4 for src/variants.py, 6 for scripts/run_odgen.py and 5 for scripts/analyze.py. `test_runner.py` imports `prt` from the toolkit, so set PYTHONPATH to it. From the package folder:

```
PYTHONPATH=<toolkit dir> environment/.venv/bin/python -m pytest -q tests --basetemp results/dev/pytest-tmp
```

The three test files are sealed in results/freeze.json.
