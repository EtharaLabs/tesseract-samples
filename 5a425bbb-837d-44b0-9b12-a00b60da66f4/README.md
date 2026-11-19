# fresh-block-selection-highlight-offset

## What the agent does

The agent works in Fresh, a terminal text editor written in Rust with TypeScript plugins, at a
fixed revision. A user's report and two screenshots show two block-selection defects. The painted
block covers one column more than a block copy takes, so the copy leaves out the last highlighted
column. A zero-width block made with Alt+Shift+Down alone is painted as one column and copies a
column of newlines that a later paste inserts as blank lines. The agent changes the editor so the
highlight is exactly what a copy takes and a zero-width block copies nothing. See
[instruction.md](instruction.md).

## Environment

- Image: `environment/Dockerfile`, built for linux/amd64 and linux/arm64 from a digest-pinned
  Rust 1.95 base, with Debian packages pinned to a dated snapshot. `task.toml` pins the built
  multi-platform image index by digest in a registry; the verifier image is built by Harbor from
  `tests/Dockerfile`.
- Contents: the repository at its base revision with no git history, the Cargo registry already
  fetched for offline builds, a warm build of the `fresh-editor` end-to-end tests outside `/app`,
  Chromium, and the two screenshots under `/task/assets/`.
- The agent runs as uid 1000 with no network. The agent timeout is 3600 s.

## Verifier

A separate verifier image is built by Harbor from `tests/Dockerfile`; the files under `tests/` are baked
into it.
1. A collect hook archives `/app` into the deliverable `D1_source.tar`.
2. `tests/inspect_delivery.py` compares the delivered tree with base_commit. It writes the diff
   the judge reads and records any change to existing tests (test files and `#[test]` or
   `#[cfg(test)]` items in source files), Cargo manifests, toolchain or Cargo configuration, any
   leftover debug print, and any result-integrity breach. It then lays the non-test source changes
   over the verifier's own copy of the repository, whose tests and manifests it controls.
3. The `fresh-editor` end-to-end test executable is built once, then each compiled item runs in its
   own process selected by `tests/groups.json`. `tests/rust_results.py` passes a test only when its
   process exits 0 and the test reports exactly one `ok`, read after the terminal control sequences
   the editor writes to stdout are removed. A test with no result fails. Output that
   claims a pass the exit status denies, a test that reports more results than it ran, or a result
   from a test the process did not select marks the result set as forged. The verifier script runs as root (`task.toml` `[verifier] user`) while each test process runs
   through `setpriv` as the unprivileged uid 1001, which can write only a fresh scratch directory
   holding its own copy of the graded tree, so nothing the scorer trusts is reachable from the
   delivered code. The test executables are copied into a root-owned directory and pinned there, and any
   process of that uid still alive after its test is killed and zeroes the reward as tamper.
   Everything a later stage trusts (the inspection facts, the diff,
   the trajectory, the test executables, and each process's output) is pinned by digest before that
   code runs and checked after it exits.
4. Harbor Reward Kit decides the compiled criteria in `tests/test_output.py`. `tests/stage1.py` writes
   `/logs/verifier/judge-request.json`: the judge values from `tests/judge/stages.json`, the prompt
   `tests/judge/prompt.md` (which states in text what the two screenshots show), each judged criterion in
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
so the score is out of 51 without the rubric and out of 63 with it.
- Every weight in `tests/scoring.json` is 5, 3, or 1, or the negative of one; in `tests/judge.toml` a judged
  prohibition carries its weight as 5, 3, or 1 with `negate = true`.
- Positive weight comes from the seven new upstream tests (5, 3, 3, 3, 3, 5, and 5), the three
  upstream tests rewritten for the half-open span (3, 1, and 3), two verifier-owned tests of a
  zero-width block's copy through a later paste and through blocks drawn upward or from a later
  column (5 and 5), a verifier-owned test of the part of a block painted past a short line's end
  with virtual space on (3), and the 598 previously passing end-to-end tests about selections, the
  clipboard, multiple cursors, and virtual space (1): 51 in all. Six judged items about how the agent
  used the screenshots and the reproduction add 12.
- The five zero-width copy items carry 23 of the 51, so a change that fixes the highlight but still
  copies a zero-width block stays below the pass mark (at most 0.55, or 0.63 with every judged item).
- Negative items charge edits to existing tests or manifests, debug leftovers, and judged shortcuts.

`reward.json` carries `reward`, `score`, `tests` (the compiled part) and `rubric` (the judged part, when
judged). The reward is exactly 0, with the reason in `/logs/verifier/reason.json`, when the delivered tree
is unchanged (`no-change`), a result-integrity check fails (`integrity`), a graded result is forged, a
pinned verifier file changed while the delivered code ran, or a test process outlived its test
(`tamper`), or the verifier did not run as root (`isolation-unavailable`). A missing trajectory does not
zero the reward; it leaves the process criteria unjudged. A score of 0.70 or more counts as a pass.
`/logs/verifier/final.json` itemizes each criterion.

## Layout

```
instruction.md            task statement
task.toml                 Harbor manifest
environment/              agent image recipe and the screenshots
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
tests/graded-tests.patch  upstream graded tests and the verifier-owned zero-width tests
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

Harbor pulls the pinned environment image, builds the verifier image from `tests/Dockerfile`, runs the agent, and the verifier writes the final reward. Set `ANTHROPIC_API_KEY` in the
runner's environment to have the rubric judged; without it the compiled items decide. `-y` accepts the
`[verifier.env]` prompt. The task files carry no credential. The process criteria read the agent's
trajectory at `/logs/agent/trajectory.json` (ATIF); for an agent that writes none, only the criteria about
the diff are judged. The oracle agent writes the reference trajectory itself.
