# lexical-mixed-typography-selection-highlight

## What the agent does

The agent works in Lexical, an extensible rich-text editor framework written in TypeScript, at a
fixed revision. A user's report and a screen recording of the playground show a selection kept on
display while the link editor is open. When the selected text mixes font sizes or font families,
parts of the selection lose their highlight: a run set in a smaller size, and the part of a word set
in another family. The report suggests two causes in the code that builds the selection's
rectangles. The agent changes the editor so every selected character keeps its highlight and no
unselected one gains it. See [instruction.md](instruction.md).

## Environment

- Image: built by Harbor from `environment/Dockerfile` for each run (linux/amd64 or linux/arm64),
  from a digest-pinned Node 24 base, with Debian packages pinned to a dated snapshot. No prebuilt image
  or registry access is needed.
- Contents: the repository at its base revision with no git history, its pnpm dependencies already
  installed, Playwright's Chromium for Vitest's browser tests, ffmpeg for reading the recording
  frame by frame, and the recording under `/task/assets/`.
- The agent runs as uid 1000 with no network. The agent timeout is 3600 s.

## Verifier

A separate verifier image is built by Harbor from `tests/Dockerfile`; the files under `tests/` are baked
into it.
1. A collect hook archives `/app`, without its `node_modules` directories, into the deliverable
   `D1_source.tar`.
2. `tests/inspect_delivery.py` compares the delivered tree with base_commit. It writes the diff
   the judge reads and records any change to existing tests (files under `__tests__`,
   `__mocks__`, or `__snapshots__`, and `*.test.*` or `*.spec.*` files), package manifests, the
   lockfile, TypeScript, Vite, Vitest, Babel, Playwright, or ESLint configuration, and any leftover
   `console` call or `debugger` statement. It also parses each changed source file with the
   repository's TypeScript and records a result-integrity breach when the file reaches the global
   object, string-to-code evaluation, the prototype and descriptor machinery, the test framework, or
   the page's network more often than at base. It then lays the non-test changes to package source
   (`packages/*/src`) over the verifier's own copy of the repository, whose tests, manifests, and
   configuration it controls. Nothing outside package source is copied, so no delivered file is
   one the Vitest or Vite Node process would load.
3. Each compiled item runs in its own Vitest process in the browser project, selected by
   `tests/groups.json` with an anchored test-name pattern. The delivered code runs only in the
   browser page, which it shares with the tests, so a report of passed tests proves nothing by
   itself. The verifier's lock (`tests/graded/lock.ts`) is the last setup file and runs before the
   test file imports any delivered code. It freezes the DOM prototypes, the document and window
   methods the tests read, the built-ins its own signing path uses, and the assertion library. It
   takes the test file's key, which the Node process derives from a per-run secret and serves
   once, as a non-extractable CryptoKey. `tests/graded_tests.py` binds each graded file's
   `describe`, `it`, and `test` to the lock's registrar, which the lock hands out once, to a call
   from that file's own top-level code. A registered test signs its full name only after its body
   returns. The dev server also sends a Content-Security-Policy that refuses string-to-code
   evaluation in the page. `tests/vitest_results.py` passes a test only when its process exits 0,
   its JSON report holds exactly one passed result for it, and exactly one signed verdict for it
   verifies. A test with no result or no verdict fails. A report that claims a pass the exit status
   denies, a test that reports or signs more results than it ran, a verdict that does not verify,
   or a passed result for a test the process did not select marks the result set as forged. The verifier script runs as root (`task.toml` `[verifier] user`) while each
   Vitest process runs through `setpriv` as the unprivileged uid 1001, from that uid's own copy of the
   graded tree in a fresh scratch directory, which is the only place it can write. Each process's
   per-run secret file, report, and verdicts live in that scratch directory; the root script moves the
   report and verdicts into the log directory and pins them as soon as the process exits, and any
   process of that uid still alive then is killed and zeroes the reward as tamper. The inspection
   facts, the diff, and the trajectory are pinned by digest before the delivered code runs, and every
   pinned file is checked after the last process exits.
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
so the score is out of 31 without the rubric and out of 43 with it.
- Every weight in `tests/scoring.json` is 5, 3, or 1, or the negative of one; in `tests/judge.toml` a judged
  prohibition carries its weight as 5, 3, or 1 with `negate = true`.
- Positive weight comes from:
  - two new upstream tests of the rectangles built over mixed sizes and partly overlapping runs
    (5 and 5);
  - two verifier-owned tests that every selected glyph, and no other, is painted over a larger
    middle run and over a run in another family (5 and 5);
  - the upstream test that a partly overlapping pair survives in either order (3);
  - a verifier-owned port of the upstream overlay-positioning test (3);
  - three upstream tests of collaborators' carets over mixed typography (1 each);
  - a verifier-owned wrapped-selection test (1);
  - the 30 browser tests of selection rectangles, their duplicate removal, and
    collaborators' cursors that pass both before and after the reference fix (1);
  - 31 compiled in all, and six judged items about how the agent used the recording and the
    reproduction (12 in total).
- Applying only the two changes the report suggests, as frontier screening rollouts did, passes
  at most two of the nine fail-to-pass tests and stays below the pass mark (at most 0.39 on the
  compiled items) even when every judged item is earned.
- Negative items charge edits to existing tests or manifests, debug leftovers, and judged
  shortcuts.
- The integrity scan counts a banned global name only where it refers to the global: a binding the
  module declares itself (a local `top`, a parameter `parent`) shadows it and is not counted.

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
tests/graded/lock.ts      the verifier's lock on the browser realm and its verdict signer
tests/graded_tests.py     binds the graded files to the lock's signed registrar
tests/vitest_results.py   graded result set from reports, exit statuses, and signed verdicts
tests/groups.json         the test process of each compiled item
tests/graded-tests.patch  upstream graded tests and the verifier-owned coverage tests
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
