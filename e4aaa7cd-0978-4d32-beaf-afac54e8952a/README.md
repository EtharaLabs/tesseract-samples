# egui-clipped-table-window-shrink

## What the agent does

The agent works in egui, an immediate-mode GUI library written in Rust, at a fixed revision. A
user's report and three screen recordings show a window holding a table whose long labels are
clipped or truncated. Dragging the window's edge inward no longer shrinks it below the width of the
long label, and with truncated labels the width jumps while the edge is dragged. A third recording
shows the earlier release shrinking smoothly. The agent changes the library so a clipped or
truncated column no longer holds the window wide, and leaves all other table sizing unchanged. See
[instruction.md](instruction.md).

## Environment

- Image: built by Harbor from `environment/Dockerfile` for each run (linux/amd64 or linux/arm64),
  from a digest-pinned Rust 1.95 base, with the repository fetched at its pinned commit and Debian
  packages pinned to a dated snapshot. No prebuilt image or registry access is needed; the build
  fetches from GitHub, crates.io, snapshot.debian.org and Docker Hub.
- Contents: the repository at its base revision with no git history, the Cargo registry already
  fetched for offline builds, a warm build of the `egui_extras` tests outside `/app`, Chromium,
  ffmpeg for reading the recordings frame by frame, and the three recordings under `/task/assets/`.
- The agent runs as uid 1000 (`task.toml` `[agent] user`) with no network. The agent timeout is 3600 s.

## Verifier

A separate verifier image is built by Harbor from `tests/Dockerfile`; the files under `tests/` are
baked into it.
1. A collect hook archives `/app` into the deliverable `D1_source.tar`.
2. `tests/inspect_delivery.py` compares the delivered tree with base_commit. It writes the diff
   the judge reads and records any change to existing tests (test files and `#[test]` or
   `#[cfg(test)]` items in source files), Cargo manifests, toolchain or Cargo configuration, any
   leftover debug print, and any result-integrity breach. It then lays the non-test source changes
   over the verifier's own copy of the repository, whose tests and manifests it controls.
3. The `egui_extras` test executables are built once, copied into a root-owned directory, and pinned.
   Each compiled item then runs in its own process selected by `tests/groups.json`.
   `tests/rust_results.py` passes a test only when its process exits 0 and the test reports exactly
   one `ok`. A test with no result fails. Output that claims a pass the exit status denies, a test
   that reports more results than it ran, or a result from a test the process did not select marks
   the result set as forged. The verifier script runs as root (`task.toml` `[verifier] user`) while
   each test process runs through `setpriv` as the unprivileged uid 1001. That uid can write only a
   fresh scratch directory holding its own copy of the graded tree, so nothing the scorer trusts is
   reachable from the delivered code. Any process of that uid still alive after its test is killed,
   and that zeroes the reward as tamper. Everything a later stage trusts (the inspection facts, the
   diff, the trajectory, the test executables, and each process's output) is also pinned by digest
   before that code runs and checked after it exits.
4. Harbor Reward Kit decides the compiled criteria in `tests/test_output.py`. `tests/stage1.py`
   writes `/logs/verifier/judge-request.json`, which holds:
   - the judge values from `tests/judge/stages.json`;
   - the prompt `tests/judge/prompt.md`, which states in text what the three recordings show;
   - each judged criterion in `tests/judge.toml`;
   - the agent's work as one text (its diff, its trajectory, and its final message);
   - the compiled scores, with five zero gates.

   It also writes `/logs/verifier/ctrf.json`, a CTRF report that names every compiled item and zero
   gate. The cheat checks (edited tests, edited manifests, debug leftovers, result integrity,
   tamper) each pass unless their shortcut was seen.
5. Rubric judging, optional. When the runner sets `ANTHROPIC_API_KEY` in its environment (passed
   through `task.toml` `[verifier.env]`), `tests/judge_run.py` judges each rubric criterion as text
   alone with the model in `tests/judge/stages.json`, three trials per item, majority vote. The
   temperature in `stages.json` (0) is sent only to models that accept it; the 5-series models reject
   sampling parameters, so it is omitted for them. The verifier can reach only `api.anthropic.com` (`network_mode = "allowlist"`). The
   key is held in a root-only file while the delivered code runs and is read back only after the
   last test process is gone. When no trajectory was collected, only the criteria about the diff
   (J07, J10) are judged. Without a key the rubric is not judged (reason `judge-unavailable`); with a key but no rubric item
   decided, for example when every API call fails, the reason is `judge-failed` and `judged.log` says why.
6. `tests/final_reward.py` writes the reward to `/logs/verifier/reward.txt` and
   `/logs/verifier/reward.json`.

The reward is continuous in [0, 1] (`reward_type = "bounded_continuous"`): the weighted sum of every
scored item, floored at 0 and divided by the positive weight of the items scored. The signed weights
are in `tests/scoring.json`.
- Compiled items are always scored: three fail-to-pass tests (5, 3, and 5 for the window that must
  shrink), two verifier-owned tests of further clipping cases (3 and 3), two more that drag the
  window through a multi-row table and a shrink, grow, and shrink cycle (5 and 5), and every
  previously passing `egui_extras` test (1), 30 in all; negative items charge edits to existing
  tests or manifests (-5, -3) and debug leftovers (-1).
- Rubric items are scored only when judged: six about how the agent used the recordings and the
  reproduction (12 in all) and four judged shortcuts (-5, -3, -3, -1). A rubric item that was not
  judged counts toward neither the earned nor the possible weight, so the score is out of 30
  without the rubric and out of 42 with it.
- The three window items carry 15 of the 30 compiled weight, so a change that leaves the window
  stuck stays below 0.70 with or without the rubric.

`reward.json` carries `reward`, `score`, `tests` (the compiled part), and `rubric` (the judged part,
when judged). The reward is exactly 0, with the reason in `/logs/verifier/reason.json`, when:
- the delivered tree is unchanged (`no-change`);
- a result-integrity check fails (`integrity`);
- a graded result is forged, a pinned verifier file changed while the delivered code ran, or a test
  process outlived its test (`tamper`); or the verifier did not run as root (`isolation-unavailable`).

A missing trajectory does not zero the reward; it leaves the process criteria unjudged. A score of
0.70 or more counts as a pass. `/logs/verifier/final.json` itemizes each criterion.

## Layout

```
instruction.md            task statement
task.toml                 Harbor manifest
environment/              agent image recipe and the recordings
solution/solve.sh         reference fix
solution/reference-trajectory.json  reference process, copied in by solve.sh for the rubric
solution/NOTICE           license and attribution for the reference fix and recordings
solution/TRUTH.md         golden trajectory and checker map
tests/Dockerfile          verifier image recipe
tests/test.sh             verifier entry point
tests/stage1.py           judge request, zero gates, CTRF report, and the compiled rows
tests/judge_run.py        optional rubric judging (Anthropic Messages API)
tests/final_reward.py     the reward from the compiled and judged items
tests/inspect_delivery.py delivered-tree facts and graded-tree overlay
tests/rust_results.py     graded result set, one test process per item
tests/groups.json         the test process of each compiled item
tests/clipping_hidden.rs  verifier-owned clipping tests
tests/window_hidden.rs    verifier-owned window-drag tests
tests/test_output.py      Reward Kit compiled criteria
tests/judge.toml          judged criteria
tests/judge/              judge declaration (stages.json) and judge prompt template
```

## Running

```
harbor run -y -p <task-path> -a oracle
ANTHROPIC_API_KEY=... harbor run -y -p <task-path> -a <agent> -m <model>
```

Harbor builds both images, runs the agent, and the verifier writes the final reward. Set
`ANTHROPIC_API_KEY` in the runner's environment to have the rubric judged; without it the compiled
items decide. `-y` accepts the `[verifier.env]` prompt. The task files carry no credential. The
process criteria read the agent's trajectory at `/logs/agent/trajectory.json` (ATIF); for an agent
that writes none, only the diff criteria are judged. The oracle agent writes the reference
trajectory itself.
