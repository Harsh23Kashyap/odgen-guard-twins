# Unslop review

Checklist: the signs list in unslop by Damir Sokolovsky (CC BY 4.0, commit 620163e). Screens judged: qa/screenshots/desktop-home.png from QA run 2, and one composite of strips from phone-text-250.png and tablet-text-200.png from QA run 3 (4 strips of the phone page at offsets 0, 8272, 16545 and 24817 px, plus the top 1800 px of the tablet page). That is 3 image views in all, the stage limit. The final screenshots of QA run 4 were not opened as images; they were checked by size and by a band comparison, described below.

## Direction

- Product: a study page that lets a security reader check whether a traversal guard changes ODGen's verdict, program by program.
- Character: exact, annotated, unhurried.
- World: a printed source listing marked with a ballpoint pen.
- Moment: the program listing with its gutter line, on the first screen and in the bench.
- Signature: the taint wire, solid ballpoint blue when ODGen reported the program, dashed grey when it did not.

## Signs found and what changed

Surfaces and color
- No gradients, glows, blobs or neon borders were present. Borders are hairlines at 10% of the ink.
- Accent spread (found on the desktop screenshot): on the bench screen the ballpoint blue marked the wire, the verdict word, the checked twin, the current row of the twin list and the download button. The checked twin and the current row now use the ink colour; the blue stays on the wire, the reported verdict, the prefix bar, the first-screen figure and the two primary actions.

Type
- Headings at weight 500, no uppercase tracked labels, no italic (the cited title is set upright).
- Code was hyphenated by the paragraph hyphenation rule (`parse-Int` on the desktop screenshot). Code now has `hyphens: none`.
- Figures and counts use Menlo with tabular figures in one format, "24 of 24".

Icons
- None used, so none to fix.

Spacing
- Three values were off the 4 px grid (6, 10 and 14 px paddings in the twin list, the action button and the twin buttons). They are now 8 or 12 and 16 px.

Copy
- No exclamation marks, hype words or greetings. Labels and buttons have no trailing period.
- The template select showed a truncated 100-character option. Options are now the template id, with the plain description on a line under the select.
- The "Rejects .." label now reads `Rejects ".."`.

Components
- One chart, one series, neutral bars with the accent on the prefix bar only. No pills or badges.
- The disclosures had lost their open/closed marker because the summary was a flex box. Summaries are list items again, with the native marker.

Landing and hero
- Split layout: question, the paper's statement, finding and control on the left, the saved program on the right, one primary action.

Visuals and motion
- The only visual is the program listing itself. Motion is one user-started step-through with Pause; it is hidden under reduced motion and pauses on a hidden tab. Transitions are colour only.

## Enlarged text

- QA run 3 passed every check, but the phone 250% page was 33,090 px tall, and the composite showed the masthead and the method paragraph a second time at 16,545 and 24,817 px. The page has one of each, so the repeat comes from the capture, which points to Chromium's 16,384 px capture limit. Either way the screenshot did not read cleanly.
- Fixes: the listings keep each source line whole and scroll sideways inside their labelled region once the container is narrower than 26 em (enlarged text and phones), instead of wrapping code at about 9 characters a line; the halves keep one short paragraph per heading, and the methods, limits and checks sit in the closed disclosures; headings shrink with the viewport; phone side padding is 16 px; body line height is 1.4.
- Result in QA run 4: phone 250% page 15,801 px and tablet 200% page 7,817 px, both captured in one piece. A band comparison found no 600 px band equal to the top band in either image. QA run 4: 41 of 41 checks passed, including no overflow and no squeezed column at 200% and 250%.

## Not fixed

- The status line "Saved results loaded" stays visible above the first-screen listing. Hiding it after load would move the listing and add layout shift.
