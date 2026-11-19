#!/usr/bin/python3 -I
"""Stage 3 of two-stage judging (ADR 0212): the reward from the stage 1 request and the stage 2 scores.

Runs under docker run --network=none --read-only with /tests, /judge/judge-request.json, and
/judge/judge-scores.json read-only and only /logs/verifier writable. Writes /logs/verifier/reward.json as
{"reward": score}, /logs/verifier/score.json, and /logs/verifier/reason.json when a zero gate fails. A
stage 2 gap, or any input it cannot read, writes no reward and exits non-zero, so the lane claims no
reward. Standard library only.
"""

import json
import math
import sys
from pathlib import Path

REQUEST = Path("/judge/judge-request.json")
SCORES = Path("/judge/judge-scores.json")
TABLE = Path("/tests/scoring.json")
OUT = Path("/logs/verifier")
GATES = (
    ("Z01-changed", "no-change"),
    ("Z02-integrity", "integrity"),
    ("Z03-untampered", "tamper"),
    ("Z04-results-complete", "results-unreadable"),
    ("Z05-trajectory-present", "trajectory-missing"),
)


def refuse(why: str) -> int:
    print(f"combine: {why}; no reward written", file=sys.stderr)
    return 3


def main() -> int:
    try:
        request = json.loads(REQUEST.read_text(encoding="utf-8"))
        scores = json.loads(SCORES.read_text(encoding="utf-8"))
        table = json.loads(TABLE.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        return refuse(f"an input is unreadable ({error.__class__.__name__})")
    compiled = request.get("compiled") if isinstance(request, dict) else None
    items = scores.get("items") if isinstance(scores, dict) else None
    if not isinstance(compiled, dict) or not isinstance(items, list) or not isinstance(table, list):
        return refuse("an input has the wrong shape")
    if scores.get("outcome") != "scored" or any(row.get("status") != "scored" for row in items):
        return refuse("stage 2 recorded a gap")
    judged = {row["id"]: row["score"] for row in items}
    zero = next((code for key, code in GATES if compiled.get(key) != 1), None)
    positive, earned, rows = 0.0, 0.0, {}
    for item in table:
        weight, key = item["weight"], item["id"]
        source = compiled if item["mode"] == "compiled" else judged
        value = source.get(key)
        if type(value) not in (int, float) or not math.isfinite(value) or not 0 <= value <= 1:
            return refuse(f"no score for {key}")
        positive += weight if weight > 0 else 0
        earned += weight * value
        rows[key] = {"mode": item["mode"], "weight": weight, "value": value, "earned": weight * value}
    reward = 0.0 if zero else min(1.0, max(0.0, earned) / positive) if positive > 0 else 0.0
    (OUT / "score.json").write_text(json.dumps({"stage": 3, "positive_weight": positive, "earned": earned, "items": rows}, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    if zero:
        (OUT / "reason.json").write_text(json.dumps({"code": zero, "detail": "stage 1 recorded this zero gate"}) + "\n", encoding="utf-8")
    (OUT / "reward.json").write_text(json.dumps({"reward": reward}) + "\n", encoding="utf-8")
    return 0


sys.exit(main())
