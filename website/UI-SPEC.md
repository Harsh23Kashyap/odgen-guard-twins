# UI spec: guard twins for ODGen

Written before any page code. The research object is a small Node.js file server: a request path goes into a file read, and a guard line may sit between them. ODGen either writes "path_traversal is detected" for that program or it does not. The page is built around that listing and that verdict.

## Audience and job

- A security or program analysis reader (the paper's authors among them) who has two minutes. They need the question, what the paper showed, what we reproduced, what the guard twins measured, and one program they can read line by line.
- A careful reader who wants to check us: pick any of the 24 templates, see each of the 5 twins with its source and its verdict under seed 0, seed 1 and the clean rerun, compare two twins and download the comparison with its provenance.

## Direction

- Character: exact, annotated, unhurried.
- World: a printed source listing on an auditor's desk, marked with a ballpoint pen.
- Moment: the saved listing on the first screen and in the bench, with the pen line in its gutter.
- Signature: the taint wire. A ballpoint blue line in the listing gutter runs from the line that reads `req.url` to the line that opens the file. It is solid when ODGen reported the program and dashed grey when it did not. It shows the flow the template plants; it does not claim to be the path ODGen walked (we did not check that).

## Type pairing

- Charter for headings and text (fallback Georgia, serif): a reading face for a page that is mostly argument.
- Menlo for source lines, verdicts and figures (fallback ui-monospace, Consolas, monospace), tabular figures.
- Avenir Next for small labels and controls (fallback Helvetica Neue, Arial, sans-serif).
- System fonts only, so nothing loads late and nothing shifts. Sizes: 15, 17, 20, 26 and 34 px at 100% text; weights 400 and 500, 600 only for the verdict word.

## Palette and contrast

Light: paper #fbfaf7, listing panel #f1f0eb, ink #1c1e22, secondary #474b54, muted #5a5f69, ballpoint #0a43ff, neutral bar #7a7f89. Dark: #111317, panel #1a1d23, ink #e9eaee, secondary #b9bdc6, muted #a0a5ae, ballpoint #8ea6ff, neutral bar #858a94. Every text pair is at least 4.5 to 1 and every line or bar pair at least 3 to 1; the exact ratios are in palette.json and checked by `python3 -m prt contrast`. The ballpoint is the only hue. It marks the wire, the reported verdict, the primary bar in the chart and the one primary action, nothing else.

## Spacing

4 px grid: 4, 8, 12, 16, 24, 32, 48, 64. Listing rows share one line height. Space inside a group is smaller than space between groups. Page edge 24 px on phones, 32 px from tablet up, content capped at 1200 px.

## Layout archetype

Listing-margin split. First screen: the question, the paper's own statement, our finding with its denominator, the control and one action on the left; on the right one saved program, the prefix twin of join-readfile-else_block-inline, drawn as a listing with the taint wire and a verdict note in the margin. Below: the paper half beside our half, each under a heading that names its own setting; one measured chart (programs reported by guard twin, seed 0); the twin bench (template list, twin switch, listing with evidence, compare, step-through, export); then closed disclosures. Everything stacks in reading order on phones and at 200% and 250% text.

## Signature visualisation

The listing gutter is a 24 px column. The wire starts at the `req.url` line and ends at the `fs.readFile` or `fs.createReadStream` line, with a short tick at the guard line. Solid ballpoint when reported, dashed neutral when not reported. Next to the listing, the margin note gives the verdict in words, so the line is never the only carrier of the meaning.

## Control states

Buttons, radio twins and selects: 44 px minimum, hairline border, 8 px radius. Hover is a surface step; the pressed or checked twin gets the ballpoint border and a check in words ("selected"). Focus is a 3 px outline in the current text colour with a 2 px offset. Disabled is not used. Loading uses `aria-busy` and a sentence; an error explains what failed and offers Retry.

## Motion

One user-started step-through of the five twins, 1.2 s per twin, five steps, then it stops. Pause button. It pauses when the tab is hidden. Under reduced motion the Play control is hidden and all five verdicts are listed at once. No entrance animation, no loops; transitions are colour only.

## Copy tone

Plain statements, sentence case, no exclamation marks, no hype. Every number has its denominator and comes from claims.json. Labels and buttons have no trailing period. Code stays code: `req.url`, `path.basename`.

## References used

1. Unslop signs list (Damir Sokolovsky, CC BY 4.0, commit 620163e): one accent used only where it means something, sentence-case labels, no pills or glows, one main chart with the accent on one bar.
2. The paper's Table 8 (page 11) and Section 7 (page 13): the paper half quotes the paper's own statement of the limit before our result, so the result reads as a measurement of a stated limit.
3. The /ui skill's rule of one signature detail per product: the wire appears in the two listings and nowhere else.
4. WCAG 2.2 success criteria 1.4.3 and 1.4.11: the 4.5 and 3 to 1 thresholds behind palette.json.
5. The toolkit site starter base styles: `.pair-list` and `.stack-grid` for the facts and the bench, so they stack at 250% text.
