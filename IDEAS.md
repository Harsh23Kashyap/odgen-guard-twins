# Ideas

## Candidates

1. Guard sensitivity on authored twins (chosen). Generate small Node.js file servers that differ only in the check placed before the file read: none, a prefix check on the normalized path, a `..` rejection, `path.basename`, and a constant `true` guard. Measure how often ODGen still reports the guarded twin when it reports the unguarded one. Cost: 120 programs at about 1.5 s each.
2. Timeout setting. The paper text uses a 30 s timeout (page 9) while the artifact scripts pass 120 s. Run the 30 path traversal, 13 XSS and 24 IPT true positive packages at both settings and count paired misses. Timeouts caused 42 of 67 legacy misses (Table 10), so a shorter limit could lose detections. Cost: 67 packages twice; baseline packages took 1.5 s, 54 s and 81 s.
3. Run-to-run variation. The artifact README says the order of testing functions is randomized and a run may miss packages. Repeat the true positive set under 5 PYTHONHASHSEED values and report per-package detection frequency. Cost: 5 times candidate 2's single setting.

## Novelty check

Not searched (quick depth). The closest paper already met in the reading is this paper's own RQ3 false positive analysis (Section 6.3, Tables 7 and 8), which counts causes such as unsolvable constraints on reports from the wild rather than on paired guarded and unguarded code. No later work was looked up, so candidate 1 may already exist in the literature.

## Chosen hypothesis

H1: ODGen's path traversal query reports a file server whose read is guarded by a path check that blocks traversal at nearly the same rate as the unguarded twin (report rate of the prefix-guarded twin at least 0.8 among templates whose unguarded twin is reported), because a condition on a tainted, non-enumerable string is not solved and both branches are interpreted.

Mechanism link and outcomes that can be told apart:

- A: prefix twin reported (interval above 0.5) and the constant `true` guard in if/else form not reported in any informative template. ODGen solves constant conditions but not the tainted one, which supports the unsolvable-condition explanation.
- B: prefix twin not reported (interval below 0.5). ODGen honors the guard and H1 is refuted.
- C: prefix twin reported and the constant if/else guard also reported. ODGen ignores branch conditions on this path altogether, so the stated mechanism is wrong even though the report rate matches H1.
