# Substance

## What an expert learns

On 24 authored file-server templates, a traversal check that blocks the attack (prefix check, `..` rejection or `path.basename`) never changed ODGen's path traversal verdict (24 of 24 each), while a constant `true` guard in if/else form removed it (0 of 12), so on servers of this shape ODGen's report does not tell a patched server from an unpatched one.

## Strongest objection

The programs are ours and small: 24 templates from 3 path families, each with one read, written to isolate the guard. Real servers spread the check and the read across modules, and the authors' own false positive analysis already names unsolvable constraints as the cause of 10 of 10 checked path traversal false positives. So the study may only measure, on toy code, a limit the paper already states. Two gaps keep the objection open: we did not check that each reported path is the guarded read, and no second analyzer ran on the same 120 programs, so the result cannot say whether guard blindness is specific to ODGen.

## Auditor verdict

Accept. Written by the auditor on 2026-12-01 at quick depth. The result is narrow and stated as narrow: one analyzer, 24 authored templates, 120 programs. It holds up on the points I checked. All 17 claims resolve to their evidence. The control separates the two cases: 24 of 24 for the prefix twin against 0 of 12 for the constant if/else twin. The verdict is the same under seed 0, seed 1 and a clean rerun (0 of 120 flips each). Table 8 on page 11 and Section 7 on page 13 of the paper say what the claims cite. The objection above stands. The site says "authored" on the first screen and gives the full limit in the Methods and limits disclosure, and the email states it in the paragraph with the result. I accept the package as a controlled measurement of a limit the paper states, not as new evidence about real servers. Real servers would need guarded variants of real packages and a second analyzer, and both are listed as unrun.
