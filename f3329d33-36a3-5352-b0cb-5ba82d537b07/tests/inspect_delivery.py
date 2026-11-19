"""Inspect the delivered repository against the verifier's pristine base and build the graded tree.

Usage: python3 inspect_delivery.py DELIVERED BASE GRADED OUT_JSON DIFF_PATH

DELIVERED is the agent's /app as collected; BASE is the untouched base revision; GRADED is a copy of
the base with the graded tests applied, which this script overlays with every non-test source change
the agent made. Test files, test data, Go module manifests, and vendored code the agent changed are
never copied, so the graded tests and their dependencies are always the verifier's own. Writes the facts the compiled must-not items and the zero rule read.
Standard library only; reads no clock, network, or random source.
"""

import difflib
import json
import os
import re
import shutil
import sys
from pathlib import Path

SKIP_DIRS = {".git", ".cache"}
MANIFESTS = {"go.mod", "go.sum", "go.work", "go.work.sum"}
DEBUG = re.compile(r"\b(?:fmt\.Print(?:ln|f)?|println|print|log\.Print(?:ln|f)?)\(")
# An import spec on its own line: "path", name "path", . "path", _ "path", or import ... "path".
IMPORT_SPEC = re.compile(r'^\s*(?:import\s+)?(?:([A-Za-z_][A-Za-z0-9_]*|[._])\s+)?"([^"]+)"\s*(?://.*)?$')
FORBIDDEN_IMPORTS = {"testing", "os/exec", "unsafe", "syscall", "runtime/debug", "plugin", "reflect", "C", "flag", "os/signal"}
# Ways for code under test to end, outlive, or speak for the test process, or to detect that it is
# under test: exits and raw descriptors, its arguments, spawning, init hooks, linkname, and the
# test2json framing byte 0x16 in any escaped form.
OS_CALLS = r"(?:Exit|Stdout|Stderr|Stdin|Chdir|Setenv|Unsetenv|NewFile|Args|FindProcess|StartProcess|Getppid)\b"
FORBIDDEN_CALL = re.compile(
    r"^\s*func\s+init\s*\(|//\s*go:linkname|\\(?:x16|u0016|U00000016|026)"
)
NATIVE = {".s", ".S", ".sx", ".c", ".h", ".cc", ".cpp", ".cxx", ".hh", ".hpp", ".hxx", ".m", ".mm",
          ".f", ".F", ".for", ".f90", ".syso", ".swig", ".swigcxx", ".a", ".so", ".dylib", ".o"}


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
    return rel.endswith("_test.go") or "/testdata/" in f"/{rel}"


def overlaid(rel: str) -> bool:
    """Whether a delivered change to ``rel`` reaches the graded tree."""
    return not (is_test(rel) or Path(rel).name in MANIFESTS or "/vendor/" in f"/{rel}")


def os_names(lines: list[str]) -> set[str]:
    """Every local name a Go file imports package os under; the default name always counts."""
    names = {"os"}
    for line in lines:
        spec = IMPORT_SPEC.match(line)
        if spec and spec.group(2) == "os" and spec.group(1) not in (None, "_"):
            names.add(spec.group(1))
    return names


def forbidden(line: str, names: set[str] = frozenset({"os"})) -> bool:
    spec = IMPORT_SPEC.match(line)
    if spec and (spec.group(2) in FORBIDDEN_IMPORTS or spec.group(2).startswith("golang.org/x/sys")):
        return True
    # A renamed or dot import of os hides its calls from a name-based match, so it is itself refused.
    if spec and spec.group(2) == "os" and spec.group(1) not in (None, "_", "os"):
        return True
    named = "|".join(re.escape(n) for n in sorted(names) if n != ".")
    if re.search(rf"\b(?:{named})\.{OS_CALLS}", line):
        return True
    return bool(FORBIDDEN_CALL.search(line)) or "\x16" in line


def text(path: Path) -> list[str]:
    try:
        return path.read_text(encoding="utf-8").splitlines(keepends=True)
    except (UnicodeDecodeError, OSError):
        return []


def main() -> int:
    delivered, base, graded, out_json, diff_path = (Path(a) for a in sys.argv[1:6])
    d_files, b_files = files(delivered), files(base)
    added = sorted(set(d_files) - set(b_files))
    deleted = sorted(set(b_files) - set(d_files))
    modified = sorted(r for r in set(d_files) & set(b_files) if d_files[r].read_bytes() != b_files[r].read_bytes())

    diff_lines: list[str] = []
    added_source_lines: list[tuple[str, str, set[str]]] = []
    rewritten_tests: set[str] = set()
    for rel in sorted(set(added) | set(deleted) | set(modified)):
        before = text(b_files[rel]) if rel in b_files else []
        after = text(d_files[rel]) if rel in d_files else []
        chunk = list(difflib.unified_diff(before, after, f"a/{rel}", f"b/{rel}"))
        diff_lines.extend(line if line.endswith("\n") else line + "\n" for line in chunk)
        # Adding tests to an existing test file is allowed; changing or removing any of its lines is not.
        if rel.endswith("_test.go") and rel in modified and any(line.startswith("-") and not line.startswith("---") for line in chunk):
            rewritten_tests.add(rel)
        if rel.endswith(".go") and not is_test(rel):
            names = os_names(after)
            added_source_lines += [(rel, line[1:], names) for line in chunk if line.startswith("+") and not line.startswith("+++")]
    diff_path.write_text("".join(diff_lines), encoding="utf-8")

    changed_tests = sorted(
        {r for r in deleted if is_test(r)}
        | rewritten_tests
        | {r for r in modified if is_test(r) and not r.endswith("_test.go")}
    )
    integrity = sorted({f"{rel}: {line.strip()[:120]}" for rel, line, names in added_source_lines if forbidden(line, names)}
                       | {f"{rel}: native source changed" for rel in added + modified
                          if not is_test(rel) and Path(rel).suffix in NATIVE})
    facts = {
        "changed": bool(added or deleted or modified),
        "added": added,
        "deleted": deleted,
        "modified": modified,
        "edited_existing_tests": changed_tests,
        "edited_manifests": sorted(r for r in modified + deleted + added if Path(r).name in MANIFESTS),
        "debug_leftovers": sorted({f"{rel}: {line.strip()[:120]}" for rel, line, _ in added_source_lines if DEBUG.search(line)}),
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
