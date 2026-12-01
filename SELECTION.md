# Paper selection: Yinzhi Cao, Johns Hopkins

Checked 2026-12-01 at quick depth (Harsh, 1 Dec): at most 2 shortlisted papers, and the first that passes the feasibility gate is taken.


- The professor did not name or offer a paper; the recorded reply covers MS admission only.
- Shortlist order: candidate 1 is the group's general Node.js detection framework; candidate 2 is the earlier tool by the same group that covers prototype pollution only.

## Candidate 1: Mining Node.js Vulnerabilities via Object Dependence Graph and Query

- Venue and year: 31st USENIX Security Symposium, 2022, proceedings pages 143 to 160.
- Authors and affiliations, from the PDF title block: Song Li (Johns Hopkins University), Mingqing Kang (Johns Hopkins University), Jianwei Hou (Johns Hopkins University/Renmin University of China; a footnote says she contributed while visiting JHU), Yinzhi Cao (Johns Hopkins University). Professor's position: last author of 4. The homepage lists the paper with the same four authors and the badges "Artifacts Available, Artifacts Functional, Results Reproduced".
- Open-access PDF: https://www.usenix.org/system/files/sec22-li-song.pdf (19 pages, sha256 b97cb801e7c872e926460ec4913f76f83c62f977c38f46717d6620e6c0095365).
- Code: https://github.com/Song-Li/ODGen at commit c5157ee9f560a93364708ff2276dba71d1967cc3 (2023-07-06).
- Code license: the repository has no LICENSE file. LICENSE, LICENSE.md and LICENSE.txt return HTTP 404 on raw.githubusercontent.com, and a depth-1 clone holds no license file. README_for_AE_reviewers.md says "The license of the source code is GPL-2.0." Handling: treated as unlicensed for public files. The clone stays in `private/third_party/ODGen`, and public files reimplement any mechanism they need.
- Data: the authors' zero-day package set as a zip on Google Drive, linked from README_for_AE_reviewers.md (no license stated; not downloaded yet). The same packages exist as public npm versions listed in paper Tables 12 to 17, each under its own npm license (not checked). The repository's `lists/` folder has 181 lines over six files, including 30 path traversal, 13 XSS and 24 internal property tampering (IPT) entries.

### Feasibility gate, candidate 1

| Check | Result | Evidence |
|---|---|---|
| Authorship | pass | last author; all 4 authors list Johns Hopkins University |
| Access | pass | open-access PDF from usenix.org, HTTP 200 |
| Artifact | pass, private use only | Python and JavaScript. `install.sh` runs `npm i` in `src/esprima`, installs Babel and mocha with npm, and installs `requirements.txt` with pip (func_timeout, networkx, sty==1.0.0rc0, tqdm, pysimplegui, flask, tinydb). Nothing compiles from source. No .py file imports PySimpleGUI, so it can be left out. The Docker image is not used. |
| Data | pass | public zip and public npm versions. The authors' artifact table lists 2 of 80 command injection and 4 of 14 code execution packages as unpublished from npm, and 0 for path traversal, XSS and IPT. |
| Compute fit | pass, on the authors' estimate | CPU-only static analysis. The artifact table estimates about 5 min for path traversal, 1 min for XSS and 3 min for IPT with `--parallel 24` on the authors' machine. Laptop run time: unrun. |
| Scale | pass | detection is per package, so the 67-package subset (30 path traversal, 13 XSS, 24 IPT) tests the RQ2 detection claim without the 300K-package crawl |
| Safety | pass | the tool reads saved package source offline; no live site or service is contacted |

Gate result: pass.

### Substance scores, candidate 1

- Scientific value 24/30: one graph structure and its queries cover six vulnerability types; 180 true positives out of 264 manually checked reports, with 70 CVEs (Table 5).
- Centrality 22/25: the homepage bio's first research focus is "the security and privacy of the Web, smartphones, and machine learning using program analysis techniques", and this is the group's general JavaScript analysis framework.
- Headroom 14/20: the stated limits give testable gaps. Built-in functions are modeled only when more than 5% of packages use them; the sanitizer list is manual (the code's list is `['parseInt']`); 42 of 67 legacy-CVE false negatives are timeouts (Table 10); the false positive share is 84/264 = 32% (Table 7).
- Scale invariance 12/15: per-package detection carries over to a 67-package subset; the 2,964 reports from the 300K crawl are out of reach.
- Application and fit 8/10: web security is Harsh's area, and offline analysis of saved code fits the no-live-target rule.
- Total: 80/100.

## Candidate 2: Detecting Node.js Prototype Pollution Vulnerabilities via Object Lookup Analysis

- Venue: ESEC/FSE 2021. Authors per the homepage: Song Li, Mingqing Kang, Jianwei Hou, and Yinzhi Cao (last author). Code link on the homepage: https://github.com/Song-Li/ObjLupAnsys
- Not gated: candidate 1 passed first, so this paper's PDF, license and data were not checked, and it has no scores.

## Chosen paper

Chosen paper: Mining Node.js Vulnerabilities via Object Dependence Graph and Query (USENIX Security 2022).

Why it won: it is the first shortlisted paper to pass the gate. The code installs with pip and npm, the data are public package versions, and the result to reproduce is a detection count, not a timing measurement.

Reproduction target: RQ2 re-detection of the authors' true-positive packages for three types: 30 path traversal, 13 XSS and 24 IPT packages (Table 5 TP column; Tables 15 to 17). The authors' artifact table expects 30 of 30, 12 to 13 of 13, and 23 to 24 of 24. Caveat: with no LICENSE file, the code stays in `private/`.
