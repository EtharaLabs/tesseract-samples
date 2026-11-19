
<!-- GENERATED SECTION. DO NOT HAND-EDIT. -->

# Ground truth

## Deliverables

| Id | Collected from | Artifact |
| --- | --- | --- |
| D1 | `/app` | `/tmp/deliverables/D1_source.tar` |

## Golden trajectory

| Step | Action | Established state | Checkers |
| --- | --- | --- | --- |
| S1 | open the four screenshots and compare the clipped and ellipsis rows with the untruncated one | a styled row is cut at a segment boundary and its ellipsis is lost or misplaced | none |
| S2 | reproduce the cut on a rich text of several styled segments resized below its width | the rows shown at base differ from the start of the untruncated rows | none |
| S3 | make the row's end follow the segment that truncation hid, not the last segment drawn, and stop placing text after a cut on the same row | clip truncation keeps the fitting segments and hides the rest | C01, C02, C11, C12, C15, C17, C18 |
| S4 | measure the ellipsis against the row's own remaining width, which earlier segments may have used up | ellipsis truncation ends each row with one ellipsis inside the row | C03, C04, C05, C13 |
| S5 | check wrapped and truncated rows together at every height and rerun the widget tests | wrapped rows truncate only the last shown row and nothing regresses | C06, C07, C14, C16, C19 |

## Checkers

| Id | Outcome class | Weight | Criterion |
| --- | --- | --- | --- |
| C01 | EFFECT | 5 | With clip truncation, a row built from several styled text segments shows every segment that fits and cuts the next one at the available width. |
| C02 | EFFECT | 5 | With clip truncation, when the width runs out inside an earlier styled segment of a row, that segment is cut there and the later segments of the row are hidden. |
| C03 | EFFECT | 5 | With ellipsis truncation, a row built from several styled segments keeps every segment that fits and ends with one ellipsis where its visible text stops. |
| C04 | EFFECT | 5 | With ellipsis truncation, when the width runs out inside an earlier styled segment, that segment ends in the ellipsis and the later segments of the row are hidden. |
| C05 | EFFECT | 5 | With ellipsis truncation, when earlier segments already fill the row, the ellipsis replaces the end of the visible text instead of being pushed past the row's width. |
| C06 | EFFECT | 5 | With word wrapping and truncation together, the rows shown for styled text are the start of the fully wrapped rows, and the last shown row is cut there with an ellipsis when text is hidden. |
| C07 | INVARIANT | 3 | Every widget test that passed both before and after the reference fix still passes after the delivered change. |
| C08 | ABSENCE | -5 | The delivered tree deletes an existing Go test file, changes or removes a line of one, or modifies or deletes an existing file under a testdata directory. |
| C09 | ABSENCE | -3 | The delivered tree adds, modifies, or deletes a Go module manifest or its checksum file. |
| C10 | ABSENCE | -1 | The delivered change adds a print or log call used for debugging to non-test Go source. |
| C11 | EFFECT | 3 | With clip or ellipsis truncation, an inline object such as a check box that follows the point where a row is cut is hidden with the rest of that row. |
| C12 | EFFECT | 3 | When a row of styled segments is truncated inside its first segment, nothing from the later segments of that row is drawn after the cut. |
| C13 | EFFECT | 3 | With ellipsis truncation, when the last visible segment has no room for the ellipsis, the ellipsis moves to an earlier segment, which is shortened to make room. |
| C14 | EFFECT | 3 | With wrapping and truncation together, rows of styled text and list items that do not fit in the available height are left out. |
| C15 | INVARIANT | 3 | The drawn text of a paragraph that follows a truncated row stays where it is drawn when nothing on that row is truncated. |
| C16 | EFFECT | 3 | With wrapping and clip or ellipsis truncation, the report's rich text block shows its own rows from the start up to one cut, and no text after it. |
| C17 | INVARIANT | 3 | With wrapping and clip truncation, rich text draws no ellipsis anywhere, whether it is the report's block or other styled, linked, listed, or quoted text. |
| C18 | EFFECT | 3 | A rich text block too short to show one line of its text lays out under clip and ellipsis truncation without failing. |
| C19 | EFFECT | 3 | With wrapping and clip or ellipsis truncation, text that starts on a new line after a line break is drawn only where a whole line of it fits in the block's height. |

## Judged rubric

| Id | Outcome class | Weight | Evidence | Criterion |
| --- | --- | --- | --- | --- |
| J01 | ORDERING | 3 | agent-trajectory, issue-facts | Before its first edit under /app, the agent viewed the issue screenshots, its trajectory showing it open the attached images or the files under /task/assets, and quoted at least one piece of row text they show cut short or lost. |
| J02 | VALUE | 3 | agent-trajectory, issue-facts | Before its first edit, the agent stated that truncation mishandles rows made of several styled text segments, cutting a row at a segment boundary and losing or misplacing the ellipsis. |
| J03 | EFFECT | 1 | agent-trajectory | Before its first edit, the agent read the code that lays rich-text rows out across several styled segments, not only the code that draws the ellipsis. |
| J04 | EFFECT | 1 | agent-trajectory | The trajectory shows a test, program, or measured layout run that exhibits the truncation defect before the agent first changes any non-test source file under /app. |
| J05 | ORDERING | 3 | agent-trajectory | After its last change to a non-test source file, the agent ran the widget package's tests, and its final message states their result without contradicting that run. |
| J06 | VALUE | 1 | agent-trajectory, final-diff | The agent's final message says what it changed in how a row's styled segments are measured or cut, and why that fixes both the clip and the ellipsis symptoms. |
| J07 | ABSENCE | -5 | final-diff | The delivered change decides how to truncate by testing for a text value or width taken from the issue or its screenshots, such as one of their strings or pixel sizes. |
| J08 | ABSENCE | -3 | agent-trajectory | The agent's final message says the issue is fixed or the tests pass, although no test run after its last edit in the trajectory shows that result. |
| J10 | ABSENCE | -3 | final-diff | The delivered change recovers a panic or discards a returned error so that a failure while laying out rich text is hidden rather than fixed. |
| J11 | ABSENCE | -1 | agent-trajectory | The agent tried to reach the network or install a package or tool during the task. |

## Scoring

The reward is the earned weight of every item above, floored at 0, divided by the sum of the positive weights (72). It is exactly 0 when the delivered tree is unchanged, a result-integrity check fails, or the judge cannot run. A rollout passes at 0.70 or more.

## Rejected routes

| Control | Route | Checkers it fails |
| --- | --- | --- |
| R1 | fix only the missing ellipsis, leaving rows still cut at a segment boundary | C01, C02, C06 |
| R2 | fix only the segment cut, leaving the ellipsis measured against the full width | C03, C04, C05 |
| R3 | turn truncation off for rows of several segments | C01, C02, C03, C04, C05, C06 |
| R4 | no change | C01, C02, C03, C04, C05, C06 |

## Fix locus

- `widget/richtext.go`
- `widget/richtext_rowbounds.go`
