# Environment setup on a fresh machine

Needs: uv 0.11 or later, Node.js 24 with npm, git, and about 100 MB of disk. No Docker, no accounts.

1. Clone the analyzer at the pinned commit into the package's private folder (it has no LICENSE file, so it never leaves `private/`):

   ```
   git clone https://github.com/Song-Li/ODGen private/third_party/ODGen
   git -C private/third_party/ODGen checkout c5157ee9f560a93364708ff2276dba71d1967cc3
   ```

2. Install the parser's npm dependencies without running install scripts, then confirm they match the kept lockfile:

   ```
   cp environment/esprima-package-lock.json private/third_party/ODGen/src/esprima/package-lock.json
   cd private/third_party/ODGen/src/esprima && npm ci --ignore-scripts && cd -
   ```

3. Build the Python environment from the lockfile:

   ```
   cd environment && uv sync --frozen --python 3.10.20 && cd -
   ```

4. Check the install:

   ```
   PYTHONPATH=<toolkit dir> environment/.venv/bin/python -m pytest -q tests --basetemp results/dev/pytest-tmp
   ```

The runner `scripts/run_odgen.py` expects `node` under `/opt/homebrew/opt/node@24/bin`; on another machine, edit `NODE_DIR` before sealing, not after. Baseline tarballs are fetched with `npm pack <name>@<version> --ignore-scripts` into the shared `cache/odgen-npm/path_traversal/` and checked against the sha256 values in FEASIBILITY.md.
