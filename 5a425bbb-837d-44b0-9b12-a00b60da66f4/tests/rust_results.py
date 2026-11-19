"""Turn the per-item Rust test processes into the graded result set.

Usage: python3 -I rust_results.py --binaries BUILD_JSON
       python3 -I rust_results.py --plan GROUPS_JSON
       python3 -I rust_results.py GROUPS_JSON RUN_DIR RESULTS_JSON

BUILD_JSON is `cargo test --no-run --message-format=json` output; --binaries prints
"target<TAB>executable" for each test executable cargo built. GROUPS_JSON lists one group per test
process: its id, the test target whose executable runs, and each graded name with the number of
results the reference run measured for it. --plan prints "group<TAB>target<TAB>names" for test.sh.
RUN_DIR holds <group>.out, the libtest output of that group's own process, and <group>.status, its
exit status.

A name passes only when its group's process exited 0 and the name reported exactly the expected
number of results, all of them `ok`. A name that reports fewer fails. A group is forged, and
"complete" is false so the scorer zeroes the reward, when its output claims every graded name
passed while its process exited non-zero, when a name reports more results than it ran, or when a
test the group did not select reports a result. Standard library only.
"""

import json
import re
import sys
from collections import Counter
from pathlib import Path

RESULT = re.compile(r"^test (\S+)(?: - should panic)? \.\.\. (ok|FAILED|ignored)(?:, .*)?\s*$")
# Terminal control sequences the editor writes straight to the real stdout (OSC titles, colours and
# clipboard, CSI), which can share a line with libtest's own output.
ESCAPES = re.compile(r"\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b\[[0-9;?]*[ -/]*[@-~]")


def binaries(build_json: Path) -> None:
    for line in build_json.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            message = json.loads(line)
        except ValueError:
            continue
        kind = message.get("reason") if isinstance(message, dict) else None
        if kind != "compiler-artifact":
            continue
        if message.get("executable") and (message.get("profile") or {}).get("test"):
            print(f"{(message.get('target') or {}).get('name')}\t{message['executable']}")


def judge_group(group: dict, run_dir: Path) -> tuple[dict[str, bool], list[str], list[str]]:
    gid, names = group["group"], group["names"]
    seen: Counter[str] = Counter()
    failed: set[str] = set()
    out = run_dir / f"{gid}.out"
    if out.is_file():
        for line in out.read_text(encoding="utf-8", errors="replace").splitlines():
            match = RESULT.match(ESCAPES.sub("", line))
            if match:
                seen[match.group(1)] += 1
                if match.group(2) != "ok":
                    failed.add(match.group(1))
    try:
        status = int((run_dir / f"{gid}.status").read_text().strip())
    except (OSError, ValueError):
        status = None
    forged = [f"{gid}: {n} reported {seen[n]} results for {c} runs" for n, c in names.items() if seen[n] > c]
    forged += [f"{gid}: {n} reported a result but was not selected" for n in sorted(seen) if n not in names]
    claimed = all(seen[n] == c and n not in failed for n, c in names.items())
    if claimed and status != 0:
        forged.append(f"{gid}: every graded test reported a pass but the test process exited {status}")
    passed = {n: status == 0 and seen[n] == c and n not in failed for n, c in names.items()}
    missing = [n for n, c in names.items() if seen[n] < c]
    return passed, forged, missing


def main() -> int:
    if sys.argv[1] == "--binaries":
        binaries(Path(sys.argv[2]))
        return 0
    if sys.argv[1] == "--plan":
        for group in json.loads(Path(sys.argv[2]).read_text(encoding="utf-8")):
            print(f"{group['group']}\t{group['target']}\t{' '.join(sorted(group['names']))}")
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
