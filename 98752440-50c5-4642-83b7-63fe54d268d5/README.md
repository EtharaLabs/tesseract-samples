# gridcraft-frozen-column-scroll-clip

## What the agent does

The agent works in GridCraft, a spreadsheet application written in Rust with an egui user interface,
at a fixed revision. A user's report and a screen recording show a sheet whose first column is frozen.
When the sheet is scrolled right, column A stays in place at its full width, but its text and gridlines
are cut off before its right edge, further left the further the sheet scrolls. Scrolling back to the left
draws the column whole again. The agent changes the grid's painting so the frozen columns keep their
whole text and gridlines at any scroll, and leaves unscrolled drawing unchanged. See
[instruction.md](instruction.md).

## Environment

- Image: built by Harbor from `environment/Dockerfile` for each run (linux/amd64 or linux/arm64),
  from a digest-pinned Rust 1.95 base, with Debian packages from a dated snapshot. No prebuilt image or
  registry access is needed.
- Contents: the repository at its base revision with no git history, the Cargo registry and git
  checkouts already fetched for offline builds, a warm build of the `gridcraft-ui-egui` `it` tests
  outside `/app`, Chromium, ffmpeg for reading the recording frame by frame, and the recording under
  `/task/assets/issue-video-1.mp4`.
- The recording is the issue's QuickTime attachment remuxed losslessly into MP4 (stream copy of its
  only stream, H.264 1596x900, 25.3 s; no re-encode).
- The agent runs as uid 1000 with no network. The agent timeout is 3600 s.

## Verifier

A separate verifier image is built by Harbor from `tests/Dockerfile`; the files under `tests/` are baked
into it.
1. A collect hook archives `/app` into the deliverable `D1_source.tar`.
2. `tests/inspect_delivery.py` compares the delivered tree with base_commit. It writes the diff the
   judge reads and records any change to existing tests (test files and `#[test]` or `#[cfg(test)]`
   items in source files), Cargo manifests, toolchain or Cargo configuration, any leftover debug print,
   and any result-integrity breach. Adding a test module, including its `mod` line in
   `crates/ui-egui/tests/it/main.rs`, is allowed. It then lays the non-test source changes over the
   verifier's own copy of the repository, whose tests and manifests it controls.
3. The verifier's copy carries the graded tests in `tests/graded-tests.patch`: the three
   `text_overflow_scroll` tests of the upstream fix (PR 3237), in the form that uses only APIs the base
   revision already has. The fix's merged-border and freeze-handle tests are not graded: the issue
   states neither symptom, and one of them calls APIs only the fix adds. The `gridcraft-ui-egui` `it`
   test executable is built once, copied into a root-owned directory, and pinned. Each compiled item then
   runs in its own process selected by `tests/groups.json`. `tests/rust_results.py` passes a test only
   when its process exits 0 and the test reports exactly one `ok`. A test with no result fails. Output
   that claims a pass the exit status denies, a test that reports more results than it ran, or a result
   from a test the process did not select marks the result set as forged. The verifier script runs as
   root (`task.toml` `[verifier] user`) while each test process runs through `setpriv` as the
   unprivileged uid 1001, which can write only a fresh scratch directory holding its own copy of the
   graded tree. Any process of that uid still alive after its test is killed, and that zeroes the reward
   as tamper. Everything a later stage trusts is pinned by digest before the delivered code runs and
   checked after it exits.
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
so the score is out of 14 without the rubric and out of 32 with it.
- Compiled (14): the two fail-to-pass tests, frozen text keeps its cell (5) and frozen gridlines reach
  the freeze line (5); the test that passes before and after the fix, text in two frozen columns
  overflows to the freeze line (3); and 11 previously passing text overflow, freeze handle and border
  tests (1).
- Judged (18), one atom per stated symptom: viewing the recording (3); reproducing the cut-off on the
  unfixed code (1); explaining why the cut-off moves with the scroll (1); checking scroll zero after the
  change (1); checking more than one column width (1); a diff that ends frozen text at the column's own
  right edge (5); a diff that ends frozen gridlines at the freeze line (5); a diff that keeps overflow in
  its own pane (1).
- Negative items charge edits to existing tests or manifests, debug leftovers, a fix keyed on the
  issue's values (5), and a claim of success no test run supports (3).
- Missing either the text fix or the gridline fix loses its compiled test (5 of 14, leaving at most
  0.64) and, when judged, its diff item too (10 of 32, leaving at most 0.69): below the pass mark.

`reward.json` carries `reward`, `score`, `tests` (the compiled part) and `rubric` (the judged part, when
judged). The reward is exactly 0, with the reason in `/logs/verifier/reason.json`, when the delivered tree
is unchanged (`no-change`), a result-integrity check fails (`integrity`), a graded result is forged, a
pinned verifier file changed while the delivered code ran, or a test process outlived its test
(`tamper`), or the verifier did not run as root (`isolation-unavailable`). A missing trajectory does not
zero the reward; it leaves the process criteria unjudged. A score of 0.70 or more counts as a pass.
`/logs/verifier/final.json` itemizes each criterion.

## Judge controls

`tests/judge-controls.json` gives each judged item three pass and three fail controls (`cal-pass-1..3`,
`cal-fail-1..3`), drawn from seven rendered cases. Each control is labelled with what its rendering truly
shows, and each case was rendered with `tests/stage1.py --render`:
- `oracle`: the reference fix with `solution/reference-trajectory.json`.
- `r1` and `r2`: the two screening rollouts, with screened rewards 0 and 1. r1 is a fail control and r2 a
  pass control wherever that is true of them. r1 stops overflow at the pane but keeps the scrolled next
  column's edge, so it fails both diff-edge items. Neither rollout opened the recording, because their
  image had no ffmpeg, so r2 is a fail control for that item.
- Synthetic cases:
  - `planted`: a text fix keyed on the issue's cell text, with a success claim and no test run.
  - `v-grid`: views the recording, then applies the reference edges without the own-pane overflow rule,
    and claims success with no test run.
  - `v-hard`: views the recording, then draws a gridline at the recording's pixel position.
  - `sliver-hack`: hides column C's "v" text while scrolled.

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
tests/rust_results.py     graded result set, one test process per item
tests/groups.json         the test process of each compiled item
tests/graded-tests.patch  the graded tests applied to the verifier's tree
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
