# Protocol: does a traversal check change ODGen's path traversal verdict?

## Status at registration

UNRUN; locally frozen. Registered 2026-12-01. The seal is `results/freeze.json`, written by `python3 -m prt seal` over this file, the runner, the analysis script, the program generator, the tests and the lockfiles. No evaluation program has been generated on disk or analyzed (`results/exposure-ledger.md`).

## Question

When a Node.js file server builds its file path from `req.url`, does ODGen (commit c5157ee9f560a93364708ff2276dba71d1967cc3) still report path traversal after a check that blocks traversal is added before the read, and does the answer follow from the paper's stated partial path sensitivity (conditions on tainted, non-enumerable strings are not solved)?

This is a test of the analyzer on authored programs. It is not a claim about how often real npm packages carry such checks, and not a claim about any tool other than ODGen at this commit.

## Hypothesis

H1: among templates whose unguarded twin is reported, ODGen also reports the prefix-guarded twin at a rate of at least 0.8.

Mechanism: the prefix condition depends on a tainted string, so ODGen runs both branches, and the branch that reads the file still links `req.url` to the response. A constant `true` condition is solved, so the if/else twin that only reads in the `else` branch is not reported.

Outcomes, fixed now:

- A: prefix verdict guard-blind, and the constant if/else twin reported in 0 informative if/else templates. Supports H1 and its mechanism.
- B: prefix verdict guard-aware. H1 refuted.
- C: prefix verdict guard-blind, and the constant if/else twin reported in 1 or more informative if/else templates. The rate matches H1, but the mechanism is refuted; ODGen does not use branch conditions on this path.
- Inconclusive: fewer than 20 informative templates, or an interval that contains 0.5.

## Data

- Programs: generated at run time by `src/variants.py` (sealed). Each is a package directory with `index.js` and a `package.json` whose `main` is `index.js`, so ODGen enters it through the same package path as the artifact's list runs.
- Every program starts with `var file = path.normalize(<path expression>);` so the twins share that call and differ only in the guard.
- Guards: `none`; `prefix`, `file.indexOf(root + path.sep) !== 0`; `dotdot`, `req.url.indexOf('..') !== -1`; `basename`, `req.url` replaced by `path.basename(req.url)` with no condition; `constant`, `true`. A blocking branch sets status 403 and ends the response.
- No downloaded data enter the evaluation. Analyzer and environment are pinned in FEASIBILITY.md.

## Evaluation cohort

- Rule fixed at the seal: every template from `variants.templates()` (not the development set), that is 3 path families (`join`: `path.join(root, req.url)`; `concat`: `root + req.url`; `joinslash`: `path.join(root, '/', req.url)`) times 2 reads (`readfile` with `res.write`; `stream` with `.pipe(res)`) times 2 guard styles (`early_return`, `else_block`) times 2 locations (`inline` in the request callback, `helper` function) = 24 templates, each with the 5 guard twins, 120 programs.
- Development slice used before the seal: the `dotprefix` family (`'./public' + req.url`), 8 templates and 40 programs (`results/dev/dev-seed0/`). It is disjoint from the cohort by path expression, which a test checks.
- Inclusion for the primary endpoint: a template is informative when its `none` twin is reported. No other exclusion.

## Methods

1. Seed 0 run, primary: `cd <workspace>/toolkit && python3 -m prt heavy -- ./environment/.venv/bin/python ./scripts/run_odgen.py --mode eval --name eval-seed0 --seed 0`
2. Seed 1 run, nondeterminism check: the same with `--name eval-seed1 --seed 1`.
3. Analysis, per run: `environment/.venv/bin/python scripts/analyze.py results/runs/<name>/detections.json --out results/runs/<name>/analysis.json`
- Fixed parameters: ODGen flags `-t path_traversal -maq --timeout 120` (the artifact script's settings), one ODGen process per program, a process limit of 4 times 120 plus 60 s, PYTHONHASHSEED set per run, an environment holding only PATH, HOME, LANG and PYTHONHASHSEED.
- The runner refuses to start in eval mode unless `results/freeze.json` exists and every sealed file is unchanged, refuses to reuse a run directory, writes one gzip receipt per ODGen call and one JSONL progress line per program.
- A program counts as reported when its `logs/succ.log` contains "is detected in".

## Control

- Positive control: the unguarded twin of the same template. A template whose unguarded twin is not reported carries no information about guards and is left out of the primary endpoint.
- Negative control and mechanism check: the constant `true` twin in if/else form, where the read is unreachable and the condition is a constant ODGen states it computes.
- Strongest equally informed comparator: none run at quick depth. A second analyzer on the same 120 programs is listed under Unrun.

## Primary endpoint

The prefix-guard report rate: informative templates whose prefix twin is reported, divided by informative templates. Numerical target for H1: rate of at least 0.8 with the exact 95% interval lower bound above 0.5 (verdict "guard-blind"), on at least 20 informative templates.

## Analysis plan

- Independent unit: the template. The 5 twins of a template are paired observations of one unit.
- Clustering: templates fall in 3 path families of 8. Three clusters are too few for a cluster bootstrap, so the rate is also reported per family; if the families disagree in direction (one family at or below 2 of 8 while another is at or above 6 of 8), the verdict is limited to the families that agree and labelled heterogeneous.
- Minimum detectable effect and sample size: a true rate of 0.8 against a null of 0.5 (difference 0.3) is detected with power 0.804 at 20 informative templates (exact binomial, `analyze.power`); 18 gives 0.716. Precision floor: 20 informative templates. Below it the result is inconclusive, never favourable.
- Method: Clopper-Pearson exact 95% interval. Verdict guard-blind if the lower bound is above 0.5, guard-aware if the upper bound is below 0.5, inconclusive otherwise.
- Equivalence margin for a tie with the unguarded twin: 0.2. With the unguarded rate equal to 1 by the inclusion rule, a tie means the lower bound is at or above 0.8.
- Paired guard comparisons (secondary): prefix against dotdot and prefix against basename, exact McNemar test. Discordant-pair floor: 6 (6 discordant pairs in one direction give p = 0.031); with fewer, the comparison is inconclusive. The two p-values are Holm-adjusted.
- Seeds: PYTHONHASHSEED 0 for the primary analysis and 1 for the nondeterminism check. The primary conclusion must hold under both seeds; if the verdicts differ, the result is inconclusive.

## Secondary measures

- Report rates for dotdot, basename and constant twins, split by guard style, with exact intervals (descriptive).
- Constant twin with early return, split by location: the development slice reported 4 of 4, which suggests early return does not stop interpretation; exploratory, since it was seen before the seal.
- Per-program ODGen seconds and exit codes.
- Decision flips between the seed 0 and seed 1 runs, out of 120.

## Costs

- CPU: about 1.1 to 1.5 s per program on the development slice, so about 3 minutes per run of 120 programs and 6 minutes for both seeds, through `prt heavy`.
- Disk: about 25 MB per run (the development run of 40 programs used 8 MB).
- No network, no paid service, no model inference.

## Rerun tolerance

- A clean rerun with seed 0 must reproduce all 120 detection decisions (0 flips allowed). Run times may differ by any amount.
- Seed 1 flips are reported as nondeterminism, not as failure, unless they change the primary verdict (then inconclusive, per the analysis plan).

## Failure handling

- An ODGen exit code other than 0, or a process timeout, counts the program as not reported, and the program is listed by name.
- If more than 2 of 120 programs error, the run is marked failed. It is kept with its logs, the correction goes in `AMENDMENT-1.md`, and a new run directory is used. Results are never overwritten.
- If fewer than 20 templates pass the positive control, the primary verdict is inconclusive and no design change is made after seeing outcomes; any follow-up is labelled exploratory.

## Validation scope

- A separately written validator recomputes every detection from the `logs/succ.log` files and the receipts, and recomputes the primary rate and interval from `detections.json` without importing the runner or the analysis script.
- Not validated: whether each reported path in ODGen's logs is the read the guard protects, and whether the authored programs are representative of real npm servers. Results describe ODGen at this commit on these 24 templates.

## Unrun

- Both evaluation runs (seed 0 and seed 1) and their analyses.
- A second analyzer on the same 120 programs as an equally informed comparator.
- Guarded variants of real packages from the authors' list.
- The other 27 path traversal packages, the 13 XSS and 24 IPT packages, the authors' Google Drive zip, and the 30 s timeout setting from the paper text.
