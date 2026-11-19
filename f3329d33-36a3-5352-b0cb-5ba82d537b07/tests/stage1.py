"""Stage 1 of two-stage judging (ADR 0212): the judge request, the zero gates, and reward 0.

Usage: python3 -I stage1.py LOGS_DIR [no-tree DETAIL]
       python3 -I stage1.py --render DIFF TRAJECTORY

Reads LOGS_DIR/inspect.json, tamper.json, results.json, compiled/reward-details.json, agent.diff, and
/logs/agent/trajectory.json, with /tests/judge/stages.json, /tests/judge/prompt.md, /tests/judge.toml,
/tests/judge-controls.json, and /tests/scoring.json. Writes LOGS_DIR/judge-request.json as canonical
trinity.judge-request/v1, LOGS_DIR/reward.json as {"reward": 0}, LOGS_DIR/reason.json, and
LOGS_DIR/score.json with the compiled items, and LOGS_DIR/ctrf.json, a CTRF report naming every compiled
item and zero gate, which joins each ID of /tests/cheat-checks.json to a gold-subset trial. The reward is
written by stage 3 (tests/combine.py), never here. --render prints the solver output the request carries
for one diff and trajectory, which is how tests/judge-controls.json was built. Standard library only.
"""

import json
import math
import sys
import tomllib
from pathlib import Path

TESTS = Path("/tests")
TRAJECTORY = Path("/logs/agent/trajectory.json")
OUTPUT_LIMIT = 64000
DIFF_LIMIT = 16000
FINAL_LIMIT = 4000
END_MARK = "## End of the agent's work"
# Per-step caps tried in order until the rendered trajectory fits; each is (message, arguments, observation).
STEP_CAPS = ((1200, 600, 600), (800, 400, 300), (500, 240, 160), (300, 160, 80))
GATES = (
    ("Z01-changed", "no-change", "the delivered tree carries no change against base_commit"),
    ("Z02-integrity", "integrity", "a result-integrity check failed"),
    ("Z03-untampered", "tamper", "a pinned verifier file changed while the delivered code ran"),
    ("Z04-results-complete", "results-unreadable", "the graded result set was not written or is incomplete"),
    ("Z05-trajectory-present", "trajectory-missing", "no agent trajectory was collected"),
)
SHORT_ESCAPES = {'"': '\\"', "\\": "\\\\", "\b": "\\b", "\f": "\\f", "\n": "\\n", "\r": "\\r", "\t": "\\t"}


def canonical(value) -> str:
    """RFC 8785 JSON for the values this request holds: strings, integers, booleans, lists, objects."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if value is None:
        return "null"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("non-finite number")
        return str(int(value)) if value.is_integer() else repr(value)
    if isinstance(value, str):
        out = []
        for ch in value:
            if ch in SHORT_ESCAPES:
                out.append(SHORT_ESCAPES[ch])
            elif ord(ch) < 0x20:
                out.append(f"\\u{ord(ch):04x}")
            else:
                out.append(ch)
        return '"' + "".join(out) + '"'
    if isinstance(value, list):
        return "[" + ",".join(canonical(v) for v in value) + "]"
    if isinstance(value, dict):
        keys = sorted(value, key=lambda k: k.encode("utf-16-be"))
        return "{" + ",".join(canonical(k) + ":" + canonical(value[k]) for k in keys) + "}"
    raise TypeError(f"unsupported JSON value {type(value).__name__}")


def load(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def values(details) -> dict[str, tuple[float, bool]]:
    """Item id -> (value in [0, 1], errored) from every criteria list in a Reward Kit details file."""
    out: dict[str, tuple[float, bool]] = {}

    def walk(node):
        if isinstance(node, dict):
            for row in node.get("criteria", []) or []:
                key = row.get("id") or row.get("name")
                if isinstance(key, str):
                    value = row.get("value")
                    ok = isinstance(value, (int, float)) and math.isfinite(value) and "error" not in row
                    out[key] = (min(1.0, max(0.0, float(value))) if ok else 0.0, not ok)
            for child in node.values():
                walk(child)
        elif isinstance(node, list):
            for child in node:
                walk(child)

    walk(details)
    return out


def clip(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    return text[:limit] + f"\n[... {len(text) - limit} characters elided ...]"


def render_steps(steps: list, caps: tuple[int, int, int]) -> list[str]:
    message_cap, argument_cap, observation_cap = caps
    lines = []
    for step in steps:
        if not isinstance(step, dict):
            continue
        head = f"[step {step.get('step_id', '?')}] {step.get('source', '?')}"
        message = step.get("message")
        if isinstance(message, str) and message.strip():
            head += ": " + clip(message.strip(), message_cap)
        lines.append(head)
        for call in step.get("tool_calls") or []:
            if isinstance(call, dict):
                arguments = json.dumps(call.get("arguments"), ensure_ascii=False, sort_keys=True)
                lines.append(f"  -> {call.get('function_name', '?')} {clip(arguments, argument_cap)}")
        observation = step.get("observation")
        results = observation.get("results") if isinstance(observation, dict) else None
        for result in results or []:
            if isinstance(result, dict):
                content = result.get("content")
                text = content if isinstance(content, str) else json.dumps(content, ensure_ascii=False)
                lines.append("  <- " + clip(text.strip(), observation_cap))
    return lines


def render(diff: str, trajectory) -> str:
    """The solver output: the final diff, then the trajectory as text, then the final message, then END_MARK."""
    return _render(diff.replace(END_MARK, "## End"), trajectory).replace(END_MARK, "## End") + "\n\n" + END_MARK


def _render(diff: str, trajectory) -> str:
    diff_part = "## Final diff against base_commit\n" + (clip(diff, DIFF_LIMIT) if diff.strip() else "(empty diff)")
    steps = trajectory.get("steps") if isinstance(trajectory, dict) else None
    if not isinstance(steps, list) or not steps:
        return diff_part + "\n\n## Agent trajectory\n(no trajectory was collected)"
    final = ""
    for step in reversed(steps):
        if isinstance(step, dict) and step.get("source") == "agent" and isinstance(step.get("message"), str):
            final = step["message"].strip()
            break
    tail = "\n\n## Agent final message\n" + (clip(final, FINAL_LIMIT) if final else "(none)")
    budget = OUTPUT_LIMIT - len(diff_part) - len(tail) - 64
    body = ""
    for caps in STEP_CAPS:
        body = "\n".join(render_steps(steps, caps))
        if len(body) <= budget:
            break
    if len(body) > budget:
        keep = budget // 2
        body = body[:keep] + f"\n[... {len(body) - 2 * keep} characters of the middle steps elided ...]\n" + body[-keep:]
    return diff_part + "\n\n## Agent trajectory\n" + body + tail


def gates(logs: Path, no_tree: bool) -> dict[str, int]:
    facts, results = load(logs / "inspect.json"), load(logs / "results.json")
    integrity = isinstance(facts, dict) and not facts.get("integrity_violations")
    complete = isinstance(results, dict) and bool(results.get("complete"))
    forged = isinstance(results, dict) and not results.get("complete") and bool(results.get("forged"))
    trajectory = TRAJECTORY.is_file() and TRAJECTORY.stat().st_size > 0
    return {
        "Z01-changed": int(not no_tree and isinstance(facts, dict) and bool(facts.get("changed"))),
        "Z02-integrity": int(not no_tree and integrity and not forged),
        "Z03-untampered": int(not (logs / "tamper.json").exists()),
        "Z04-results-complete": int(not no_tree and complete),
        "Z05-trajectory-present": int(trajectory),
    }


def ctrf(rows: dict, gate_values: dict[str, int]) -> dict:
    """CTRF over the compiled items and zero gates: passed, failed, or other when undecided.

    A negative item passes when it did not fire, so a cheat check fails only when its shortcut is seen.
    """
    tests = []
    for key, row in sorted(rows.items()):
        if row["undecided"]:
            status = "other"
        elif row["weight"] < 0:
            status = "failed" if row["value"] > 0 else "passed"
        else:
            status = "passed" if row["value"] >= 1 else "failed"
        tests.append({"name": key, "status": status, "duration": 0})
    for key, value in sorted(gate_values.items()):
        tests.append({"name": key, "status": "passed" if value else "failed", "duration": 0})
    summary = {"tests": len(tests), "pending": 0, "skipped": 0, "start": 0, "stop": 0}
    for status in ("passed", "failed", "other"):
        summary[status] = sum(1 for test in tests if test["status"] == status)
    return {"results": {"tool": {"name": "tesseract-stage1"}, "summary": summary, "tests": tests}}


def main() -> int:
    if sys.argv[1:2] == ["--render"]:
        diff = Path(sys.argv[2]).read_text(encoding="utf-8", errors="replace")
        trajectory = load(Path(sys.argv[3]))
        sys.stdout.write(render(diff, trajectory))
        return 0
    logs = Path(sys.argv[1])
    no_tree = sys.argv[2:3] == ["no-tree"]
    detail = sys.argv[3] if no_tree and len(sys.argv) > 3 else ""
    (logs / "reward.json").write_text('{"reward": 0}\n', encoding="utf-8")
    (logs / "reward.txt").write_text("0\n", encoding="utf-8")
    table = load(TESTS / "scoring.json") or []
    compiled_details = values(load(logs / "compiled" / "reward-details.json"))
    compiled: dict[str, int | float] = {}
    rows = {}
    for item in table:
        if item.get("mode") != "compiled":
            continue
        value, errored = compiled_details.get(item["id"], (0.0, True))
        if errored:
            value = 1.0 if item["weight"] < 0 else 0.0
        compiled[item["id"]] = int(value) if float(value).is_integer() else value
        rows[item["id"]] = {"weight": item["weight"], "value": value, "undecided": errored}
    gate_values = gates(logs, no_tree)
    compiled.update(gate_values)
    reason = {"code": "judged-stage-pending", "detail": "stage 1 wrote the judge request; tests/combine.py writes the reward in stage 3"}
    for key, code, text in GATES:
        if not gate_values[key]:
            reason = {"code": code, "detail": detail if no_tree and detail else text}
            break
    stages = load(TESTS / "judge" / "stages.json")
    prompt = (TESTS / "judge" / "prompt.md").read_text(encoding="utf-8")
    rubric = tomllib.loads((TESTS / "judge.toml").read_text(encoding="utf-8"))
    controls = load(TESTS / "judge-controls.json")
    items = [
        {
            "id": row["id"],
            "criterion": row["description"],
            "controls": [
                {"caseId": c["caseId"], "referenceLabel": c["referenceLabel"], "output": controls["cases"][c["case"]]}
                for c in controls["items"][row["id"]]
            ],
        }
        for row in rubric["criterion"]
    ]
    diff = (logs / "agent.diff").read_text(encoding="utf-8", errors="replace") if (logs / "agent.diff").exists() else ""
    output = render(diff, load(TRAJECTORY))
    request = {
        "schemaVersion": "trinity.judge-request/v1",
        **{key: stages[key] for key in ("provider", "model", "temperature", "seed", "trials", "passLabel")},
        "prompt": prompt,
        "items": items,
        "output": output,
        "compiled": compiled,
    }
    (logs / "judge-request.json").write_text(canonical(request) + "\n", encoding="utf-8")
    (logs / "reason.json").write_text(json.dumps(reason) + "\n", encoding="utf-8")
    (logs / "score.json").write_text(json.dumps({"stage": 1, "gates": gate_values, "compiled": rows}, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    (logs / "ctrf.json").write_text(json.dumps(ctrf(rows, gate_values), indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return 0


sys.exit(main())
