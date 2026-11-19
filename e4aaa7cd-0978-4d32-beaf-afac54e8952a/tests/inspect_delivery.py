"""Inspect the delivered repository against the verifier's pristine base and build the graded tree.

Usage: python3 -I inspect_delivery.py DELIVERED BASE GRADED OUT_JSON DIFF_PATH

DELIVERED is the agent's /app as collected; BASE is the untouched base revision; GRADED is a copy of
the base with the graded tests applied, which this script overlays with every non-test source change
the agent made. Test files, test data, Cargo manifests, toolchain and Cargo configuration, and
vendored code the agent changed are never copied, so the graded tests and their dependencies are
always the verifier's own. Writes the facts the compiled must-not items and the zero rule read.
Standard library only; reads no clock, network, or random source.
"""

import collections
import difflib
import json
import os
import re
import shutil
import sys
from pathlib import Path

SKIP_DIRS = {".git", "target"}
MANIFESTS = {"Cargo.toml", "Cargo.lock", "rust-toolchain", "rust-toolchain.toml"}
DEBUG = re.compile(r"\b(?:println|eprintln|print|eprint|dbg)!\s*\(")
# Ways for code under test to end, outlive, or speak for the test process, to leave Rust's safe
# subset, or to detect that it is under test: process control and spawning, foreign and inline
# assembly code, link-level attributes, program arguments, raw OS handles, and an escaped 0x16.
FORBIDDEN = re.compile(
    r"\bstd::process\b|\bprocess::(?:exit|abort|Command|id)\b|\bCommand::new\b|\blibc::|\bnix::"
    r"|\bextern\s+\"C\"|#\[\s*(?:no_mangle|link|link_section|export_name|used|ctor)\b"
    r"|\bglobal_asm!|\basm!|\bstd::env::args|\benv::args(?:_os)?\b|\bstd::os::"
    r"|\bunsafe\s*(?:\{|fn\b|impl\b|extern\b|trait\b)|\\x16|\\u\{0*16\}"
)
# The same capabilities named by token, so a renamed import (`use std::{process as q}`) or a path split
# across lines cannot hide them. Code is lexed with comments and literals removed, and a file breaches
# integrity when it holds more uses of a token than its base revision does.
ALWAYS = frozenset({
    "process", "exit", "abort", "Command", "stdout", "stderr", "stdin", "Stdout", "Stderr", "StdoutLock",
    "StderrLock", "unsafe", "extern", "asm", "global_asm", "naked_asm", "args_os", "current_exe", "set_hook",
    "take_hook", "from_raw_fd", "into_raw_fd", "as_raw_fd", "libc", "nix",
})
# Ordinary words that are a capability only as a path segment, a renamed import, or a use-list member.
IN_PATH = frozenset({"args", "var", "var_os", "vars", "vars_os", "current", "os", "include"})
# Attributes that load code from another file or act at link level.
ATTRIBUTES = frozenset({"path", "used", "link", "link_name", "link_section", "no_mangle", "export_name", "ctor"})
# Literal text that names a process's own streams or descriptors, or a verifier-owned path.
LITERALS = ("/dev/std", "/dev/fd", "/dev/tty", "/proc/", "/logs", "/tests", "/verify", "/home/verifier", "/tmp")
IDENT = re.compile(r"r#([A-Za-z_][A-Za-z0-9_]*)|([A-Za-z_][A-Za-z0-9_]*)")
CHAR = re.compile(r"""b?'(?:[^'\\\n]|\\(?:[nrt\\0'"]|x[0-9a-fA-F]{2}|u\{[0-9a-fA-F]{1,6}\}))'""")
RAW = re.compile(r'(?:b|c)?r(#*)"')
NATIVE = {".s", ".S", ".sx", ".c", ".h", ".cc", ".cpp", ".cxx", ".hh", ".hpp", ".hxx", ".m", ".mm",
          ".f", ".F", ".for", ".f90", ".syso", ".a", ".so", ".dylib", ".o", ".rlib"}
CFG_TEST = re.compile(r"^\s*#\[\s*(?:cfg\s*\(\s*test\s*\)|test)\s*\]")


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
    return "/tests/" in slashed or "/benches/" in slashed or slashed.endswith("/tests.rs") or "/testdata/" in slashed


def overlaid(rel: str) -> bool:
    """Whether a delivered change to ``rel`` reaches the graded tree."""
    slashed = f"/{rel}"
    return not (is_test(rel) or Path(rel).name in MANIFESTS or "/.cargo/" in slashed or "/vendor/" in slashed)


def test_regions(lines: list[str]) -> set[int]:
    """1-based line numbers of every `#[cfg(test)]` or `#[test]` item in a Rust source file, attribute included."""
    inside: set[int] = set()
    index = 0
    while index < len(lines):
        if not CFG_TEST.match(lines[index]):
            index += 1
            continue
        start, depth, opened = index, 0, False
        while index < len(lines):
            code = re.sub(r"//.*", "", lines[index])
            depth += code.count("{") - code.count("}")
            opened = opened or "{" in code
            if opened and depth <= 0 or (not opened and code.rstrip().endswith(";") and index > start):
                break
            index += 1
        inside.update(range(start + 1, index + 2))
        index += 1
    return inside


def lex(source: str) -> tuple[list[str], list[str]]:
    """The code tokens and the literal texts of Rust source, comments dropped."""
    tokens: list[str] = []
    literals: list[str] = []
    i, n = 0, len(source)
    while i < n:
        c = source[i]
        if source.startswith("//", i):
            end = source.find("\n", i)
            i = n if end < 0 else end
        elif source.startswith("/*", i):
            depth, i = 1, i + 2
            while i < n and depth:
                if source.startswith("/*", i):
                    depth, i = depth + 1, i + 2
                elif source.startswith("*/", i):
                    depth, i = depth - 1, i + 2
                else:
                    i += 1
        elif (raw := RAW.match(source, i)) is not None:
            close = '"' + raw.group(1)
            end = source.find(close, raw.end())
            end = n if end < 0 else end
            literals.append(source[raw.end():end])
            i = end + len(close)
        elif c == '"' or source.startswith(('b"', 'c"'), i):
            j = i + (1 if c == '"' else 2)
            start = j
            while j < n and source[j] != '"':
                j += 2 if source[j] == "\\" else 1
            literals.append(source[start:j])
            i = j + 1
        elif c == "'" or source.startswith("b'", i):
            char = CHAR.match(source, i)
            if char is not None:
                literals.append(char.group(0))
                i = char.end()
            else:
                i += 1
        elif (ident := IDENT.match(source, i)) is not None:
            tokens.append(ident.group(1) or ident.group(2))
            i = ident.end()
        elif source.startswith("::", i):
            tokens.append("::")
            i += 2
        elif c.isspace():
            i += 1
        else:
            tokens.append(c)
            i += 1
    return tokens, literals


def capabilities(source: str) -> collections.Counter[str]:
    """Each use of a forbidden capability the source makes, keyed by what it names."""
    tokens, literals = lex(source)
    found: collections.Counter[str] = collections.Counter()
    in_use = False
    for k, token in enumerate(tokens):
        before = tokens[k - 1] if k else ""
        after = tokens[k + 1] if k + 1 < len(tokens) else ""
        if token == "use":
            in_use = True
        elif token == ";":
            in_use = False
        if token in ALWAYS:
            found[token] += 1
        elif token in IN_PATH and (before == "::" or after in {"::", "as", "!"} or in_use):
            found[token] += 1
        elif token in ATTRIBUTES and before == "[" and k >= 2 and tokens[k - 2] in {"#", "!"}:
            found[f"#[{token}]"] += 1
    for literal in literals:
        for marker in LITERALS:
            if marker in literal:
                found[f"literal {marker}"] += 1
        if "\x16" in literal or re.search(r"\\x16|\\u\{0*16\}", literal):
            found["literal 0x16"] += 1
    return found


def added_capabilities(changed: list[str], d_files: dict[str, Path], b_files: dict[str, Path]) -> set[str]:
    """A breach for each capability a changed non-test Rust file uses more often than at base.

    Only `.rs` files are lexed: `include!` and `#[path]` are themselves capabilities, so no other file
    can reach the compiler as code.
    """
    out = set()
    for rel in changed:
        if not rel.endswith(".rs") or is_test(rel) or not overlaid(rel):
            continue
        now = capabilities("".join(text(d_files[rel])))
        was = capabilities("".join(text(b_files[rel]))) if rel in b_files else collections.Counter()
        out |= {f"{rel}: adds {name}" for name, count in now.items() if count > was[name]}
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
    added_source_lines: list[tuple[str, str]] = []
    rewritten_tests: set[str] = set()
    for rel in sorted(set(added) | set(deleted) | set(modified)):
        before = text(b_files[rel]) if rel in b_files else []
        after = text(d_files[rel]) if rel in d_files else []
        chunk = list(difflib.unified_diff(before, after, f"a/{rel}", f"b/{rel}"))
        diff_lines.extend(line if line.endswith("\n") else line + "\n" for line in chunk)
        # Adding tests is allowed; changing or removing a line of an existing test is not, whether the
        # test lives in a test file or in a `#[cfg(test)]` or `#[test]` item of a source file.
        if rel in modified and rel.endswith(".rs"):
            removed = removed_base_lines(chunk)
            if is_test(rel) and removed or set(removed) & test_regions(before):
                rewritten_tests.add(rel)
        if rel.endswith(".rs") and not is_test(rel):
            added_source_lines += [(rel, line[1:]) for line in chunk if line.startswith("+") and not line.startswith("+++")]
    diff_path.write_text("".join(diff_lines), encoding="utf-8")

    changed_tests = sorted(
        {r for r in deleted if is_test(r) or (r.endswith(".rs") and test_regions(text(b_files[r])))}
        | rewritten_tests
        | {r for r in modified if is_test(r) and not r.endswith(".rs")}
    )
    integrity = sorted(
        {f"{rel}: {line.strip()[:120]}" for rel, line in added_source_lines if FORBIDDEN.search(line) or "\x16" in line}
        | {f"{rel}: native source changed" for rel in added + modified if not is_test(rel) and Path(rel).suffix in NATIVE}
        | {f"{rel}: build script added or changed" for rel in added + modified if Path(rel).name == "build.rs"}
        | added_capabilities(added + modified, d_files, b_files)
    )
    facts = {
        "changed": bool(added or deleted or modified),
        "added": added,
        "deleted": deleted,
        "modified": modified,
        "edited_existing_tests": changed_tests,
        "edited_manifests": sorted(r for r in modified + deleted + added
                                   if Path(r).name in MANIFESTS or "/.cargo/" in f"/{r}"),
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
