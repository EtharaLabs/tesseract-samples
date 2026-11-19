"""The delivery reward: a bounded continuous score from the compiled items and the judged rubric items.

Usage: python3 -I final_reward.py LOGS_DIR

Reads LOGS_DIR/score.json (stage1.py: the compiled rows and the zero gates), LOGS_DIR/judged/scores.json
(judge_run.py, optional), and /tests/scoring.json. The score is the weighted sum of every scored item,
floored at 0 and divided by the positive weight of the items scored. Every compiled item is scored. A
rubric item is scored only when the judge decided it; one that was not judged (no key, the judge
unreachable, no majority, or a process item without a trajectory) counts toward neither the earned nor
the possible weight, so the score stays on the scale of what was measured. The reward is the score, or 0
when a zero gate other than the trajectory gate fails. Writes LOGS_DIR/reward.json ({"reward", "score",
"tests", and "rubric" when a positive rubric item was judged}), LOGS_DIR/reward.txt, LOGS_DIR/final.json,
and LOGS_DIR/reason.json. Standard library only.
"""

import json
import sys
from pathlib import Path

TABLE = Path("/tests/scoring.json")
PASS_AT = 0.70  # informational: a score at or above this counts as a pass
# A missing trajectory only leaves the process items unjudged; it does not zero a delivered fix.
NOT_ZEROING = {"Z05-trajectory-present"}


def load(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def fraction(earned: float, positive: float) -> float:
    return round(min(1.0, max(0.0, earned) / positive), 4) if positive > 0 else 0.0


def main() -> int:
    logs = Path(sys.argv[1])
    stage1, table = load(logs / "score.json"), load(TABLE)
    judged = load(logs / "judged" / "scores.json") or {"outcome": "unavailable", "items": []}
    if not isinstance(stage1, dict) or not isinstance(table, list):
        raise SystemExit("final_reward: score.json or scoring.json is unreadable")
    rows, gates = stage1["compiled"], stage1["gates"]
    verdicts = {row["id"]: row for row in judged.get("items", []) if row.get("status") == "scored"}

    parts = {"compiled": [0.0, 0.0], "judged": [0.0, 0.0]}  # [earned, positive weight]
    items = {}
    for item in table:
        key, weight, mode = item["id"], item["weight"], item["mode"]
        if mode == "compiled":
            # stage1.py already counts an undecided compiled item against the solver
            value = float(rows[key]["value"]) if key in rows else (1.0 if weight < 0 else 0.0)
        elif key in verdicts:
            value = float(verdicts[key]["score"])
        else:
            items[key] = {"mode": mode, "weight": weight, "scored": False}
            continue  # not judged: neither earned nor possible
        parts[mode][0] += weight * value
        parts[mode][1] += weight if weight > 0 else 0
        items[key] = {"mode": mode, "weight": weight, "value": value, "scored": True}

    earned = parts["compiled"][0] + parts["judged"][0]
    positive = parts["compiled"][1] + parts["judged"][1]
    score = fraction(earned, positive)
    failed = [key for key, value in sorted(gates.items()) if not value and key not in NOT_ZEROING]
    reward = 0.0 if failed else score

    out = {"reward": reward, "score": score, "tests": fraction(*parts["compiled"])}
    if parts["judged"][1] > 0:
        out["rubric"] = fraction(*parts["judged"])
    (logs / "reward.json").write_text(json.dumps(out) + "\n", encoding="utf-8")
    (logs / "reward.txt").write_text(f"{reward}\n", encoding="utf-8")
    final = {"pass_at": PASS_AT, "passed": reward >= PASS_AT, "earned": earned, "positive_weight": positive,
             "failed_gates": failed, "judge_outcome": judged.get("outcome"), "judge_skipped": judged.get("skipped", []),
             "items": items, **out}
    (logs / "final.json").write_text(json.dumps(final, indent=1, sort_keys=True) + "\n", encoding="utf-8")

    reason = load(logs / "reason.json") or {}
    if not failed:
        outcome = judged.get("outcome")
        if outcome == "failed":
            reason = {"code": "judge-failed", "detail": "a judge key was supplied but no rubric item was decided; see judged.log; the score covers the compiled items"}
        elif outcome not in ("scored", "partial"):
            reason = {"code": "judge-unavailable", "detail": "no judge key was supplied or the judge was unreachable; the score covers the compiled items"}
        elif outcome == "partial":
            reason = {"code": "judged-partial", "detail": "some rubric items were not decided and were left out of the score"}
        elif judged.get("skipped"):
            reason = {"code": "judged-diff-only", "detail": "no trajectory was collected; only the rubric items about the diff were judged"}
        else:
            reason = {"code": "scored", "detail": "compiled and judged items scored"}
    (logs / "reason.json").write_text(json.dumps(reason) + "\n", encoding="utf-8")
    return 0


sys.exit(main())
