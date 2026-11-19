"""Turn the repository's vitest.config.mts into the verifier's graded config, in place.

The verifier lock is loaded as the last setup file, after the repository's own setup, so it runs
before each test file imports any code under test.
"""

import sys
from pathlib import Path

path = Path(sys.argv[1])
s = path.read_text(encoding="utf-8")
EDITS = [
    ('    setupFiles: ["./setupTests.ts"],\n',
     '    setupFiles: ["./setupTests.ts", "./graded/lock.ts"],\n'),
]
for old, new in EDITS:
    if s.count(old) != 1:
        sys.exit(f"graded config: anchor not found once: {old[:60]!r}")
    s = s.replace(old, new)
path.write_text(s, encoding="utf-8")
