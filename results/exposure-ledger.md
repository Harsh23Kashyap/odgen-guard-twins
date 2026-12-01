# Exposure ledger

What any agent saw before the seal. Anything changed after seeing evaluation outcomes would be labelled exploratory; no evaluation outcome has been seen.

| Date | What was run or viewed | Set | Outcome seen | Effect on the design |
|---|---|---|---|---|
| 2026-12-01 | ODGen smoke test, 1 authored program (`results/dev/smoke/`) | development (dotprefix path family) | reported | confirmed the runner path works |
| 2026-12-01 | ODGen on 40 authored programs (`results/dev/dev-seed0/`) | development: 8 dotprefix templates times 5 twins | 36 of 40 reported; prefix 8 of 8, dotdot 8 of 8, basename 8 of 8, constant guard 4 of 4 with early return and 0 of 4 in if/else form | the constant if/else twin became the mechanism check; the early-return result is recorded as exploratory |
| 2026-12-01 | ODGen on 3 real npm packages (`results/baseline/`) | baseline slice from the authors' list | 3 of 3 reported | baseline verdict only; real packages are not in the evaluation cohort |
| 2026-12-01 | Text of one evaluation program printed to the terminal (join path, readfile, early return, helper, prefix guard) while checking the generator | evaluation, source text only | none; it was not analyzed | none |
| 2026-12-01 | Unit tests build every evaluation program as a string and check its text | evaluation, source text only | none; no ODGen run | none |
| 2026-12-01 | The first 3 pytest runs wrote one evaluation program (join, readfile, early return, inline, no guard) to a pytest temporary directory outside the package; it was never analyzed | evaluation, source text only | none | the test now writes a development template, and tests run with `--basetemp results/dev/pytest-tmp` |
| 2026-12-01, after the seal (19:13 to 19:20) | Sealed evaluation runs `results/runs/eval-seed0/` and `results/runs/eval-seed1/`, 120 programs each | evaluation cohort | 108 of 120 reported per seed; prefix 24 of 24 informative templates; constant if/else 0 of 12 | none; outcomes were first seen after the seal at 19:11 |

No evaluation program has been passed to ODGen before the seal.
