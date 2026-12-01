# Guard twins for ODGen

An independent study of one limit in "Mining Node.js Vulnerabilities via Object Dependence Graph and Query" by Song Li, Mingqing Kang, Jianwei Hou and Yinzhi Cao (USENIX Security 2022, https://www.usenix.org/system/files/sec22-li-song.pdf). It runs the authors' analyzer, ODGen (https://github.com/Song-Li/ODGen, commit c5157ee9f560a93364708ff2276dba71d1967cc3), on a slice of their path traversal list, then on 120 small Node.js file servers that differ only in the check before the file read.

## Question

If a Node.js file server builds its path from `req.url`, does ODGen still report path traversal after a check that blocks traversal is added before the read?

## Finding

ODGen still reported it. The prefix-guarded twin sets status 403 and ends the response when `file.indexOf(root + path.sep) !== 0`. It was reported in 24 of 24 informative templates: rate 1.0, exact 95% interval 0.858 to 1.0. Label: clean rerun.

- Control: with a constant `true` guard in if/else form, where the read cannot run, ODGen reported 0 of 12 programs (exact 95% interval 0 to 0.265). The unguarded twin was reported in 24 of 24 templates.
- Main limit: the programs are authored and small, and we did not check that each reported path is the read the guard protects.
- The paper states the cause itself. Section 7 (page 13) says path sensitivity is partial, and Table 8 (page 11) attributes 10 of 10 checked path traversal false positives to unsolvable constraints. The result agrees with the paper.

## What was reproduced, extended and built

- Reproduced: ODGen reported 3 of 3 real path traversal packages from the authors' list at a 120 s timeout. The artifact expects 30 of 30 for the full list. Label: actual local execution, development slice only. 1997server@1.3.0 is gone from npm (HTTP 404), so the 4th list line, entryhttp@1.0.0, took its place before any run.
- Extended and measured: PROTOCOL.md, sealed before the runs, fixes 24 templates (3 path families, 2 read styles, 2 guard styles, 2 locations), each with 5 twins: no guard, a prefix check, a `..` rejection, `path.basename`, and a constant `true` guard. Both runs (PYTHONHASHSEED 0 and 1) reported 108 of 120 programs, and 0 of 120 decisions changed between seeds.
- Secondary: the `..` twin and the `path.basename` twin were each reported in 24 of 24 templates. With 0 discordant pairs (exact McNemar p = 1.0), the three guards cannot be ranked.
- Checked: a separately written validator (validate/validate_extension.py) passed 33 of 33 checks and rejected 11 of 11 planted corruptions. A clean rerun of seed 0 flipped 0 of 120 decisions and gave a byte-identical analysis.json.
- The site (website/) shows the question, the paper's statement, the finding beside its control, one chart of programs reported by guard twin, and a bench where a visitor opens any of the 120 programs, reads its evidence, compares two twins and downloads the comparison. website/tools/check_export.py accepts a downloaded comparison only if every verdict in it matches the raw detections.

## Install, test, run

Every command runs from this folder. `<toolkit>` stands for the directory of the professor-research toolkit (`prt`), which the runner and the tests import.

1. Environment: follow environment/README.md. It clones ODGen at the pinned commit into private/third_party/ODGen, installs its parser with `npm ci --ignore-scripts` and builds the Python 3.10.20 environment with `uv sync --frozen`.
2. Tests (15): `PYTHONPATH=<toolkit> environment/.venv/bin/python -m pytest -q tests --basetemp results/dev/pytest-tmp`
3. A run of the sealed protocol under a new run name: `environment/.venv/bin/python scripts/run_odgen.py --mode eval --name <new name> --seed 0`, then `environment/.venv/bin/python scripts/analyze.py results/runs/<new name>/detections.json --out results/runs/<new name>/analysis.json`. One run took about 3 minutes on a 14-core laptop. The runner refuses to start if a sealed file changed, and it expects Node.js 24 under /opt/homebrew/opt/node@24/bin.
4. Validator: `python3 -B validate/validate_extension.py` writes results/extension-validation.json and refuses to overwrite it, so run it on a copy of this folder to check the saved results. On a copy it wrote a byte-identical file. `--rerun` compares each `<run>-rerun` directory with its original and writes results/rerun.json once.
5. Site, in website/: `npm ci`, `npm run build`, `npm run check`, then `npm run preview`, which binds 127.0.0.1.

## Evidence labels

- clean rerun: the seed 0 primary result, both controls and the secondary guard results. A second run of seed 0 matched all 120 decisions.
- separately implemented local validation: the seed comparison (0 of 120 flips) and the validator counts.
- actual local execution: the baseline (3 of 3) and the run times.
- locally frozen: the 120-program cohort, sealed in results/freeze.json before the runs.
- locally QA checked: the site, 41 of 41 checks on the last QA run. It is awaiting deployment.
- unrun: the work listed at the end of Limits.

## Limits

- The result covers ODGen at this commit on these 120 authored programs. It says nothing about how often real npm packages carry such checks, or how other analyzers behave. No second analyzer ran.
- A program counts as reported when its logs/succ.log contains "is detected in". Whether each reported path is the guarded read was not checked.
- At 24 of 24, the interval still allows a true rate as low as 0.858 on templates like these.
- The baseline covers 3 of 30 path traversal packages, from public npm tarballs instead of the authors' dataset zip, with the 120 s timeout from the artifact scripts instead of the 30 s in the paper text, on an Apple silicon laptop instead of the authors' server.
- The seed 1 run has no clean rerun.
- Not run: the seed 1 clean rerun, a second analyzer, guarded variants of real packages, the other 27 path traversal packages, the 13 XSS and 24 IPT packages, the authors' dataset zip and the 30 s timeout. FINDINGS.md gives the commands.

## Licenses and credits

- Our code, programs and results: MIT (LICENSE).
- ODGen has no LICENSE file; its artifact README states GPL-2.0. It ran from a private clone, and none of its code is in the public files.
- The paper is cited, not copied. Dependencies and data sources are listed in DATA_AND_LICENSES.md and THIRD_PARTY_NOTICES.md.

Built by Harsh Kashyap. An independent study of Mining Node.js Vulnerabilities via Object Dependence Graph and Query; not affiliated with or endorsed by its authors.
