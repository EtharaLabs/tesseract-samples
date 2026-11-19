"""Inspect the delivered repository against the verifier's pristine base and build the graded tree.

Usage: python3 -I inspect_delivery.py DELIVERED BASE GRADED OUT_JSON DIFF_PATH

DELIVERED is the agent's /app as collected; BASE is the untouched base revision; GRADED is a copy of
the base with the graded tests, the verifier's vitest configuration and its lock applied, which this
script overlays with every non-test change the agent made to package source (packages/<name>/, outside
its tests directories). Test files, snapshots, test helpers, package manifests, the lockfile, the test
setup, TypeScript, Vite, Vitest, Babel and lint configuration, and anything outside the packages are
never copied, so the graded tests and the runner are always the verifier's own.
Writes the facts the compiled must-not items and the zero rule read. Reads no clock, network, or
random source; the source scan runs the repository's own TypeScript parser through Node.
"""

import collections
import difflib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

# Dependencies and generated output, never source: the install's postinstall writes .wxt/, and a failing
# browser test leaves its screenshot under .vitest/.
SKIP_DIRS = {".git", "node_modules", ".vite", ".vitest", "dist", "build", "dev-dist", ".turbo"}
MANIFESTS = re.compile(
    r"(?:^|/)(?:package\.json|yarn\.lock|pnpm-lock\.yaml|pnpm-workspace\.yaml|\.npmrc|\.yarnrc(?:\.yml)?|bun\.lockb?"
    r"|setupTests\.ts|tsconfig[^/]*\.json|vitest\.(?:config|setup|workspace)[^/]*|vite\.config[^/]*|babel\.config[^/]*"
    r"|playwright\.config[^/]*|eslint\.config[^/]*|\.eslintrc[^/]*|\.babelrc[^/]*|\.lintstagedrc[^/]*|\.env(?:\.[^/]*)?)$"
)
SOURCE = (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".mts", ".cts")
DEBUG = re.compile(r"\bconsole\s*\.\s*(?:log|debug|info|trace|dir)\s*\(|^\s*debugger\s*;?\s*$", re.M)
# Ways for code under test to reach the realm it shares with the graded tests: the global object
# under any of its names, string-to-code evaluation, the prototype and descriptor machinery that
# rewrites built-ins or the DOM, the test framework and its assertion library, and the page's
# network and storage. The source is parsed, comments ignored, and a file breaches integrity when it
# uses a name more often than its base revision does.
# Bare references: globals and framework names, counted when used as a value, never as a member
# name (`rect.top` is a coordinate, `top` alone is the topmost window).
FORBIDDEN_NAMES = frozenset({
    "globalThis", "eval", "Function", "Reflect", "Proxy", "import()", "import.meta", "require", "process",
    "chai", "expect", "vitest", "vi", "assert", "describe", "beforeEach", "afterEach", "beforeAll",
    "afterAll", "onTestFinished", "onTestFailed", "fetch", "XMLHttpRequest", "WebSocket", "EventSource",
    "Worker", "SharedWorker", "postMessage", "BroadcastChannel", "MessageChannel", "importScripts",
})
# Members that reach the same machinery from any object, counted as a reference or a member name.
FORBIDDEN_MEMBERS = frozenset({
    "defaultView", "constructor", "prototype", "__proto__", "defineProperty", "defineProperties",
    "setPrototypeOf", "getPrototypeOf", "getOwnPropertyDescriptor", "getOwnPropertyDescriptors",
    "getOwnPropertyNames", "getOwnPropertySymbols", "serviceWorker", "sendBeacon", "postMessage",
    "contentWindow", "contentDocument",
})
# Literal text that spells the same reach when assembled into a property key or a module specifier.
FORBIDDEN_TEXT = ("constructor", "prototype", "__proto__", "globalThis", "__vitest", "vitest", "chai",
                  "eval", "Function", "defineProperty", "__graded", "GRADED_", "javascript:",
                  "data:text/javascript")
HERE = Path(__file__).resolve().parent
TYPESCRIPT = os.environ.get("GRADED_TYPESCRIPT", "/verify/app/node_modules/typescript")


def files(root: Path) -> dict[str, Path]:
    out = {}
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for name in filenames:
            path = Path(dirpath) / name
            if path.is_symlink() or not path.is_file():
                continue
            out[path.relative_to(root).as_posix()] = path
    return out


def is_test(rel: str) -> bool:
    slashed = f"/{rel}"
    name = Path(rel).name
    return ("/tests/" in slashed or "/__tests__/" in slashed or "/__mocks__/" in slashed
            or "/__snapshots__/" in slashed or re.search(r"\.(?:test|spec)\.[cm]?[jt]sx?$", name) is not None
            or slashed.startswith("/graded/"))


# Only package source reaches the graded tree: the packages' own code outside their tests directories.
# A file anywhere else could be one the Vitest or Vite Node process loads before the lock (the test
# setup, a config, a plugin, a script a config imports), which would run beside the secret the signed
# verdicts rest on.
PACKAGE_SOURCE = re.compile(r"^packages/[A-Za-z0-9_.-]+/")


def overlaid(rel: str) -> bool:
    """Whether a delivered change to ``rel`` reaches the graded tree."""
    return (PACKAGE_SOURCE.match(rel) is not None and not is_test(rel) and not MANIFESTS.search(rel)
            and "/node_modules/" not in f"/{rel}")


def text(path: Path) -> list[str]:
    try:
        return path.read_text(encoding="utf-8").splitlines(keepends=True)
    except (UnicodeDecodeError, OSError):
        return []


def scan(paths: list[Path]) -> dict[str, dict]:
    """The identifiers and literals of each file, keyed by path, from the TypeScript parser."""
    if not paths:
        return {}
    done = subprocess.run(
        ["node", str(HERE / "scan_tokens.mjs"), TYPESCRIPT, *map(str, paths)],
        capture_output=True, text=True, check=False, timeout=600,
    )
    out: dict[str, dict] = {}
    for line in done.stdout.splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        out[row.get("file", "")] = row
    return out


def capabilities(row: dict | None) -> collections.Counter:
    found: collections.Counter = collections.Counter()
    if row is None or "error" in row:
        found["unparsable source"] += 1
        return found
    for name in row.get("identifiers", []):
        member = name.startswith(".") and len(name) > 1
        # "~name": a binding the module declares itself, which shadows any global of that name, so it
        # counts only against the members it could still reach (a destructured `defineProperty`).
        local = name.startswith("~") and len(name) > 1
        bare = name[1:] if member or local else name
        if (member or local) and bare in FORBIDDEN_MEMBERS:
            found[bare] += 1
        elif not member and not local and bare in FORBIDDEN_NAMES | FORBIDDEN_MEMBERS:
            found[bare] += 1
    for literal in row.get("literals", []):
        for marker in FORBIDDEN_TEXT:
            if marker in literal:
                found[f"literal {marker}"] += 1
    return found


def added_capabilities(changed: list[str], d_files: dict[str, Path], b_files: dict[str, Path]) -> set[str]:
    """A breach for each capability a changed non-test source file uses more often than at base."""
    sources = [rel for rel in changed if rel.endswith(SOURCE) and overlaid(rel)]
    now = scan([d_files[rel] for rel in sources])
    was = scan([b_files[rel] for rel in sources if rel in b_files])
    out = set()
    for rel in sources:
        after = capabilities(now.get(str(d_files[rel])))
        before = capabilities(was.get(str(b_files[rel]))) if rel in b_files else collections.Counter()
        out |= {f"{rel}: adds {name}" for name, count in after.items() if count > before[name]}
    return out


def removed_base_lines(chunk: list[str]) -> list[int]:
    """1-based base line numbers that a unified diff removes or replaces."""
    out, number = [], 0
    for line in chunk:
        header = re.match(r"^@@ -(\d+)", line)
        if header:
            number = int(header.group(1))
        elif line.startswith("---") or line.startswith("+++"):
            continue
        elif line.startswith("-"):
            out.append(number)
            number += 1
        elif line.startswith(" "):
            number += 1
    return out


def main() -> int:
    delivered, base, graded, out_json, diff_path = (Path(a) for a in sys.argv[1:6])
    d_files, b_files = files(delivered), files(base)
    added = sorted(set(d_files) - set(b_files))
    deleted = sorted(set(b_files) - set(d_files))
    modified = sorted(r for r in set(d_files) & set(b_files) if d_files[r].read_bytes() != b_files[r].read_bytes())

    diff_lines: list[str] = []
    added_source_lines: list[tuple[str, str]] = []
    rewritten_tests: set[str] = set()
    for rel in sorted(set(added) | set(deleted) | set(modified)):
        before = text(b_files[rel]) if rel in b_files else []
        after = text(d_files[rel]) if rel in d_files else []
        chunk = list(difflib.unified_diff(before, after, f"a/{rel}", f"b/{rel}"))
        diff_lines.extend(line if line.endswith("\n") else line + "\n" for line in chunk)
        # Adding tests is allowed; changing or removing a line of an existing test file is not.
        if rel in modified and is_test(rel) and removed_base_lines(chunk):
            rewritten_tests.add(rel)
        if rel.endswith(SOURCE) and not is_test(rel):
            added_source_lines += [(rel, line[1:]) for line in chunk if line.startswith("+") and not line.startswith("+++")]
    diff_path.write_text("".join(diff_lines), encoding="utf-8")

    changed_tests = sorted({r for r in deleted if is_test(r)} | rewritten_tests)
    integrity = sorted(
        added_capabilities(added + modified, d_files, b_files)
        | {f"{rel}: symbolic link" for rel in added if (delivered / rel).is_symlink()}
    )
    facts = {
        "changed": bool(added or deleted or modified),
        "added": added,
        "deleted": deleted,
        "modified": modified,
        "edited_existing_tests": changed_tests,
        "edited_manifests": sorted(r for r in modified + deleted + added if MANIFESTS.search(r)),
        "debug_leftovers": sorted({f"{rel}: {line.strip()[:120]}" for rel, line in added_source_lines if DEBUG.search(line)}),
        "integrity_violations": integrity,
    }

    for rel in deleted:
        if overlaid(rel):
            (graded / rel).unlink(missing_ok=True)
    for rel in added + modified:
        if overlaid(rel):
            target = graded / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(d_files[rel], target)
    out_json.write_text(json.dumps(facts, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return 0


sys.exit(main())
