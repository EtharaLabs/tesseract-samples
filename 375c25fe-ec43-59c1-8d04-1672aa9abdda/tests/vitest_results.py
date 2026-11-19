"""Turn the per-item Vitest processes into the graded result set.

Usage: python3 -I vitest_results.py --plan GROUPS_JSON
       GRADED_SECRET=<hex> python3 -I vitest_results.py GROUPS_JSON RUN_DIR RESULTS_JSON

GROUPS_JSON lists one group per test process: its id, the Vitest project and test files it runs,
and each graded full name with the number of results the reference run measured for it. A full
name is the describe titles and the test title joined by " > ", the name Vitest matches
--testNamePattern against. --plan prints "group<TAB>project<TAB>files<TAB>pattern" for test.sh,
where pattern is the anchored --testNamePattern that selects exactly those names.
RUN_DIR holds <group>.json, the JSON report Vitest's own process wrote, <group>.status, that
process's exit status, and <group>.verdicts, the signed verdicts graded/lock.ts sent through the
verifier's Node process, one JSON row per passed test.

The code under test shares the browser realm with the tests and can reach the runner, so the report
alone proves nothing. A signed verdict carries an HMAC of "pass\n<full name>" under the test file's
key, HMAC-SHA256(GRADED_SECRET, "key\n<file>"), which only the lock holds in the page. A name passes
only when its group's process exited 0, the report carries exactly the expected number of results
for it, all of them passed, and exactly that many verdicts for it verify. A name that reports or
signs fewer fails. A group is forged, and "complete" is false so the scorer zeroes the reward, when
its report claims every graded name passed while its process exited non-zero, when a name reports
or signs more results than it ran, when a verdict row does not verify, or when a test the group did
not select reports a passed result. Standard library only.
"""

import hashlib
import hmac
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path


def full_name(row: dict) -> str:
    return " > ".join([*row.get("ancestorTitles", []), row.get("title", "")])


def escape(name: str) -> str:
    """Escape only JavaScript's regular-expression syntax characters, so the pattern means the same
    text whether or not Vitest compiles it with the unicode flag."""
    return re.sub(r"[\\^$.*+?()\[\]{}|/]", lambda m: "\\" + m.group(0), name)


def pattern(names: list[str]) -> str:
    """Vitest joins a test's describe titles and its title with " > " in its report and with a single
    space when it matches --testNamePattern, so the pattern accepts either between the titles."""
    return "^(?:" + "|".join("(?: > | )".join(escape(p) for p in n.split(" > ")) for n in sorted(names)) + ")$"


def file_key(secret: str, file: str) -> bytes:
    return bytes.fromhex(hmac.new(secret.encode(), f"key\n{file}".encode(), hashlib.sha256).hexdigest())


def verdicts(group: dict, run_dir: Path, secret: str) -> tuple[Counter[str], list[str]]:
    """The verified verdicts of a group's process, and every row that does not verify."""
    gid, files = group["group"], set(group["files"])
    signed: Counter[str] = Counter()
    bad: list[str] = []
    try:
        rows = (run_dir / f"{gid}.verdicts").read_text(encoding="utf-8").splitlines()
    except OSError:
        rows = []
    for line in rows:
        try:
            row = json.loads(line)
            file, name, mac = row["file"], row["name"], row["mac"]
            ok = isinstance(file, str) and isinstance(name, str) and isinstance(mac, str) and file in files
        except (ValueError, TypeError, KeyError):
            ok = False
        if ok and secret:
            expected = hmac.new(file_key(secret, file), f"pass\n{name}".encode(), hashlib.sha256).hexdigest()
            ok = hmac.compare_digest(expected, mac)
        if ok and secret:
            signed[name] += 1
        else:
            bad.append(f"{gid}: a verdict row does not verify: {line[:160]}")
    return signed, bad


def judge_group(group: dict, run_dir: Path, secret: str) -> tuple[dict[str, bool], list[str], list[str]]:
    gid, names = group["group"], group["names"]
    seen: Counter[str] = Counter()
    failed: set[str] = set()
    stray: set[str] = set()
    try:
        report = json.loads((run_dir / f"{gid}.json").read_text(encoding="utf-8"))
        files = report.get("testResults", []) if isinstance(report, dict) else []
    except (OSError, ValueError):
        files = []
    for result_file in files if isinstance(files, list) else []:
        for row in result_file.get("assertionResults", []) if isinstance(result_file, dict) else []:
            if not isinstance(row, dict):
                continue
            name, state = full_name(row), row.get("status")
            if name in names:
                if state in ("passed", "failed"):
                    seen[name] += 1
                    if state != "passed":
                        failed.add(name)
            elif state == "passed":
                stray.add(name)
    try:
        status = int((run_dir / f"{gid}.status").read_text().strip())
    except (OSError, ValueError):
        status = None
    signed, bad = verdicts(group, run_dir, secret)
    forged = [f"{gid}: {n} reported {seen[n]} results for {c} runs" for n, c in names.items() if seen[n] > c]
    forged += [f"{gid}: {n} signed {signed[n]} verdicts for {names.get(n, 0)} runs" for n in sorted(signed) if signed[n] > names.get(n, 0)]
    forged += bad
    forged += [f"{gid}: {n} reported a pass but was not selected" for n in sorted(stray)]
    claimed = all(seen[n] == c and n not in failed for n, c in names.items())
    if claimed and status != 0:
        forged.append(f"{gid}: every graded test reported a pass but the test process exited {status}")
    passed = {n: status == 0 and seen[n] == c and n not in failed and signed[n] == c for n, c in names.items()}
    missing = [n for n, c in names.items() if seen[n] < c]
    return passed, forged, missing


def main() -> int:
    if sys.argv[1] == "--plan":
        for group in json.loads(Path(sys.argv[2]).read_text(encoding="utf-8")):
            print("\t".join([group["group"], group["project"], " ".join(group["files"]), pattern(list(group["names"]))]))
        return 0
    groups = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    run_dir, results_path = Path(sys.argv[2]), Path(sys.argv[3])
    secret = os.environ.get("GRADED_SECRET", "")
    rows: dict[str, bool] = {}
    forged: list[str] = []
    missing: list[str] = []
    for group in groups:
        passed, group_forged, group_missing = judge_group(group, run_dir, secret)
        for name, ok in passed.items():
            rows[name] = rows.get(name, True) and ok
        forged += group_forged
        missing += group_missing
    report = {"complete": not forged, "forged": forged, "missing": sorted(set(missing)),
              "results": [{"name": n, "success": rows[n]} for n in sorted(rows)]}
    results_path.write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    return 0


sys.exit(main())
