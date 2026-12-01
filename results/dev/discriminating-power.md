# Discriminating-power check

Development slice: 8 templates of the dotprefix path family (not in the evaluation cohort), 5 twins each, seed 0, `--timeout 120`.

## Paper's ordering at our scale

The unguarded twin was reported in 8 of 8 templates, so the positive control works and the paper's claim that ODGen reports a simple file server whose read path comes from `req.url` holds on our programs. The constant `true` guard in if/else form was reported in 0 of 4, so the design can show a non-report as well as a report.

## Calculation

Decision rule: the exact (Clopper-Pearson) 95% interval for the prefix-guard report rate must exclude 0.5. Chance of a resolved verdict when the true rate is 0.8 (or 0.2), computed by `scripts/analyze.py power()`:

| Informative templates | 12 | 16 | 18 | 20 | 24 |
|---|---|---|---|---|---|
| Power | 0.558 | 0.598 | 0.716 | 0.804 | 0.811 |

20 informative templates is the smallest count with power of at least 0.80, so it is the precision floor. The evaluation grid has 24 templates (3 path families, 2 reads, 2 guard styles, 2 locations), the smallest balanced grid at or above 20, which leaves room for 4 templates to fail the positive control. If every informative twin is reported, 24 of 24 gives an interval of 0.858 to 1.

## Design change before the seal

The dev slice showed that a constant `true` guard followed by `return` is still reported (4 of 4). A constant guard can therefore test the mechanism only in if/else form, so the mechanism check uses the if/else twins (12 of the 24 templates) and the early-return result is kept as an exploratory secondary measure.
