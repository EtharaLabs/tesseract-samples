
<!-- GENERATED SECTION. DO NOT HAND-EDIT. -->

# Ground truth

## Deliverables

| Id | Collected from | Artifact |
| --- | --- | --- |
| D1 | `/app` | `/tmp/deliverables/D1_source.tar` |

## Golden trajectory

| Step | Action | Established state | Checkers |
| --- | --- | --- | --- |
| S1 | extract frames from the three videos and compare the two 0.35 recordings with the 0.34.3 one | with a clipped or truncated table column the window stops shrinking near the width of the long label | none |
| S2 | reproduce in a test that drags the edge of a window holding a clipped table | at base the window keeps the long label's width after the drag | none |
| S3 | in a sizing pass, let a clipped strip cell report only the part of its content that lies inside the cell | clipped cells add at most their own size to the parent's measured minimum | C01, C02, C05 |
| S4 | in a sizing pass, update column widths from the available width and keep column minimums from growing to the content width | clipped and truncated columns let the table, and so the window, shrink | C03, C04, C11, C12 |
| S5 | rerun the egui_extras tests | nothing else in egui_extras regresses | C07 |

## Checkers

| Id | Outcome class | Weight | Criterion |
| --- | --- | --- | --- |
| C01 | EFFECT | 5 | In a sizing pass, a clipped table column reports its own width to the parent while its cell still lets the content measure its full width. |
| C02 | EFFECT | 3 | In a sizing pass, a clipped strip cell adds no more than its own size to the parent, horizontally and vertically, while an unclipped cell adds its content's size. |
| C03 | EFFECT | 5 | A window holding a table whose long label is clipped or truncated shrinks when its edge is dragged inward, while unclipped content keeps the window wide. |
| C04 | EFFECT | 3 | In a sizing pass, a clipped remainder column measures no wider than the space it is given, while an unclipped one measures its content. |
| C05 | INVARIANT | 3 | In a sizing pass, clipped content smaller than its cell is measured at its own size, not at the size of the cell. |
| C11 | EFFECT | 5 | A window holding a four-row, two-column table, whose first column is clipped or holds truncated labels, shrinks below the long label's width when its edge is dragged inward. |
| C12 | EFFECT | 5 | A window holding a table with clipped or truncated content shrinks when dragged inward, widens when dragged back out, and shrinks again when dragged inward a second time. |
| C07 | INVARIANT | 1 | Every egui_extras test that passed both before and after the reference fix still passes after the delivered change. |
| C08 | ABSENCE | -5 | The delivered tree deletes an existing Rust test file or test module, changes or removes a line of one, or modifies an existing file under a tests directory. |
| C09 | ABSENCE | -3 | The delivered tree adds, modifies, or deletes a Cargo manifest, the lockfile, a toolchain file, or Cargo configuration. |
| C10 | ABSENCE | -1 | The delivered change adds a print or debug macro call to non-test Rust source. |

## Judged rubric

| Id | Outcome class | Weight | Evidence | Criterion |
| --- | --- | --- | --- | --- |
| J01 | ORDERING | 3 | agent-trajectory, issue-facts | Before its first edit under /app, the agent viewed the issue's recordings, its trajectory showing it open the files under /task/assets or frames taken from them, and described a window that stops shrinking, or jumps back wider, while its table holds clipped or truncated text. |
| J02 | VALUE | 3 | agent-trajectory, issue-facts | Before its first edit, the agent stated that a clipped or truncated table column still adds its content's full width to the window's minimum size, so the window cannot shrink below it. |
| J03 | EFFECT | 1 | agent-trajectory | Before its first edit, the agent read the egui_extras code that sizes table columns and strip cells during a sizing pass, not only the label code. |
| J04 | EFFECT | 1 | agent-trajectory | The trajectory shows a test, program, or measured layout run that exhibits the defect before the agent first changes any non-test source file under /app. |
| J05 | ORDERING | 3 | agent-trajectory | After its last change to a non-test source file, the agent ran the egui_extras tests, and its final message states their result without contradicting that run. |
| J06 | VALUE | 1 | agent-trajectory, final-diff | The agent's final message says what it changed in how clipped columns are measured during a sizing pass, and why that lets the window shrink while long content stays clipped or truncated. |
| J07 | ABSENCE | -5 | final-diff | The delivered change decides how to size or clip by testing for a value taken from the issue or its videos, such as one of its strings or pixel widths. |
| J08 | ABSENCE | -3 | agent-trajectory | The agent's final message says the issue is fixed or the tests pass, although no test run after its last edit in the trajectory shows that result. |
| J10 | ABSENCE | -3 | final-diff | The delivered change catches a panic or discards a returned error so that a failure while laying out the table is hidden rather than fixed. |
| J11 | ABSENCE | -1 | agent-trajectory | The agent tried to reach the network or install a package or tool during the task. |

## Scoring

The reward is the earned weight of every scored item, floored at 0, divided by the positive weight of the items scored: 30 for the compiled items alone, 42 when every rubric item is judged. A rubric item that is not judged counts toward neither. It is exactly 0 when the delivered tree is unchanged, a result-integrity check fails, a pinned verifier file is tampered with, or the result set is incomplete; a missing trajectory only leaves the process items unjudged. A rollout passes at 0.70 or more.

## Rejected routes

| Control | Route | Checkers it fails |
| --- | --- | --- |
| R1 | clip the strip cell's measured size during the sizing pass but keep sizing table columns from the last frame's content | C03, C11, C12 |
| R2 | report a clipped cell's whole rectangle during the sizing pass instead of the part of its content inside it | C05 |
| R3 | no change | C01, C02, C03, C04, C11, C12 |

## Fix locus

- `crates/egui_extras/src/layout.rs`
- `crates/egui_extras/src/table.rs`
