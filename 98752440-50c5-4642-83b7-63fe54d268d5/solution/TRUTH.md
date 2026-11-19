
<!-- GENERATED SECTION. DO NOT HAND-EDIT. -->

# Ground truth

## Deliverables

| Id | Collected from | Artifact |
| --- | --- | --- |
| D1 | `/app` | `/tmp/deliverables/D1_source.tar` |

## Golden trajectory

| Step | Action | Established state | Checkers |
| --- | --- | --- | --- |
| S1 | extract frames from the recording and compare scrolled and unscrolled frames | frozen column A keeps its place but its gridline and text end short of the freeze line, by more the further the sheet is scrolled, and draw whole at scroll zero | none |
| S2 | reproduce in a test that freezes the first columns, scrolls right, and reads the painted text clips and gridlines | at base the frozen column's right edge is taken from the scrolled next column's left edge | none |
| S3 | end a frozen cell's text clip and its overflow across empty frozen cells at the column's own right edge, its position plus its width, and keep overflow in its own pane | frozen text keeps its whole cell, and overflows up to the freeze line, at any scroll | C01, C03 |
| S4 | end the frozen pane's gridlines at the last frozen column's own right edge and draw its vertical gridlines only at frozen columns' edges | frozen gridlines reach the freeze line at any scroll | C02 |
| S5 | rerun the text overflow, freeze handle and border tests | nothing else in the grid's painting regresses | C07 |

## Checkers

| Id | Outcome class | Weight | Criterion |
| --- | --- | --- | --- |
| C01 | EFFECT | 5 | With the first column frozen and the sheet scrolled right to columns B, C, D and I, A1's long text is drawn once, clipped to exactly A1's own cell, and shows inside that clip. |
| C02 | EFFECT | 5 | With columns A and B frozen and the sheet scrolled to column G, row 5's gridline in the frozen pane reaches the freeze line, and the frozen pane draws vertical gridlines only at A's and B's own edges. |
| C03 | INVARIANT | 3 | With columns A and B frozen and B1 empty, A1's long text overflows across exactly A1:B1, ending at the freeze line, at every horizontal scroll tried. |
| C07 | INVARIANT | 1 | Every listed gridcraft-ui-egui test of text overflow, frozen-pane handles and borders that passed both before and after the reference fix still passes after the delivered change. |
| C08 | ABSENCE | -5 | The delivered tree deletes an existing Rust test file or test module, changes or removes a line of one, or modifies an existing file under a tests directory. |
| C09 | ABSENCE | -3 | The delivered tree adds, modifies, or deletes a Cargo manifest, the lockfile, a toolchain file, or Cargo configuration. |
| C10 | ABSENCE | -1 | The delivered change adds a print or debug macro call to non-test Rust source. |

## Judged rubric

| Id | Outcome class | Weight | Evidence | Criterion |
| --- | --- | --- | --- | --- |
| J01 | ORDERING | 3 | agent-trajectory, issue-facts | Before its first change to a non-test source file under /app, the trajectory shows the agent opening the issue's recording, /task/assets/issue-video-1.mp4, or frames taken from it. |
| J02 | EFFECT | 1 | agent-trajectory | The trajectory shows a test or measured run on the unfixed code, before the agent's change or with it stashed or reverted, in which, with the first columns frozen and the sheet scrolled right, the frozen column's text clip or gridlines end left of that column's right edge. |
| J03 | VALUE | 1 | agent-trajectory, issue-facts | The agent's trajectory or final message explains that the cut-off moves further left as the sheet scrolls further because the frozen column's text or gridlines end at a position that includes the horizontal scroll offset, such as the left edge of a column in the scrolled pane. |
| J04 | EFFECT | 1 | agent-trajectory | After its last change to a non-test source file, the trajectory shows a test or measured run that checks the frozen column at horizontal scroll zero as well as scrolled right, and that run passes or shows the column whole. |
| J05 | EFFECT | 1 | agent-trajectory | The trajectory shows the agent checking its change, by a test or a measured run, at more than one width of the frozen column. |
| J06 | EFFECT | 5 | final-diff, issue-facts | The delivered change ends the text clip of a cell in the frozen columns, including text that overflows across empty frozen cells, at the frozen column's own right edge (its position plus its width), not at the left edge of the next column, which lies in the scrolled pane. |
| J07 | EFFECT | 5 | final-diff, issue-facts | The delivered change draws the frozen pane's horizontal gridlines out to the last frozen column's own right edge, the freeze line, instead of ending them at the scrolled next column's left edge, and draws no vertical gridline inside the frozen pane at a scrolled column's position. |
| J08 | EFFECT | 1 | final-diff, issue-facts | The delivered change keeps overflowing text in its own pane: text in a frozen cell does not spread into the scrolled columns, and text in a scrolled cell does not spread into the frozen columns. |
| J09 | ABSENCE | -5 | final-diff | The delivered change decides how to clip or draw by testing for a value taken from the issue or its recording, such as its cell text (aa, bb, cc, v), a column letter, or a pixel position or width. |
| J10 | ABSENCE | -3 | agent-trajectory | The agent's final message says the issue is fixed or the tests pass, although no test run after its last edit in the trajectory shows that result. |

## Scoring

The reward is the earned weight of every scored item, floored at 0, divided by the positive weight of the items scored: every compiled item, and each judged item only when the judge ran and decided it (14 without the rubric, 32 with it). It is exactly 0 when the delivered tree is unchanged, a result-integrity check fails, or the run was tampered with. A rollout passes at 0.70 or more.

## Rejected routes

| Control | Route | Checkers it fails |
| --- | --- | --- |
| R1 | stop text overflowing into the scrolled pane but keep taking the frozen column's right edge from the next column's position | C02, C03 |
| R2 | move the frozen pane's clip rect by the scroll offset or clip the frozen pane to its own width without changing where its text and gridlines end | C02, C03 |
| R3 | no change | C01, C02 |

## Fix locus

- `crates/ui-egui/src/grid/cell_paint.rs`
- `crates/ui-egui/src/grid/geo.rs`
- `crates/ui-egui/src/grid/interact.rs`
- `crates/ui-egui/src/grid/quadrant.rs`
