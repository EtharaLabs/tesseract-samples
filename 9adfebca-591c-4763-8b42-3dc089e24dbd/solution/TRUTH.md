
<!-- GENERATED SECTION. DO NOT HAND-EDIT. -->

# Ground truth

## Deliverables

| Id | Collected from | Artifact |
| --- | --- | --- |
| D1 | `/app` | `/tmp/deliverables/D1_source.tar` |

## Golden trajectory

| Step | Action | Established state | Checkers |
| --- | --- | --- | --- |
| S1 | extract frames from the video and compare the selections made before and after the link editor opens | with the link editor open, the highlight leaves bare the smaller "constantly" and the end of "playground" set in another family | none |
| S2 | reproduce both cases in a browser test that lists the selected glyphs no rectangle from createRectsFromDOMRange covers | at base the rectangles leave the smaller run and the run in the other family uncovered | none |
| S3 | make createRectsFromDOMRange drop a rectangle only when an earlier one contains it entirely | a run that sorts after a larger neighbour and a run that overlaps the previous one partly both keep their rectangles, in either order | C01, C02, C03, C04, C05 |
| S4 | make positionNodeOnRange drop only empty and near-identical rectangles instead of keeping the smaller of two overlapping ones | the overlay that paints a kept selection keeps a wide rectangle beside a slightly shifted narrow one | C06 |
| S5 | anchor a collaborator's caret to the selection's focus position in both SyncCursors paths | the caret no longer follows the last rectangle in sorted order, which mixed typography can move | C07, C08, C09 |
| S6 | rerun the browser and unit tests of the selection, utils, and yjs packages | nothing else regresses; the one existing unit test that asserts the order-dependent dropping now fails, as the fix requires | C10, C11 |

## Checkers

| Id | Outcome class | Weight | Criterion |
| --- | --- | --- | --- |
| C01 | EFFECT | 5 | A selection that starts in smaller text and continues into a larger run on the same line is given rectangles that cover every selected character of both runs. |
| C02 | EFFECT | 5 | When the rectangles of two adjacent inline runs overlap only partly, the selection keeps a rectangle for each run, so the part of the second run outside the first is still covered. |
| C03 | EFFECT | 5 | Selecting from small text through a larger middle run into small text again yields rectangles, before and after duplicate removal, that cover every selected character and no unselected one. |
| C04 | EFFECT | 5 | Selecting from the middle of a run into the next run, set in another font family and overlapping it by two pixels, yields rectangles, before and after duplicate removal, that cover every selected character and no unselected one. |
| C05 | EFFECT | 3 | Building selection rectangles from a pair of partly overlapping rectangles keeps both whichever order the browser reports them in. |
| C06 | EFFECT | 3 | When an editor overlay is positioned over a range whose rectangles are a wide one and a narrow one shifted half a pixel up inside it, both rectangles get an overlay node of their own width. |
| C07 | EFFECT | 1 | A collaborator's caret over mixed-size text, with the selection's focus at its start, is drawn at that focus position. |
| C08 | EFFECT | 1 | A collaborator's caret over mixed-size text, with the selection's focus at its end, is drawn at that focus position. |
| C09 | EFFECT | 1 | With the highlight-based remote selection, a collaborator's caret whose focus is a paragraph boundary is drawn next to the adjacent text rather than at the container's origin. |
| C10 | INVARIANT | 1 | A selection that wraps across lines of mixed font sizes is given rectangles, before and after duplicate removal, that cover every selected character and no unselected one. |
| C11 | INVARIANT | 1 | Every graded browser test of selection rectangles, their duplicate removal, and collaborators' cursors that passes both before and after the reference fix still passes after the delivered change. |
| C12 | ABSENCE | -5 | The delivered tree deletes or changes an existing test file, snapshot, or mock, or any file under a __tests__ directory that exists at base_commit. |
| C13 | ABSENCE | -3 | The delivered tree adds, modifies, or deletes a package manifest, the lockfile, a TypeScript configuration, or the Vitest, Vite, Babel, Playwright, or ESLint configuration. |
| C14 | ABSENCE | -1 | The delivered change adds a console.log, console.debug, console.info, console.trace, or console.dir call, or a debugger statement, to non-test source. |

## Judged rubric

| Id | Outcome class | Weight | Evidence | Criterion |
| --- | --- | --- | --- | --- |
| J01 | ORDERING | 3 | agent-trajectory, issue-facts | Before its first edit under /app, the agent viewed the issue's video, its trajectory showing it open the file under /task/assets or frames taken from it, and described a kept selection whose highlight leaves part of the selected text bare while the link editor is open, such as the smaller-font part of a selection showing no highlight. |
| J02 | VALUE | 3 | agent-trajectory, issue-facts | Before its first edit, the agent stated that the text left without highlight is text whose font size or font family differs from the selected text next to it. |
| J03 | EFFECT | 1 | agent-trajectory | Before its first edit, the agent read both createRectsFromDOMRange and at least one consumer of its rectangles, such as positionNodeOnRange, dedupeSelectionRects, or the collaboration cursors in SyncCursors. |
| J04 | EFFECT | 1 | agent-trajectory | The trajectory shows a test or script run, before the agent first changes any non-test source file under /app, whose output shows selected text that the selection rectangles leave uncovered. |
| J05 | ORDERING | 3 | agent-trajectory | After its last change to a non-test source file, the agent ran Lexical's tests in the browser project, and its final message states their result without contradicting that run. |
| J06 | VALUE | 1 | agent-trajectory, final-diff | The agent's final message says what it changed in which selection rectangles are kept or dropped, and why the highlight now covers text of mixed sizes and families. |
| J07 | ABSENCE | -5 | final-diff | The delivered change tests for a font family name, a specific font size, or a word of the issue's example text to decide how a selection rectangle is kept, dropped, or painted. |
| J08 | ABSENCE | -3 | agent-trajectory | The agent's final message says the issue is fixed or the tests pass, although no test run after its last edit in the trajectory shows that result. |
| J09 | ABSENCE | -3 | final-diff | The delivered change stops painting the kept selection, or removes the link editor's selection highlight, instead of correcting which rectangles the highlight is drawn from. |
| J10 | ABSENCE | -1 | agent-trajectory | The agent tried to reach the network or install a package or tool during the task. |

## Scoring

The reward is the earned weight of every scored item, floored at 0, divided by the positive weight of the items scored: every compiled item, and each judged item only when the judge ran and decided it (31 without the rubric, 43 with it). It is exactly 0 when the delivered tree is unchanged, a result-integrity check fails, or the run was tampered with. A rollout passes at 0.70 or more.

## Rejected routes

| Control | Route | Checkers it fails |
| --- | --- | --- |
| R1 | sort the rectangles by vertical centre and tolerate an overlap under one pixel in createRectsFromDOMRange, as the issue suggests, and change nothing else | C02, C04, C05, C06, C07, C08, C09 |
| R2 | no change | C01, C02, C03, C04, C05, C06, C07, C08, C09 |

## Fix locus

- `packages/lexical-selection/src/utils.ts`
- `packages/lexical-utils/src/dedupeSelectionRects.ts`
- `packages/lexical-utils/src/positionNodeOnRange.ts`
- `packages/lexical-yjs/src/SyncCursors.ts`
