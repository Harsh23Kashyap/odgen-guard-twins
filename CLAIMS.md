# Claims

Every sentence and number meant for the site or the email, with its evidence label and pointer. The machine-readable copy is claims.json, and the two lists match one to one. Pointers are relative to the package root. A `#` part is a JSON pointer, where `~1` stands for `/`.

| ID | Claim | Label | Evidence |
|---|---|---|---|
| C1 | ODGen still reported path traversal after a prefix check that blocks traversal: the prefix-guarded twin was reported in 24 of 24 informative templates, rate 1.0, exact 95% interval 0.858 to 1.0. | clean rerun | results/runs/eval-seed0/analysis.json#/primary; results/rerun.json#/runs/eval-seed0-rerun/primary; results/extension-validation.json#/recomputed/primary |
| C2 | The precision floor of 20 informative templates was met: 24 of 24 templates were informative. | clean rerun | results/runs/eval-seed0/analysis.json#/informative; PROTOCOL.md |
| C3 | The lower bound 0.858 is at or above 0.8, so the prefix twin ties the unguarded twin under the sealed margin of 0.2. | clean rerun | results/runs/eval-seed0/analysis.json#/primary/tie_with_unguarded; PROTOCOL.md |
| C4 | By path family: concat 8 of 8, join 8 of 8, joinslash 8 of 8. | clean rerun | results/runs/eval-seed0/analysis.json#/primary/by_family |
| C5 | Positive control: the unguarded twin was reported in 24 of 24 templates. | clean rerun | results/extension-validation.json#/recomputed/per_guard/eval-seed0/none |
| C6 | Negative control: with a constant true guard in if/else form, where the read cannot run, ODGen reported 0 of 12 programs (exact 95% interval 0 to 0.265). | clean rerun | results/runs/eval-seed0/analysis.json#/by_guard_and_style/constant~1else_block |
| C7 | The '..' check was reported in 24 of 24 templates, and replacing req.url with path.basename(req.url) was reported in 24 of 24. | clean rerun | results/runs/eval-seed0/analysis.json#/by_guard_and_style |
| C8 | Both paired guard comparisons had 0 discordant pairs, below the floor of 6, so they are inconclusive (exact McNemar p = 1.0, Holm-adjusted 1.0). | clean rerun | results/runs/eval-seed0/analysis.json#/paired |
| C9 | Exploratory: a constant true guard that ends in return was reported in 12 of 12 programs, a pattern first seen on the development slice (4 of 4) before the seal. | clean rerun | results/runs/eval-seed0/analysis.json#/by_guard_and_style/constant~1early_return; results/exposure-ledger.md |
| C10 | Per run, 108 of 120 programs were reported, with 0 nonzero exits and 0 timeouts; ODGen took 0.902 to 1.832 s per program under seed 0 (median 1.248 s). | actual local execution | results/extension-run.json#/runs/0; results/runs/eval-seed0/detections.json |
| C11 | The cohort is 24 authored templates (3 path families, 2 read styles, 2 guard styles, 2 locations), each with 5 guard twins, 120 programs in all. | locally frozen | PROTOCOL.md; results/freeze.json |
| C12 | 0 of 120 decisions changed between PYTHONHASHSEED 0 and 1. | separately implemented local validation | results/extension-run.json#/seed_flips |
| C13 | A separately written validator passed 33 of 33 checks and rejected 11 of 11 planted corruptions. | separately implemented local validation | results/extension-validation.json#/checks; results/extension-validation.json#/corruption_tests |
| C14 | A clean rerun of seed 0 reproduced all 120 detection decisions (0 flipped) and a byte-identical analysis.json. | clean rerun | results/rerun.json#/runs/eval-seed0-rerun |
| C15 | Baseline: ODGen reported 3 of 3 real path traversal packages from the authors' list at a 120 s timeout; the artifact expects 30 of 30 for the full list. | actual local execution | results/baseline/pt-slice-seed0-attempt2/detections.json; BASELINE_FIDELITY.md |
| C16 | The paper itself says path sensitivity is partial (Section 7, page 13) and attributes 10 of 10 checked path traversal false positives to unsolvable constraints (Table 8, page 11); the result agrees with it. | clean rerun (measured part only) | GAP.md; results/runs/eval-seed0/analysis.json#/mechanism |
| C17 | Not run: the seed 1 clean rerun, a second analyzer on the same 120 programs, guarded variants of real packages, the other 27 path traversal packages, the 13 XSS and 24 IPT packages, the authors' dataset zip and the 30 s timeout from the paper text. | unrun | results/rerun.json#/environment; PROTOCOL.md |

## Notes on labels

- C1 to C9 and C14 carry `clean rerun` because the seed 0 rerun reproduced all 120 decisions and analysis.json exactly. Seed 1 has no clean rerun, so the seed comparison in C12 stays at `separately implemented local validation`.
- C16 mixes a measurement with citations. The section, table, page and 10 of 10 figures come from the paper (https://www.usenix.org/system/files/sec22-li-song.pdf), not from this package's runs.
- Each claim in C1 to C14 is limited to ODGen at commit c5157ee9f560a93364708ff2276dba71d1967cc3 on these 120 authored programs. Whether each reported path is the read the guard protects was not checked.
