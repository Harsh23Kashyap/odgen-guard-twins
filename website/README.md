# Guard twins for ODGen: the site

A static page for this study: the question, the paper's method and stated limit, the small reproduction, the guard-twin extension, one chart of programs reported by guard, and a bench where a visitor opens any of the 120 programs, reads its evidence, compares two twins and downloads the comparison.

- `build/project_data.py` writes `public/data.json` from results/ only, after checking that results/extension-validation.json passed, that its file hashes still match and that the clean rerun matched.
- `build/check_projection.py` reads the raw run files again and compares every projected field (claims, 120 programs, chart bars).
- `tools/check_export.py <file>` accepts a downloaded comparison only if its data hash names the served data and every verdict matches the raw detections of seed 0, seed 1 and the clean rerun.
- `claims-allow.txt` lists the two numbers on the page that are not measurements (the paper's year and the CC BY version).

Build and check, from this folder: `npm ci`, `npm run build`, `npm run check`. QA, from the toolkit: `cd qa && node qa.mjs <package>`. The design contract is UI-SPEC.md; the visual review is UNSLOP_REVIEW.md.
