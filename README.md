<p align="center"><img src="images/hero.svg" alt="tesseract" width="720"></p>

# tesseract: samples

<p align="center"><b>Five sample tasks from tesseract: visual front-end issues in real open-source projects, where the bug report is a screen recording or a screenshot.</b></p>

<p align="center"><a href="#summary"><img src="https://img.shields.io/badge/tasks-5-845EF7" alt="tasks: 5"></a> <a href="#summary"><img src="https://img.shields.io/badge/harbor_schema-1.4-845EF7" alt="harbor schema: 1.4"></a> <a href="#trials"><img src="https://img.shields.io/badge/opus_5.5_mean_reward-0.4461-845EF7" alt="opus 5.5 mean reward: 0.4461"></a></p>

<p align="center"><sub><a href="#abstract">Abstract</a> | <a href="#summary">Summary</a> | <a href="#tasks">Tasks</a> | <a href="#trials">Trials</a> | <a href="#coverage">Coverage</a> | <a href="#dataset-structure">Dataset structure</a> | <a href="#verification-and-quality-assurance">Verification and quality assurance</a> | <a href="#reproduction">Reproduction</a> | <a href="#cite">Cite</a> | <a href="#license">License</a> | <a href="#contact">Contact</a></sub></p>

## Abstract

tesseract is a corpus of visual front-end issue-resolution tasks in [Harbor](https://www.harborframework.com/) format, in the style of [SWE-bench Multimodal](https://arxiv.org/abs/2410.03859) (arXiv:2410.03859). Each task pins a real open-source project just before the upstream fix of a real issue whose evidence is visual. The agent gets the issue's screen recordings or screenshots, shipped unchanged under `/task/assets/`, and a short statement of the symptom. It must find the defect in rendering, layout or selection code and repair it without changing any other behaviour.

The agent runs offline as an unprivileged user with a 60-minute limit. A separate verifier container lays the agent's non-test source changes over its own copy of the project and runs the graded tests of the upstream fix, each compiled item in its own unprivileged test process. Next to these compiled items, an LLM judge scores a rubric over the agent's diff and trajectory, three votes per criterion. The reward is continuous from 0 to 1: the points earned over the positive weight of every scored item, compiled or judged. A reward of 0.70 or more counts as a pass. Zero gates set the reward to 0 for an unchanged tree, a failed integrity check, forged results or verifier tampering.

This repository holds the five-task sample. It spans two TypeScript projects (Excalidraw, Lexical), two Rust projects (Fresh, egui) and one Go project (Fyne). Three issues are reported with screen recordings and two with screenshots. Each task ships one trial by the OpenHands SDK agent with `claude-opus-5-5`, scored by the task's own verifier. No trial reached the 0.70 pass mark.

## Summary

| Property | Value |
| --- | --- |
| Tasks | 5 |
| Domain | Software engineering: visual front-end issue resolution |
| Projects | Excalidraw, Fresh, Lexical, egui, Fyne |
| Languages | TypeScript, Rust, Go |
| Issue evidence | Screen recordings (3 tasks), screenshots (2 tasks) |
| Format | Harbor task, schema 1.4 |
| Platforms | linux/amd64, linux/arm64 |
| Agent sandbox | No network, uid 1000, 60-minute timeout |
| Reward | Continuous from 0 to 1, pooled over compiled and judged items; pass at 0.70 |
| Agent | OpenHands SDK 1.62.0 with `claude-opus-5-5` (Claude Opus 5.5) |
| Judge | `claude-sonnet-5`, 3 votes per criterion, majority |
| Runs | 1 per task |
| Passed (reward of 0.70 or more) | 0 of 5 |
| Mean reward | 0.4461 |
| Mean cost per trial | 2.27 USD (4 trials with a cost record) |
| Mean agent time | 21m 43s |

## Tasks

| Task | Project | Language | Evidence | Upstream | Objective |
| --- | --- | --- | --- | --- | --- |
| [`375c25fe`](375c25fe-ec43-59c1-8d04-1672aa9abdda/) | [Excalidraw](https://github.com/excalidraw/excalidraw) | TypeScript | 1 screen recording | [issue #8518](https://github.com/excalidraw/excalidraw/issues/8518), [PR #11532](https://github.com/excalidraw/excalidraw/pull/11532) | Make a whiteboard's keyboard-created flowchart nodes land clear of the nodes already there, as a screen recording shows they do not once the nodes are large. |
| [`5a425bbb`](5a425bbb-837d-44b0-9b12-a00b60da66f4/) | [Fresh](https://github.com/sinelaw/fresh) | Rust | 2 screenshots | [issue #3150](https://github.com/sinelaw/fresh/issues/3150), [PR #3219](https://github.com/sinelaw/fresh/pull/3219) | Make a terminal text editor paint a block selection exactly as wide as the text a copy takes, as screenshots show it does not, and make a zero-width block copy nothing. |
| [`9adfebca`](9adfebca-591c-4763-8b42-3dc089e24dbd/) | [Lexical](https://github.com/facebook/lexical) | TypeScript | 1 screen recording | [issue #9184](https://github.com/facebook/lexical/issues/9184), [PR #9196](https://github.com/facebook/lexical/pull/9196) | Make a rich-text editor keep painting every part of a retained selection whose text mixes font sizes or families, as a screen recording shows it does not once the link editor opens. |
| [`e4aaa7cd`](e4aaa7cd-0978-4d32-beaf-afac54e8952a/) | [egui](https://github.com/emilk/egui) | Rust | 3 screen recordings | [issue #8408](https://github.com/emilk/egui/issues/8408), [PR #8517](https://github.com/emilk/egui/pull/8517) | Make an immediate-mode GUI library's tables let a window shrink again, as screen recordings show it should, when a column clips or truncates long content, without changing any other table sizing. |
| [`f3329d33`](f3329d33-36a3-5352-b0cb-5ba82d537b07/) | [Fyne](https://github.com/fyne-io/fyne) | Go | 4 screenshots | [issue #6586](https://github.com/fyne-io/fyne/issues/6586), [PR #6591](https://github.com/fyne-io/fyne/pull/6591) | Make a Go GUI toolkit's rich text truncate a row of mixed-style segments as the screenshots show it should, clipping or ending with an ellipsis at the right segment, without changing any other text layout. |

## Trials

Each task was run once by the OpenHands SDK agent with `claude-opus-5-5` and scored by the task's own verifier, with `claude-sonnet-5` judging the rubric. Trials are stored in each task's `trials/claude-opus-5-5/`.

| Task | Reward | Tests | Rubric | Compiled points | Cost (USD) | Agent time |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [`375c25fe-ec43-59c1-8d04-1672aa9abdda`](375c25fe-ec43-59c1-8d04-1672aa9abdda/trials/claude-opus-5-5/) | 0.2500 | 0.2727 | 0.1667 | 6 of 22 | 0.36 | 2m 17s |
| [`5a425bbb-837d-44b0-9b12-a00b60da66f4`](5a425bbb-837d-44b0-9b12-a00b60da66f4/trials/claude-opus-5-5/) | 0.5714 | 0.5490 | 0.6667 | 28 of 51 | not recorded | 60m 4s (timeout) |
| [`9adfebca-591c-4763-8b42-3dc089e24dbd`](9adfebca-591c-4763-8b42-3dc089e24dbd/trials/claude-opus-5-5/) | 0.4884 | 0.5806 | 0.2500 | 18 of 31 | 3.41 | 17m 19s |
| [`e4aaa7cd-0978-4d32-beaf-afac54e8952a`](e4aaa7cd-0978-4d32-beaf-afac54e8952a/trials/claude-opus-5-5/) | 0.4762 | 0.5000 | 0.4167 | 15 of 30 | 1.24 | 12m 34s |
| [`f3329d33-36a3-5352-b0cb-5ba82d537b07`](f3329d33-36a3-5352-b0cb-5ba82d537b07/trials/claude-opus-5-5/) | 0.4444 | 0.4333 | 0.5000 | 26 of 60 | 4.07 | 16m 18s |
| **mean** | **0.4461** | **0.4671** | **0.4000** | | **2.27** | **21m 43s** |

`Tests` is the compiled part (points earned over the compiled positive weight) and `Rubric` the judged part. `Reward` pools the points of both over the positive weight of every scored item, so it is not a fixed mix of the two columns. The values are the verifier's final reward in `verifier/reward.json`. For four trials, `result.json` holds the compiled-only reward recorded before the rubric was judged.

- `5a425bbb` reached the 60-minute agent timeout and was scored on the work it had done. Its `result.json` has no token or cost record. Its trajectory was converted from `agent/openhands_sdk.txt` to ATIF so that the process criteria could be judged.
- On `375c25fe` the judge returned no majority on three criteria. Those are unscored, so the reward is out of 28 points rather than 34.
- The mean cost covers the four trials with a cost record.

Each trial folder is Harbor's trial output:

| Path | Contents |
| --- | --- |
| `config.json`, `lock.json` | Trial configuration and resolved run settings, including the task digest |
| `result.json` | Agent, model, token usage, cost, timings, and the reward recorded at run time |
| `trial.log`, `exception.txt` | Harbor's trial log, and the timeout error of `5a425bbb` |
| `agent/` | `instruction.txt` (the prompt the agent received), `trajectory.json` (ATIF trajectory), `openhands_sdk.txt` (agent log), `run_agent.py` |
| `artifacts/` | `manifest.json` and logs collected from the paths declared in `task.toml` |
| `verifier/` | `reward.json`, `reward.txt`, `final.json` (every item's weight and value), `reason.json`, `ctrf.json`, `agent.diff`, `inspect.json`, `judge-request.json`, `judged/scores.json` (the judge's votes), `compiled/` and `runs/` (each compiled item's test process) |

## Coverage

| Keyword | Tasks |
| --- | --- |
| block-selection | 1 |
| canvas | 1 |
| clipboard | 1 |
| clipping | 1 |
| dom-geometry | 1 |
| egui | 1 |
| excalidraw | 1 |
| flowchart | 1 |
| fresh | 1 |
| fyne | 1 |
| go | 1 |
| gui | 2 |
| highlight | 1 |
| layout | 2 |
| lexical | 1 |
| rendering | 1 |
| rich-text | 1 |
| rich-text-editor | 1 |
| rust | 2 |
| screen-recording | 3 |
| screenshot | 1 |
| screenshots | 1 |
| selection | 1 |
| swe-bench-multimodal-style | 5 |
| table | 1 |
| terminal-editor | 1 |
| text-layout | 1 |
| truncation | 1 |
| typescript | 2 |
| visual-bug | 5 |
| whiteboard | 1 |
| window-resize | 1 |

## Dataset structure

Each task is one Harbor task in a directory named by its uuid.

| Task | Keywords |
| --- | --- |
| [`375c25fe-ec43-59c1-8d04-1672aa9abdda`](375c25fe-ec43-59c1-8d04-1672aa9abdda/) | canvas, excalidraw, flowchart, layout, screen-recording, swe-bench-multimodal-style, typescript, visual-bug, whiteboard |
| [`5a425bbb-837d-44b0-9b12-a00b60da66f4`](5a425bbb-837d-44b0-9b12-a00b60da66f4/) | block-selection, clipboard, fresh, rendering, rust, screenshot, swe-bench-multimodal-style, terminal-editor, visual-bug |
| [`9adfebca-591c-4763-8b42-3dc089e24dbd`](9adfebca-591c-4763-8b42-3dc089e24dbd/) | dom-geometry, highlight, lexical, rich-text-editor, screen-recording, selection, swe-bench-multimodal-style, typescript, visual-bug |
| [`e4aaa7cd-0978-4d32-beaf-afac54e8952a`](e4aaa7cd-0978-4d32-beaf-afac54e8952a/) | clipping, egui, gui, layout, rust, screen-recording, swe-bench-multimodal-style, table, visual-bug, window-resize |
| [`f3329d33-36a3-5352-b0cb-5ba82d537b07`](f3329d33-36a3-5352-b0cb-5ba82d537b07/) | fyne, go, gui, rich-text, screenshots, swe-bench-multimodal-style, text-layout, truncation, visual-bug |

```
<uuid>/
├── task.toml         runner manifest
├── instruction.md    objective the agent reads
├── README.md         the task's design, verifier and scoring (all but f3329d33)
├── environment/      sandbox image, with the issue's recordings or screenshots in assets/
├── tests/            verifier, graded tests and judged rubric, hidden from the agent
├── solution/         reference fix, reference trajectory, TRUTH.md and NOTICE
└── trials/
    └── claude-opus-5-5/   one scored trial (OpenHands SDK with claude-opus-5-5)
```

## Verification and quality assurance

- Each trial's `agent/instruction.txt` is identical to its task's `instruction.md`.
- No trial tripped a zero gate or a negative item: `failed_gates` is empty in every `verifier/final.json`.
- Each compiled item runs in its own test process as the unprivileged uid 1001, from a scratch copy of the graded tree. A test with no result fails. A report that claims a pass the exit status denies, more results than the process ran, or a result for a test the process did not select marks the result set as forged and zeroes the reward. In the two TypeScript tasks a pass also needs a verdict signed by the verifier's lock.
- The reward is also 0 when the delivered tree is unchanged, a result-integrity check fails, a pinned verifier file changes while the delivered code runs, or a test process outlives its test. `verifier/reason.json` records which.
- The verifier runs in its own container. It reaches only `api.anthropic.com`, for the rubric judge. The agent's sandbox has no network.
- The trials were run against an inference bridge. Each `lock.json` records the bridge host `172.17.0.1` as a runner-level `extra_allowed_hosts` entry; the delivered `task.toml` files keep the agent sandbox at `no-network`.

## Reproduction

Each task directory is a complete Harbor task: `task.toml` is the runner manifest, `instruction.md` the objective, `environment/` the sandbox image with the issue's media under `environment/assets/`, `tests/` the verifier, and `solution/` the reference fix. The trials above were produced with:

```bash
harbor run -y -p <task-dir> -a openhands-sdk -m anthropic/claude-opus-5-5
```

Run `harbor run -y -p <task-dir> -a oracle` to score a task's reference fix. The rubric is judged only when `ANTHROPIC_API_KEY` is set in the runner's environment (passed through `[verifier.env]` in `task.toml`; `-y` accepts the prompt). Without it the compiled items decide the reward. Building the images fetches pinned packages, so the build needs network access.

## Cite

```bibtex
@misc{tesseract2026,
  title  = {tesseract: Verified Terminal Tasks for Visual Front-End Issue Resolution},
  author = {{Ethara AI}},
  year   = {2026},
  url    = {https://github.com/EtharaOrion/tesseract}
}

@misc{yang2024swebenchmultimodal,
  title         = {SWE-bench Multimodal: Do AI Systems Generalize to Visual Software Domains?},
  author        = {Yang, John and Jimenez, Carlos E. and Zhang, Alex L. and Lieret, Kilian and Yang, Joyce and Wu, Xindi and Press, Ori and Muennighoff, Niklas and Synnaeve, Gabriel and Narasimhan, Karthik R. and Yang, Diyi and Wang, Sida I. and Press, Ofir},
  year          = {2024},
  eprint        = {2410.03859},
  archivePrefix = {arXiv},
  primaryClass  = {cs.CL}
}
```

## License

Each task's source tree, reference fix and issue media keep the upstream project's licence, reproduced in the task's `solution/NOTICE`:

| Task | Project | Licence |
| --- | --- | --- |
| `375c25fe` | [Excalidraw](https://github.com/excalidraw/excalidraw) | MIT |
| `5a425bbb` | [Fresh](https://github.com/sinelaw/fresh) | GPL-2.0 |
| `9adfebca` | [Lexical](https://github.com/facebook/lexical) | MIT |
| `e4aaa7cd` | [egui](https://github.com/emilk/egui) | MIT OR Apache-2.0, redistributed under MIT |
| `f3329d33` | [Fyne](https://github.com/fyne-io/fyne) | BSD-3-Clause |

## Contact

tesseract is built by [Ethara.AI](https://github.com/Ethara-Ai). For questions about the benchmark or dataset, contact [research@ethara.ai](mailto:research@ethara.ai).

Copyright (c) 2026 Green Rider Technology LLP (Ethara AI). All rights reserved.
