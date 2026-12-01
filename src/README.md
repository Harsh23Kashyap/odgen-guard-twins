# src

`variants.py` writes the authored Node.js file servers. 3 path expressions (concat, join, joinslash), 2 reads (`fs.readFile`, `fs.createReadStream(...).pipe(res)`), 2 guard styles (early_return, else_block) and 2 locations (inline, helper) give 24 templates. Each template has 5 twins that differ only in the guard: none, prefix (`file.indexOf(root + path.sep) !== 0`), dotdot (`req.url.indexOf('..') !== -1`), basename (`path.basename(req.url)`) and constant (`true`). A blocked request gets status 403.

The `dotprefix` path is the development family and is not part of the sealed cohort.

`variants.py` is sealed in results/freeze.json. Do not edit it: `scripts/run_odgen.py --mode eval` refuses to start if any sealed file changed.
