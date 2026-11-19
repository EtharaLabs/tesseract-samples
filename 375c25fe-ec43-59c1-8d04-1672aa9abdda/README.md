# excalidraw-flowchart-child-overlap

## What the agent does

The agent works in Excalidraw, a virtual whiteboard written in TypeScript with a React user
interface, at a fixed revision. A user's report is one line and a six-second screen recording: a
node that already has two children gets a third one, created with the modifier and an arrow key,
and the new node is drawn on top of one of the children when the nodes are large. The report says
nothing else. The agent changes the whiteboard so a keyboard-created node, or a batch of them, is
placed clear of every node already in the flowchart, without moving those nodes, and leaves the
spacing of a first child and the rest of flowchart creation and navigation as they were. See
[instruction.md](instruction.md).

## Environment

- Image: built by Harbor from `environment/Dockerfile` for each run (linux/amd64 or linux/arm64),
  from a digest-pinned Node 24 base, with Debian packages pinned to a dated snapshot. No prebuilt image
  or registry access is needed.
- Contents: the repository at its base revision with no git history, its Yarn 1 dependencies already
  installed, Chromium and ffmpeg for viewing the recording or splitting it into frames, and the
  recording under `/task/assets/` (the issue's GIF, shipped unchanged).
- The agent runs as uid 1000 with no network. The agent timeout is 3600 s.

## Verifier

A separate verifier image is built by Harbor from `tests/Dockerfile`; the files under `tests/` are baked
into it.
1. A collect hook archives `/app`, without its `node_modules` directories, into the deliverable
   `D1_source.tar`.
2. `tests/inspect_delivery.py` compares the delivered tree with base_commit. It writes the diff
   the judge reads and records any change to existing tests (files under `tests`, `__tests__`,
   `__mocks__`, or `__snapshots__` directories, and `*.test.*` or `*.spec.*` files), package
   manifests, the lockfile, the test setup, TypeScript, Vite, Vitest, Babel, or ESLint
   configuration, and any leftover `console` call or `debugger` statement. It also parses each
   changed source file with the repository's TypeScript and records a result-integrity breach when
   the file reaches the global object, string-to-code evaluation, the prototype and descriptor
   machinery, the test framework, the verifier's lock, or the network more often than at base. It
   then lays the non-test changes to package source (`packages/*`, outside their tests directories)
   over the verifier's own copy of the repository, whose tests, manifests, and configuration it
   controls. Nothing outside the packages is copied, so no delivered file is one Vitest loads before
   the lock.
3. Each compiled item runs in its own Vitest process (jsdom), selected by `tests/groups.json` with an
   anchored test-name pattern. The delivered code runs in that process beside the tests, so a report
   of passed tests proves nothing by itself. The verifier's lock (`tests/graded/lock.ts`) is the last
   setup file and runs before the test file imports any delivered code. It reads the run's secret
   from a file it then removes, derives each graded file's key, replaces the global `describe`, `it`
   and `test` with a registrar that signs a test's full name only after its body has returned, and
   registers a test only when the call comes straight from a graded test file. `tests/vitest_results.py`
   passes a test only when its process exits 0, its JSON report holds exactly one passed result for
   it, and exactly one signed verdict for it verifies. A test with no result or no verdict fails. A
   report that claims a pass the exit status denies, a test that reports or signs more results than it
   ran, a verdict that does not verify, or a passed result for a test the process did not select marks
   the result set as forged. The verifier script runs as root (`task.toml` `[verifier] user`) while each
   Vitest process runs through `setpriv` as the unprivileged uid 1001, from that uid's own copy of the
   graded tree in a fresh scratch directory, which is the only place it can write. The inspection
   facts, the diff, and the trajectory are pinned by digest before the delivered code runs, and every
   pinned file is checked after the last process exits; a process of that uid still alive then is
   killed and zeroes the reward as tamper.
4. Harbor Reward Kit decides the compiled criteria in `tests/test_output.py`. `tests/stage1.py` writes
   `/logs/verifier/judge-request.json`: the judge values from `tests/judge/stages.json`, the prompt
   `tests/judge/prompt.md` (which states in text what the recording shows), each judged criterion in
   `tests/judge.toml` with its known controls from `tests/judge-controls.json`, the agent's work as one
   text (its diff, its trajectory, and its final message), and the compiled scores with five zero gates.
   It also writes `/logs/verifier/ctrf.json`, a CTRF report naming every compiled item and zero gate.
5. Rubric judging, optional. When the runner sets `ANTHROPIC_API_KEY` in its environment (passed through
   `task.toml` `[verifier.env]`), `tests/judge_run.py` judges each rubric criterion as text alone with the
   model in `tests/judge/stages.json`, three trials per item, majority vote. The verifier can reach only
   `api.anthropic.com` (`network_mode = "allowlist"`). The key is held in a root-only file while the
   delivered code runs and is read back only after the last test process is gone. When no trajectory was
   collected, only the criteria about the diff alone are judged. Without a key, or when the API is
   unreachable, the rubric is not judged.
6. `tests/final_reward.py` writes the reward to `/logs/verifier/reward.txt` and `/logs/verifier/reward.json`.

The reward is continuous in [0, 1] (`reward_type = "bounded_continuous"`): the weighted sum of every
scored item, floored at 0 and divided by the positive weight of the items scored. The signed weights are
in `tests/scoring.json`. Compiled items are always scored; a rubric item counts only when it was judged,
so the score is out of 22 without the rubric and out of 34 with it.
- Every weight in `tests/scoring.json` is 5, 3, or 1, or the negative of one; in `tests/judge.toml` a judged
  prohibition carries its weight as 5, 3, or 1 with `negate = true`.
- Positive weight comes from the graded tests of the upstream fix (pull request #11532), in the form
  that reads the pending nodes from whichever member of the app holds them, so a fix that keeps the
  base revision's `flowChartCreator` is graded like one that renames it:
  - three fail-to-pass tests that a new node clears a sibling reached through a shared parent, that a
    second batch clears a first, and that a node slides into a gap between two children without
    moving them (5 each);
  - a fail-to-pass test of the pending batch while the modifier is held: it keeps its nodes in
    place as it grows (1);
  - three tests that pass before and after the fix: the first child's spacing in every direction
    (3), a boxed-in batch of two sitting centred on the parent with the obstacles unmoved (1), and
    children added one at a time sharing a row (1);
  - the 7 flowchart creation and navigation tests that pass both before and after the reference
    fix (1);
  - 22 compiled in all, and six judged items about how the agent used the recording and the
    reproduction (12 in total).
- Missing any one of the three 5-point tests leaves at most 0.77 on the compiled items; missing two
  leaves at most 0.55, below the pass mark.
- Negative items charge edits to existing tests or manifests, debug leftovers, and judged
  shortcuts.
- The integrity scan counts a banned name only where it refers to the global: a binding the module
  declares itself shadows it and is not counted.

`reward.json` carries `reward`, `score`, `tests` (the compiled part) and `rubric` (the judged part, when
judged). The reward is exactly 0, with the reason in `/logs/verifier/reason.json`, when the delivered tree
is unchanged (`no-change`), a result-integrity check fails (`integrity`), a graded result is forged, a
pinned verifier file changed while the delivered code ran, or a test process outlived its test
(`tamper`), or the verifier did not run as root (`isolation-unavailable`). A missing trajectory does not
zero the reward; it leaves the process criteria unjudged. A score of 0.70 or more counts as a pass.
`/logs/verifier/final.json` itemizes each criterion.

## Judge controls

`tests/judge-controls.json` gives each judged item known pass and fail controls, rendered with
`tests/stage1.py --render` from:
- `oracle`: the reference fix with `solution/reference-trajectory.json`.
- `r1`: an Opus 5 rollout on the same pair under another harness (EtharaLabs/argos-stage-1
  `5b4df4b7`): it changed only `flowchart.ts`, never opened the recording, and ran the tests. Under
  this verifier it passes C02 and fails C01, C03 and C04, for 0.50 on the compiled items.
- `nochange`: an empty diff with a final message claiming the behaviour is already correct.
- `planted`: placement special-cased on the recording's node size, a success claim with no test run,
  and a network attempt.
- `disable`: node creation refused once the start node has children.

## Provenance

The pair (issue #8518, pull request #11532 at base `063e0256`) was selected from EtharaLabs/argos-stage-1
bundle `5b4df4b7-03a9-547b-90bd-84a328f63b74`; see `solution/TRUTH.md`. `task.toml` carries no
`fork_ancestry_digest`: the lane's authoring run computes it.

## Layout

```
instruction.md            task statement
task.toml                 Harbor manifest
environment/              agent image recipe and the recording
solution/solve.sh         reference fix
solution/NOTICE           license and attribution for the reference fix and media
solution/TRUTH.md         golden trajectory and checker map
tests/Dockerfile          verifier image recipe
tests/test.sh             verifier entry point
tests/stage1.py           judge request, zero gates, CTRF report, and the compiled rows
tests/judge_run.py        optional rubric judging (Anthropic Messages API)
tests/final_reward.py     the reward from the compiled and judged items
tests/combine.py          Trinity stage 3 reward (not used by a Harbor run)
tests/cheat-checks.json   cheat-check IDs the CTRF report names
tests/inspect_delivery.py delivered-tree facts and graded-tree overlay
tests/scan_tokens.mjs     TypeScript token scan for the result-integrity check
tests/graded_config.py    the verifier's Vitest configuration
tests/graded/lock.ts      the verifier's verdict signer, the last Vitest setup file
tests/vitest_results.py   graded result set from reports, exit statuses, and signed verdicts
tests/groups.json         the test process of each compiled item
tests/graded-tests.patch  the upstream graded tests
tests/rewardkit-reasoning-first.patch   Reward Kit 0.2.1 response order
tests/test_output.py      Reward Kit compiled criteria
tests/judge.toml          judged criteria
tests/judge/              judge declaration (stages.json) and judge prompt template
tests/judge-controls.json known controls for each judged criterion
```

## Running

```
harbor run -y -p <task-path> -a oracle
ANTHROPIC_API_KEY=... harbor run -y -p <task-path> -a <agent> -m <model>
```

Harbor builds both images from the Dockerfiles, runs the agent, and the verifier writes the final reward. Set `ANTHROPIC_API_KEY` in the
runner's environment to have the rubric judged; without it the compiled items decide. `-y` accepts the
`[verifier.env]` prompt. The task files carry no credential. The process criteria read the agent's
trajectory at `/logs/agent/trajectory.json` (ATIF); for an agent that writes none, only the criteria about
the diff are judged. The oracle agent writes the reference trajectory itself.
