# Gap analysis

Paper: Song Li, Mingqing Kang, Jianwei Hou, Yinzhi Cao. "Mining Node.js Vulnerabilities via Object Dependence Graph and Query." USENIX Security 2022 (https://www.usenix.org/system/files/sec22-li-song.pdf). Code: https://github.com/Song-Li/ODGen at commit c5157ee9f560a93364708ff2276dba71d1967cc3. Page numbers below are PDF pages of the 19-page file.

## Demonstrated

- The Object Dependence Graph puts JavaScript objects at the nodes and links them to the AST nodes that define or look them up. ODGen builds it by abstract interpretation and finds six vulnerability types with graph queries (pages 3 and 8, Table 3).
- On 300K npm packages crawled on 2020-02-25, ODGen produced 2,964 reports. The authors checked 264 by hand and confirmed 180 as true positives by building a working exploit against a local deployment; 70 received CVEs (Table 5, page 10). For path traversal: 109 reports, 40 checked, 30 true positives, 10 false positives.
- False positive share among checked reports: 84 of 264 (32%) for ODGen, against 15 of 20 (75%) for JSJoern and 16 of 20 (80%) for JSTap-vul on their top 20 packages by weekly downloads (Tables 7 and 8, pages 10 and 11).
- On a legacy CVE benchmark of 256 vulnerabilities in five types, ODGen found 189 and missed 67; 42 of the 67 misses were timeouts and 25 were unmodeled functions (Tables 9 and 10, page 12).
- Assumptions stated in Section 7 (page 13): built-in functions and AST features are modeled only when more than 5% of packages use them; the sanitizer list is written by hand (the code's list is `['parseInt']`); path sensitivity is partial, so only constant or enumerable boolean, string and integer values are computed and both branches run otherwise.

## Reproducible here

- Per-package detection on public npm versions of the listed packages, with the authors' command (`-t path_traversal -maq --timeout 120`). The development-slice baseline reported 3 of 3 path traversal packages (BASELINE_FIDELITY.md).
- One of the first 4 listed path traversal packages, 1997server@1.3.0, is no longer on the npm registry (HTTP 404 on 2026-12-01). The authors' Google Drive zip, which may hold a copy, was not downloaded.
- Not reproducible here: the 300K-package crawl, the manual exploit checks behind the true positive labels, and the authors' 192 GB Xeon server timings.
- ODGen runs on authored programs in about 1.1 to 1.5 s each on this laptop (40 development programs, results/dev/dev-seed0), so controlled program pairs are cheap.

## Weakness

- Table 8 (page 11) attributes all 10 of 10 path traversal false positives to unsolvable constraints, and 21 of 22 IPT false positives to the same cause. The paper reports these causes for reports found in the wild; it does not test whether a check that blocks traversal changes ODGen's verdict on otherwise identical code.
- With a manual sanitizer list of one entry and partial path sensitivity, a server that is fixed by a prefix check or a `..` rejection may still be reported. That matters for anyone using ODGen to confirm that a patch removed the flaw.
- Development-slice observation, exploratory: with a constant `if (true)` guard that ends in `return`, ODGen still reported 4 of 4 development programs; with the same constant guard in an if/else form it reported 0 of 4. Early return inside a branch may not stop the interpretation of the statements after it.

## Prior work

- The paper itself gives the observational evidence (Table 8 cause counts; Section 7 limits). It does not run guarded and unguarded versions of the same code.
- Later work was not searched (quick depth). The closest work met in the reading is the paper's own false positive analysis in Section 6.3 (RQ3). Baseline tools named in Table 9 (Synode-det, Nodest, NodeJsScan, JSJoern, JSTap-vul) were not read.

## Outcomes

- Useful: on at least 20 informative templates (unguarded twin reported), the exact 95% interval for the prefix-guard report rate excludes 0.5 in either direction, and the constant-guard check in if/else form says whether the reason is an unsolved condition or branch conditions being ignored.
- Tie: the guarded report rate is within 0.2 of the unguarded rate (interval lower bound at or above 0.8), meaning the guard has no measurable effect. This is the outcome H1 predicts.
- Inconclusive: fewer than 20 informative templates, or an interval that contains 0.5.
- Failure: ODGen errors on more than 2 of the 120 evaluation programs, or the run cannot be completed under the sealed code.
