# Baseline fidelity

Written on 2026-12-01 before the baseline ran. The Verdict section is appended after the run.

## Reported

- Paper, Table 5 (page 10): 30 path traversal true positives among the zero-day reports. Appendix Table 15 (page 19) lists the 30 packages.
- Artifact reproduction table in README_for_AE_reviewers.md (commit c5157ee9f560a93364708ff2276dba71d1967cc3): of 30 path traversal packages, 0 are unpublished from npm and 30 are expected to be detected by `scripts/path_traversal.sh`, which runs `odgen.py -t path_traversal -maq --list ./lists/path_traversal.list --timeout 120 --parallel 24`.
- The authors release no per-package logs or graphs, so there is no released output to replay. This baseline is the smallest run that shows the reported result: ODGen reports a path traversal in the first 3 of the 30 listed packages, on a development slice only.

## Ours

- Slice: the first 3 lines of `lists/path_traversal.list`: 1997server@1.3.0, rollup-plugin-serve-favicon@0.4.7, rollup-plugin-dev-server@0.4.3. The other 27 are not run before the seal.
- Slice change before any ODGen run on real packages (2026-12-01): `npm pack 1997server@1.3.0` failed with ETARGET and `npm view 1997server versions` returned 404, so the package is no longer on the public registry. It is recorded as unavailable, not as a miss, and the 4th list line, entryhttp@1.0.0, takes its place. Tarball sha256: rollup-plugin-serve-favicon-0.4.7.tgz 1039bf529a0f3e14c8aca963c774fe89a00177bf1cec77bcf0554e9f76eab89d, rollup-plugin-dev-server-0.4.3.tgz 0c84e8f13f3cd1c6e1e572f38b210cc30f18fb7d009684e0aa3d86be1e4424fd, entryhttp-1.0.0.tgz abb0844f3ffb57c11058303fbb345c5226bc880d836bbdda1223966ff6e62d50.
- Package source: the public npm tarball of each exact version, fetched with `npm pack` (no install scripts run) into the shared cache, not the authors' Google Drive zip. The tarballs carry no `node_modules`, so required third-party modules are absent; the zip's contents were not checked, so whether it holds `node_modules` is unknown.
- Same command and flags as the artifact script (`-t path_traversal -maq --timeout 120`), one ODGen process per package, no `--parallel` and no `screen`.
- Python 3.10.20 with networkx 2.8.8, func-timeout 4.3.5, sty 1.0.0rc0, tqdm 4.67.1 (versions chosen by us; the artifact pins only sty). Node.js 24.18.0 with esprima 4.0.1 for the parser. pysimplegui, flask and tinydb are not installed; no file on the run path imports them.
- Machine: Apple silicon laptop with 14 cores, not the authors' Xeon E5-2690 v4 server.
- Environment: the runner passes ODGen an explicit environment holding only PATH, HOME, LANG and PYTHONHASHSEED=0 (the same effect as `env -i`), so no credentials reach the process.

## Tolerance

- Expected: 3 of 3 packages reported, matching the artifact's 30 of 30.
- Within tolerance: 3 of 3, or 2 of 3 when the miss is explained in its receipt by a timeout or a missing module, since the setting differs from the authors' in package source and machine.
- Outside tolerance: 1 or 0 of 3, or any crash of ODGen itself. Decision in that case: record the discrepancy, try the authors' zip for the missed package, and do not seal a design that depends on ODGen detecting real packages.

## Verdict

Filled 2026-12-01 after the run in `results/baseline/pt-slice-seed0-attempt2/` (detections.json, progress.jsonl, one gzip receipt per package).

| Package | Reported | Exit code | Timed out | Seconds |
|---|---|---|---|---|
| rollup-plugin-serve-favicon@0.4.7 | yes | 0 | no | 81.2 |
| rollup-plugin-dev-server@0.4.3 | yes | 0 | no | 54.3 |
| entryhttp@1.0.0 | yes | 0 | no | 1.5 |

- Result: 3 of 3 reported, against an expected 3 of 3. Within tolerance. Evidence label: actual local execution, development slice only.
- Attempt 1 (`results/baseline/pt-slice-seed0/`) crashed in our receipt code after ODGen's first process exited, before any record was written; it is kept with FAILED.txt and is not counted.
- Not shown by this baseline: the other 27 path traversal packages, the 13 XSS and 24 IPT packages, the authors' zip, and the 30 s timeout setting. A miss rate below 1 in 3 cannot be ruled out from 3 packages.
