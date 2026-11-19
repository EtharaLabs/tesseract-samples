"""Judge the rubric items of the stage 1 request inside the verifier, when the runner supplies a key.

Usage: python3 -I judge_run.py LOGS_DIR KEY_FILE

Reads LOGS_DIR/judge-request.json (written by stage1.py) and asks the Anthropic Messages API to judge each
item, TRIALS times at the request's temperature (omitted for the 5-series models, which reject sampling
parameters), with the request's model and prompt. An item is decided
by the majority label of its valid trials; an item with no majority is undecided. When no trajectory was
collected, only the items whose evidence is the final diff alone (tests/judge.toml annotations) are
judged; the process items are skipped, so an agent harness that writes no trajectory is not charged for
it. Writes LOGS_DIR/judged/scores.json:
  {"outcome": "scored" | "partial" | "failed" | "unavailable", "model": ..., "trials": N, "skipped": ["J01", ...],
   "items": [{"id": "J07", "status": "scored" | "undecided", "score": 0 | 1, "votes": ["pass", ...]}]}
score 1 means the criterion's statement is true (the "pass" label), for negated criteria too: the scorer
applies the item's weight, negative for the must-not items. "unavailable" means no key was supplied;
"failed" means a key was supplied but no item was decided (every call failed or had no majority). The
key is read from KEY_FILE and never printed. Standard library only.
"""

import concurrent.futures
import json
import re
import sys
import time
import tomllib
import urllib.error
import urllib.request
from pathlib import Path

_url_file = Path("/root/.judge-url")
_base = _url_file.read_text().strip() if _url_file.is_file() and _url_file.read_text().strip() else "https://api.anthropic.com"
API = _base.rstrip("/") + "/v1/messages"
JUDGE_TOML = Path("/tests/judge.toml")
API_VERSION = "2023-06-01"
TRIALS = 3
MAX_TOKENS = 400
RETRIES = 4
RETRY_CODES = {408, 409, 429, 500, 502, 503, 504, 529}
# The 5-series models reject temperature, top_p and top_k outright (HTTP 400), so they are not sent.
SAMPLING_REJECTED = re.compile(r"^(anthropic/)?claude-[a-z]+-5\b")


def ask(key: str, model: str, temperature: float, prompt: str) -> str | None:
    """The label on the reply's last line, "" for a reply without one, or None when the call failed."""
    payload = {
        "model": model,
        "max_tokens": MAX_TOKENS,
        "messages": [{"role": "user", "content": prompt}],
    }
    if not SAMPLING_REJECTED.match(model):
        payload["temperature"] = temperature
    body = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(API, data=body, method="POST", headers={
        "x-api-key": key, "anthropic-version": API_VERSION, "content-type": "application/json",
    })
    for attempt in range(RETRIES):
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                data = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            if error.code in RETRY_CODES and attempt < RETRIES - 1:
                time.sleep(3 * 2 ** attempt)
                continue
            print(f"judge: HTTP {error.code} from the API", file=sys.stderr)
            return None
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as error:
            if attempt < RETRIES - 1:
                time.sleep(3 * 2 ** attempt)
                continue
            print(f"judge: API unreachable ({error.__class__.__name__})", file=sys.stderr)
            return None
        text = "".join(block.get("text", "") for block in data.get("content", []) if block.get("type") == "text")
        lines = [line.strip() for line in text.strip().splitlines() if line.strip()]
        return lines[-1] if lines else ""
    return None


def main() -> int:
    logs, key_file = Path(sys.argv[1]), Path(sys.argv[2])
    out_dir = logs / "judged"
    out_dir.mkdir(parents=True, exist_ok=True)
    key = key_file.read_text(encoding="utf-8").strip() if key_file.is_file() else ""
    request = json.loads((logs / "judge-request.json").read_text(encoding="utf-8"))
    model, temperature = request["model"], float(request["temperature"])
    pass_label = request["passLabel"]
    labels = sorted({pass_label, "fail"})
    if not key:
        (out_dir / "scores.json").write_text(json.dumps({"outcome": "unavailable", "items": []}) + "\n", encoding="utf-8")
        return 0

    # Without a trajectory, judge only the items that read the diff alone.
    has_trajectory = request.get("compiled", {}).get("Z05-trajectory-present") == 1
    rubric = tomllib.loads(JUDGE_TOML.read_text(encoding="utf-8"))
    evidence = {row["id"]: row.get("annotations", {}).get("evidence", []) for row in rubric["criterion"]}
    wanted = [item for item in request["items"] if has_trajectory or evidence.get(item["id"]) == ["final-diff"]]
    skipped = [item["id"] for item in request["items"] if item not in wanted]

    jobs = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        for item in wanted:
            prompt = (request["prompt"]
                      .replace("{{output}}", request["output"])
                      .replace("{{criterion}}", item["criterion"])
                      .replace("{{labels}}", " and ".join(labels)))
            jobs[item["id"]] = [pool.submit(ask, key, model, temperature, prompt) for _ in range(TRIALS)]
        results = []
        for item_id, futures in jobs.items():
            votes = [future.result() for future in futures]
            valid = [vote for vote in votes if vote in labels]
            passes, fails = valid.count(pass_label), len(valid) - valid.count(pass_label)
            decided = max(passes, fails) > TRIALS // 2
            results.append({
                "id": item_id,
                "status": "scored" if decided else "undecided",
                "score": int(passes > fails) if decided else 0,
                "votes": ["error" if vote is None else vote if vote in labels else "invalid" for vote in votes],
            })
    scored = sum(row["status"] == "scored" for row in results)
    outcome = "scored" if scored == len(results) else "partial" if scored else "failed"
    report = {"outcome": outcome, "model": model, "trials": TRIALS, "skipped": skipped, "items": results}
    (out_dir / "scores.json").write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    return 0


sys.exit(main())
