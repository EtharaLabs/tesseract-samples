"""Bind every graded test file to the verifier's signed registrar, in place.

Usage: python3 graded_tests.py GROUPS_JSON

For each test file groups.json names, the `describe`, `it` and `test` that file imports from
vitest are replaced by the ones graded/lock.ts hands out, and the call that takes them becomes the
first statement the module runs. lock.ts signs a test's pass only for tests registered through
them, and hands them out only to a call made from that file's own top-level code.
"""

import json
import re
import sys
from pathlib import Path

BOUND = ("describe", "it", "test")
VITEST_IMPORT = re.compile(r"^import\s*\{([^}]*)\}\s*from\s*'vitest';\n", re.M)
# Everything a graded file may hold before its vitest import: comments, blank lines and imports.
PREAMBLE = re.compile(r"\A(?:\s+|//[^\n]*\n|/\*.*?\*/|import\s[^;]*;)*\Z", re.S)


def bind(path: Path) -> None:
    source = path.read_text(encoding="utf-8")
    found = list(VITEST_IMPORT.finditer(source))
    if len(found) != 1:
        sys.exit(f"{path}: expected one import from 'vitest', found {len(found)}")
    match = found[0]
    if not PREAMBLE.match(source[: match.start()]):
        sys.exit(f"{path}: a statement runs before the vitest import")
    names = [n.strip() for n in match.group(1).split(",") if n.strip()]
    bound = [n for n in names if n in BOUND]
    kept = [n for n in names if n not in BOUND]
    if not bound:
        sys.exit(f"{path}: imports none of {', '.join(BOUND)} from vitest")
    lines = []
    if kept:
        lines.append(f"import {{{', '.join(kept)}}} from 'vitest';\n")
    lines.append(
        f"const {{{', '.join(bound)}}} = (globalThis as unknown as {{__gradedBind: () => typeof import('vitest')}})"
        ".__gradedBind();\n"
    )
    path.write_text(source[: match.start()] + "".join(lines) + source[match.end():], encoding="utf-8")


def main() -> None:
    groups = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    for file in sorted({f for group in groups for f in group["files"]}):
        bind(Path(file))


main()
