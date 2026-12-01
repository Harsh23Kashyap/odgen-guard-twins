# Findings

The question: if a Node.js file server builds its path from `req.url`, does ODGen (commit c5157ee9f560a93364708ff2276dba71d1967cc3) still report path traversal after a check that blocks traversal is added before the read?

## Primary result

ODGen still reported it. In the prefix-guarded twin, the server sets status 403 and ends the response when `file.indexOf(root + path.sep) !== 0`. That twin was reported in 24 of 24 informative templates: rate 1.0, exact (Clopper-Pearson) 95% interval 0.858 to 1.0. The sealed verdict is guard-blind.

- Precision floor: 20 informative templates. All 24 of 24 templates were informative, so the floor is met.
- Tie with the unguarded twin: the lower bound 0.858 is at or above 0.8, so the prefix twin ties the unguarded twin under the sealed margin of 0.2.
- By path family: concat 8 of 8, join 8 of 8, joinslash 8 of 8. The families agree.
- Label: clean rerun. A clean rerun of seed 0 reproduced all 120 detection decisions.

## Controls

- Positive control: the unguarded twin was reported in 24 of 24 templates, so no template was left out of the primary endpoint.
- Negative control and mechanism check: with a constant `true` guard in if/else form, the read sits only in the `else` branch and cannot run. ODGen reported 0 of 12 of these programs (exact 95% interval 0 to 0.265).
- That is protocol outcome A. ODGen solves a constant condition and skips the dead branch. The prefix condition depends on the tainted `req.url`, so ODGen runs both branches, and the branch that reads the file still links `req.url` to the response.

## Secondary results

- The `..` check (`req.url.indexOf('..') !== -1`) was reported in 24 of 24 templates. Replacing `req.url` with `path.basename(req.url)` was reported in 24 of 24. The sanitizer list at this commit has one entry, `parseInt`, so `path.basename` does not cut the flow.
- Paired comparisons, prefix against `..` and prefix against basename: 0 discordant pairs each, below the floor of 6, so both are inconclusive (exact McNemar p = 1.0, Holm-adjusted 1.0). The three guards cannot be ranked against each other.
- A constant `true` guard that ends in `return` was reported in 12 of 12 programs, although the read after it cannot run. This is exploratory: the same pattern (4 of 4) showed up on the development slice before the seal.
- Per run, 108 of 120 programs were reported. ODGen took 0.902 to 1.832 s per program under seed 0 (median 1.248 s) and 0.893 to 1.853 s under seed 1 (median 1.273 s). Each run had 0 nonzero exits and 0 timeouts in 120 programs.

## Relation to the paper

The paper (Li et al., USENIX Security 2022) describes this behavior itself. Section 7 (page 13) says path sensitivity is partial: constant or enumerable boolean, string and integer values are computed, and otherwise both branches run. Table 8 (page 11) attributes 10 of 10 checked path traversal false positives to unsolvable constraints. Here the same behavior is measured on twins that differ only in the guard, and the guard did not change the verdict in 24 of 24 templates. The result does not contradict the paper.

## Checks on the result

- Baseline: ODGen reported 3 of 3 real path traversal packages from the authors' list at `--timeout 120`: rollup-plugin-serve-favicon@0.4.7 in 81.2 s, rollup-plugin-dev-server@0.4.3 in 54.3 s and entryhttp@1.0.0 in 1.5 s. The artifact expects 30 of 30 for the full list. Label: actual local execution, development slice only.
- Seeds: 0 of 120 decisions changed between PYTHONHASHSEED 0 and 1, and the two analysis.json files are identical.
- Validation: a separately written validator (validate/validate_extension.py) that imports no producer code recomputed every detection from the logs and receipts. It passed 33 of 33 checks and rejected 11 of 11 planted corruptions. Label: separately implemented local validation.
- Clean rerun of seed 0 (19:39:50 to 19:42:22 +0530): 0 of 120 decisions flipped, analysis.json is byte-identical, and 108 of 120 programs were reported. Label: clean rerun.

## What failed

- 1997server@1.3.0, the first package on the authors' path traversal list, is gone from npm (HTTP 404). It was recorded as unavailable, not as a miss, and the 4th list line, entryhttp@1.0.0, took its place before any run.
- Baseline attempt 1 crashed in our receipt code after ODGen's first process exited, before any record was written. It is kept with FAILED.txt and not counted.
- Three rerun attempts never started ODGen. One failed because zsh passed the environment prefix as a single argument. Two (one for seed 0, one for seed 1) were stopped while still waiting for a heavy slot. The seed 1 clean rerun is still unrun.

## Limits

- The programs are authored: 24 templates (3 path families, 2 read styles, 2 guard styles, 2 locations), each with 5 guard twins, 120 programs in all. The result describes ODGen at this commit on these programs. It says nothing about how often real npm packages carry such checks, or how other analyzers behave.
- A program counts as reported when its logs/succ.log contains "is detected in". We did not check that each reported path is the read the guard protects.
- At 24 of 24, the interval still allows a true rate as low as 0.858 on templates like these.
- No equally informed comparator ran, so this study cannot say whether guard blindness is specific to ODGen.
- Our setup differs from the authors': an Apple silicon laptop with 14 cores, Python 3.10.20 with networkx 2.8.8 (our choice; the artifact pins only sty), Node.js 24.18.0, public npm tarballs instead of the authors' zip, and the 120 s timeout from the artifact scripts instead of the 30 s in the paper text.
- The baseline covers 3 of 30 path traversal packages. A miss rate below 1 in 3 cannot be ruled out from 3 packages.
- Clean rerun limit: the sealed runner gives each ODGen child only PATH, HOME, LANG and PYTHONHASHSEED, so the children compiled ODGen from source on the first program and wrote 4 `__pycache__` directories that later programs read.
- The seed 1 result (0 of 120 flips) has no clean rerun. Its labels are actual local execution and separately implemented local validation.

## Unrun

- Seed 1 clean rerun. From the toolkit directory, with `<package>` standing for this package's directory: `python3 -m prt heavy -- /usr/bin/env PYTHONDONTWRITEBYTECODE=1 PYTHONPYCACHEPREFIX=<package>/private/rerun-empty-pycache <package>/environment/.venv/bin/python -B <package>/scripts/run_odgen.py --mode eval --name eval-seed1-rerun --seed 1 > <package>/results/runs/eval-seed1-rerun.console.log 2>&1`, then from the package directory: `/usr/bin/env PYTHONDONTWRITEBYTECODE=1 PYTHONPYCACHEPREFIX=$PWD/private/rerun-empty-pycache environment/.venv/bin/python -B scripts/analyze.py results/runs/eval-seed1-rerun/detections.json --out results/runs/eval-seed1-rerun/analysis.json`. The comparison needs a new output path, because `validate_extension.py --rerun` writes only results/rerun.json and refuses to overwrite it.
- A second analyzer on the same 120 programs. No analyzer was chosen, so no command exists yet.
- Guarded variants of real packages from the authors' list.
- The other 27 path traversal packages, through the authors' `scripts/path_traversal.sh`, which runs `odgen.py -t path_traversal -maq --list ./lists/path_traversal.list --timeout 120 --parallel 24`.
- The 13 XSS and 24 IPT packages.
- The authors' dataset zip at https://drive.google.com/file/d/1IiuQoMV4a2QAzwswEq9fSKXcZpNuGYP0/view?usp=sharing (not downloaded).
- The 30 s timeout setting from the paper text.
