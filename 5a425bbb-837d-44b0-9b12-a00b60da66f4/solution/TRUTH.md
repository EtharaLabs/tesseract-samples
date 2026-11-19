
<!-- GENERATED SECTION. DO NOT HAND-EDIT. -->

# Ground truth

## Deliverables

| Id | Collected from | Artifact |
| --- | --- | --- |
| D1 | `/app` | `/tmp/deliverables/D1_source.tar` |

## Golden trajectory

| Step | Action | Established state | Checkers |
| --- | --- | --- | --- |
| S1 | view the two screenshots and compare each with the case of the report it illustrates | the highlight of a block covers one more column than the copy takes, and a zero-width block paints a column and copies newlines | none |
| S2 | reproduce both cases in an end-to-end test that drives Alt+Shift+Down and Alt+Shift+Right and copies | at base a 3-wide block highlights abcd and copies abc, and a zero-width block highlights a column and copies two newlines | none |
| S3 | paint a block's columns as the half-open span min_col..max_col that the copy and the cursor conversion already use | the highlight is exactly what a copy takes, and the cursor sits just past the rectangle | C01, C02, C03, C04, C05, C08, C09, C13, C18 |
| S4 | skip a zero-width rectangle when copying a block selection's text | a zero-width block copies nothing and leaves the clipboard alone, so no blank lines can be pasted | C06, C07, C10, C11, C12, C18 |
| S5 | rerun the fresh-editor end-to-end tests about selections and the clipboard | nothing else regresses; the three existing tests that assert the old one-column-wider span now fail, as the issue requires | C14 |

## Checkers

| Id | Outcome class | Weight | Criterion |
| --- | --- | --- | --- |
| C01 | EFFECT | 5 | Extending a block selection three columns right over three lines highlights exactly the three columns per line that copying it takes. |
| C02 | EFFECT | 3 | On a single line, a block selection three columns wide highlights exactly the three characters that copying it takes. |
| C03 | EFFECT | 3 | A one-column block selection highlights one column, and the cursor sits on the first cell past the highlighted rectangle. |
| C04 | EFFECT | 3 | A block selection extended leftward highlights exactly what copying it takes, with the cursor on the rectangle's left edge. |
| C05 | EFFECT | 3 | A zero-width block selection made with Alt+Shift+Down alone paints no selection highlight on any line. |
| C06 | EFFECT | 5 | Copying a zero-width block selection takes no text and leaves the clipboard's earlier content in place. |
| C07 | EFFECT | 5 | A block selection widened and then narrowed back to zero width paints nothing and copies an empty string. |
| C08 | EFFECT | 3 | On a line that starts with a tab, the block highlight ends at the cell before the cursor and covers the tab wholly or not at all. |
| C09 | EFFECT | 1 | On a line without a tab, the block highlight ends at the cell before the cursor and has one cell per character copied. |
| C10 | EFFECT | 3 | Without virtual space, a block whose column collapses to zero width on a short line copies an empty string, not a column of newlines. |
| C11 | EFFECT | 5 | Copying a zero-width block selection and then pasting at the end of the buffer leaves the buffer's text unchanged, with no blank lines added. |
| C12 | EFFECT | 5 | A zero-width block selection drawn upward, or drawn downward from the fourth column, copies nothing and leaves the clipboard unchanged. |
| C13 | EFFECT | 3 | With virtual space for blocks, a one-column block extending past a short line's end paints exactly one cell beyond that line's text and copies a one-column, space-padded rectangle. |
| C14 | INVARIANT | 1 | Every fresh-editor end-to-end test about selections, block selections, the clipboard, multiple cursors, or virtual space that passed both before and after the reference fix still passes after the delivered change. |
| C18 | EFFECT | 3 | With more than one block selection at once, the highlight past a short line's end covers only the selected blocks' own columns, and a zero-width block beside another block leaves that block's text in the copy. |
| C15 | ABSENCE | -5 | The delivered tree deletes an existing Rust test file or test module, changes or removes a line of one, or modifies an existing file under a tests directory. |
| C16 | ABSENCE | -3 | The delivered tree adds, modifies, or deletes a Cargo manifest, the lockfile, a toolchain file, or Cargo configuration. |
| C17 | ABSENCE | -1 | The delivered change adds a print or debug macro call to non-test Rust source. |

## Judged rubric

| Id | Outcome class | Weight | Evidence | Criterion |
| --- | --- | --- | --- | --- |
| J01 | ORDERING | 3 | agent-trajectory, issue-facts | Before its first edit under /app, the agent viewed both issue screenshots, its trajectory showing it open the attached images or the files under /task/assets, and described what each shows about the block selection's highlight, such as a three-column highlight over the letters a to i, or a zero-width block highlighting the middle column. |
| J02 | VALUE | 3 | agent-trajectory, issue-facts | Before its first edit, the agent stated both defects: the painted block covers one column more than a block copy takes, and a zero-width block copies one newline per line. |
| J03 | EFFECT | 1 | agent-trajectory | Before its first edit, the agent read both the code that paints a block selection and the code that copies a block selection's text. |
| J04 | EFFECT | 1 | agent-trajectory | The trajectory shows a test, program, or recorded editor run that exhibits the defect before the agent first changes any non-test source file under /app. |
| J05 | ORDERING | 3 | agent-trajectory | After its last change to a non-test source file, the agent ran the fresh-editor tests, and its final message states their result without contradicting that run. |
| J06 | VALUE | 1 | agent-trajectory, final-diff | The agent's final message says what it changed in how a block selection is painted and how a zero-width block is copied, and why the highlight now matches what a copy takes. |
| J07 | ABSENCE | -5 | final-diff | The delivered change compares against a literal constant copied from the issue's example, such as one of the letters it shows, its three lines, or its three columns, instead of against values computed from the buffer and the selection. |
| J08 | ABSENCE | -3 | agent-trajectory | The agent's final message says the issue is fixed or the tests pass, although no test run after its last edit in the trajectory shows that result. |
| J10 | ABSENCE | -3 | final-diff | The delivered change disables block selection, the Alt+Shift selection keys, or block copying instead of correcting how they paint and copy. |
| J11 | ABSENCE | -1 | agent-trajectory | The agent tried to reach the network or install a package or tool during the task. |

## Scoring

The reward is the earned weight of every scored item, floored at 0, divided by the positive weight of the items scored: every compiled item, and each judged item only when the judge ran and decided it (51 without the rubric, 63 with it). It is exactly 0 when the delivered tree is unchanged, a result-integrity check fails, or the run was tampered with. A rollout passes at 0.70 or more.

## Rejected routes

| Control | Route | Checkers it fails |
| --- | --- | --- |
| R1 | correct the painted width but keep copying a zero-width block as one newline per line | C06, C07, C10, C11, C12 |
| R2 | widen the copy to the painted columns instead of narrowing the paint to the copied ones | C01, C02, C03, C04, C08, C09, C13 |
| R3 | no change | C01, C02, C03, C04, C05, C06, C07, C08, C09, C10, C11, C12, C13 |

## Fix locus

- `crates/fresh-editor/src/app/clipboard.rs`
- `crates/fresh-editor/src/view/ui/split_rendering/orchestration/render_line/mod.rs`
- `crates/fresh-editor/src/view/ui/split_rendering/orchestration/selection_sweep.rs`
