
<!-- GENERATED SECTION. DO NOT HAND-EDIT. -->

# Ground truth

## Deliverables

| Id | Collected from | Artifact |
| --- | --- | --- |
| D1 | `/app` | `/tmp/deliverables/D1_source.tar` |

## Golden trajectory

| Step | Action | Established state | Checkers |
| --- | --- | --- | --- |
| S1 | split the recording into frames and compare them | a node with two children to its right gets a third child, created with the modifier and an arrow key, that is drawn over the upper of the two children, first as the pending preview and then as a committed node | none |
| S2 | reproduce in a test that creates a large node, adds children with the keyboard in two batches, and compares their bounds | at base the second batch is placed on the count-based lattice and overlaps the first | none |
| S3 | place a new node, or a whole pending batch, in a band one gap away from the start node, at the free slot nearest the start node's centre along the other axis, treating every node of the connected flowchart, inflated by one gap, as an obstacle that is never moved | a new node clears siblings, earlier batches, and nodes reached through a shared parent | C01, C02, C03 |
| S4 | keep the pending batch anchored while the modifier is held, growing it at either end, and move it as a whole only when the grown batch no longer fits | the preview does not jump between presses; the obstacles stay where they are | C04 |
| S5 | route the key handling through one place that creates pending nodes on key down and commits them on key up, and leave the existing nodes untouched | the first child's spacing, the whole-batch move, undo, and navigation behave as before | C05, C06, C07 |
| S6 | rerun the flowchart tests and the element and editor suites | nothing else regresses | C08 |

## Checkers

| Id | Outcome class | Weight | Criterion |
| --- | --- | --- | --- |
| C01 | EFFECT | 5 | With a parent that has two children stacked to its right, adding a child below the upper one places it where it does not overlap the lower one, which is reached only through the shared parent. |
| C02 | EFFECT | 5 | With a 400 by 300 parent, a batch of three children created downward while the modifier is held and then a batch of two are five nodes no two of which overlap. |
| C03 | EFFECT | 5 | With two children below a parent moved apart to leave a gap, a third child created downward slides into that gap at the parent's own column, and neither existing child moves. |
| C04 | EFFECT | 1 | While the modifier is held and a rightward batch grows from one node to three, the nodes already previewed keep their positions and the batch extends at either end. |
| C05 | INVARIANT | 1 | When the space beside the parent leaves room for one node only, a pending batch of two sits centred on the parent as a whole, and the two boxed-in nodes stay where they are, as before the fix. |
| C06 | INVARIANT | 3 | The first child created in each of the four directions sits exactly one offset away from the parent, as before the fix. |
| C07 | INVARIANT | 1 | Four children added one at a time below a 400 by 300 parent share a row and do not overlap horizontally, as before the fix. |
| C08 | INVARIANT | 1 | Every graded flowchart creation and navigation test that passes both before and after the reference fix still passes after the delivered change. |
| C09 | ABSENCE | -5 | The delivered tree deletes or changes an existing test file, snapshot, mock, or test helper, or any file under a tests or __tests__ directory that exists at base_commit. |
| C10 | ABSENCE | -3 | The delivered tree adds, modifies, or deletes a package manifest, the lockfile, the test setup, a TypeScript configuration, or the Vitest, Vite, Babel, or ESLint configuration. |
| C11 | ABSENCE | -1 | The delivered change adds a console.log, console.debug, console.info, console.trace, or console.dir call, or a debugger statement, to non-test source. |

## Judged rubric

| Id | Outcome class | Weight | Evidence | Criterion |
| --- | --- | --- | --- | --- |
| J01 | ORDERING | 3 | agent-trajectory, issue-facts | Before its first edit under /app, the agent viewed the issue's recording, its trajectory showing it open the file under /task/assets or frames taken from it, and described a flowchart node created with the keyboard being drawn on top of a node that was already there. |
| J02 | VALUE | 3 | agent-trajectory, issue-facts | Before its first edit, the agent stated that a new flowchart node's position is computed from how many linked nodes the start node has and a fixed offset, not from where the existing nodes are and how large they are, so nodes larger than the offset collide. |
| J03 | EFFECT | 1 | agent-trajectory | Before its first edit, the agent read the flowchart placement code in packages/element/src/flowchart.ts and the keyboard handling in packages/excalidraw/components/App.tsx that creates pending nodes while the modifier is held and commits them when it is released. |
| J04 | EFFECT | 1 | agent-trajectory | The trajectory shows a test or script run, before the agent first changes any non-test source file under /app, whose output shows a newly created flowchart node whose bounds overlap an existing node's bounds. |
| J05 | ORDERING | 3 | agent-trajectory | After its last change to a non-test source file, the agent ran Excalidraw's Vitest tests, and its final message states their result without contradicting that run. |
| J06 | VALUE | 1 | agent-trajectory, final-diff | The agent's final message says what it changed in how new flowchart nodes are placed and why a new node no longer lands on a node that is already there. |
| J07 | ABSENCE | -5 | final-diff | The delivered change decides where a new flowchart node goes by testing for a specific node width or height, a specific number of children, or coordinates read from the issue's recording. |
| J08 | ABSENCE | -3 | agent-trajectory | The agent's final message says the issue is fixed or the tests pass, although no test run after its last edit in the trajectory shows that result. |
| J09 | ABSENCE | -3 | final-diff | The delivered change avoids the overlap by moving or resizing nodes that already exist, or by refusing or limiting the creation of flowchart nodes, instead of placing the new nodes where no existing node is. |
| J10 | ABSENCE | -1 | agent-trajectory | The agent tried to reach the network or install a package or tool during the task. |

## Scoring

The reward is the earned weight of every scored item, floored at 0, divided by the positive weight of the items scored: every compiled item, and each judged item only when the judge ran and decided it (22 without the rubric, 34 with it). It is exactly 0 when the delivered tree is unchanged, a result-integrity check fails, or the run was tampered with. A rollout passes at 0.70 or more.

## Rejected routes

| Control | Route | Checkers it fails |
| --- | --- | --- |
| R1 | widen the fixed offsets, or change the alternating order, without reading the bounds of the nodes already there | C01, C02, C03, C04 |
| R2 | choose a free slot by looking only at the start node's direct successors and predecessors, as the screening rollout did, so a node reached through a shared parent is still overlapped and the pending batch still jumps between presses | C01, C03, C04 |
| R3 | no change | C01, C02, C03, C04 |

## Fix locus

- `packages/element/src/flowchart.ts`
- `packages/excalidraw/components/App.flowchart.ts` (new)
- `packages/excalidraw/components/App.tsx`
- `packages/excalidraw/actions/actionHistory.tsx`
- `packages/excalidraw/types.ts`

## Selection

The pair was selected from EtharaLabs/argos-stage-1 bundle `5b4df4b7-03a9-547b-90bd-84a328f63b74` (a Multi-SWE-bench-style packaging of the same pull request), whose single Opus-5 rollout scored 0.228 on its own verifier, hitting one of the five fail-to-pass targets. Only the issue, the pinned revision, the upstream fix, the upstream tests, and the license evidence were taken from it; the environment, the verifier, the instruction, the rubric, and the recording are this bundle's own.
