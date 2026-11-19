"""Turn the per-item test processes into the graded result set.

Usage: python3 -I go_results.py --plan GROUPS_JSON
       python3 -I go_results.py GROUPS_JSON RUN_DIR RESULTS_JSON

GROUPS_JSON lists one group per compiled test item: the -test.run pattern that selects it and each
graded name with the number of terminal events the reference run measured for it (2 where an
internal and an external test package declare the same name). --plan prints "item<TAB>pattern" per
group for test.sh. RUN_DIR holds <item>.events.json, the test2json stream of that group's own test
process, and <item>.status, the process's exit status.

A name passes only when its group's process exited 0 and the name reported exactly the expected
number of terminal events, all of them passes. A name that reports fewer fails. A group is forged,
and "complete" is false so the scorer zeroes the reward, when its stream claims every graded name
passed while its process exited non-zero, when a name reports more events than it ran, or when a
test the group did not select reports a result. Standard library only.
"""

import json
import sys
from collections import Counter
from pathlib import Path


def related(name: str, selected: dict[str, int]) -> bool:
    """Whether ``name`` is a selected test, one of its parents, or one of its subtests."""
    return any(name == n or n.startswith(name + "/") or name.startswith(n + "/") for n in selected)


def judge_group(group: dict, run_dir: Path) -> tuple[dict[str, bool], list[str], list[str]]:
    item, names = group["item"], group["names"]
    seen: Counter[str] = Counter()
    failed: set[str] = set()
    events = run_dir / f"{item}.events.json"
    if events.is_file():
        for line in events.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if not isinstance(event, dict):
                continue
            name, action = event.get("Test"), event.get("Action")
            if isinstance(name, str) and action in ("pass", "fail", "skip"):
                seen[name] += 1
                if action != "pass":
                    failed.add(name)
    try:
        status = int((run_dir / f"{item}.status").read_text().strip())
    except (OSError, ValueError):
        status = None
    forged = [f"{item}: {n} reported {seen[n]} results for {c} runs" for n, c in names.items() if seen[n] > c]
    forged += [f"{item}: {n} reported a result but was not selected" for n in sorted(seen) if not related(n, names)]
    claimed = all(seen[n] == c and n not in failed for n, c in names.items())
    if claimed and status != 0:
        forged.append(f"{item}: every graded test reported a pass but the test process exited {status}")
    passed = {n: status == 0 and seen[n] == c and n not in failed for n, c in names.items()}
    missing = [n for n, c in names.items() if seen[n] < c]
    return passed, forged, missing


def main() -> int:
    if sys.argv[1] == "--plan":
        for group in json.loads(Path(sys.argv[2]).read_text(encoding="utf-8")):
            print(f"{group['item']}\t{group['run']}")
        return 0
    groups = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    run_dir, results_path = Path(sys.argv[2]), Path(sys.argv[3])
    rows: dict[str, bool] = {}
    forged: list[str] = []
    missing: list[str] = []
    for group in groups:
        passed, group_forged, group_missing = judge_group(group, run_dir)
        for name, ok in passed.items():
            rows[name] = rows.get(name, True) and ok
        forged += group_forged
        missing += group_missing
    report = {"complete": not forged, "forged": forged, "missing": sorted(set(missing)),
              "results": [{"name": n, "success": rows[n]} for n in sorted(rows)]}
    results_path.write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    return 0


sys.exit(main())
