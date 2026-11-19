# Block selection highlight is one column off

fresh 0.4.10

Current behavior: In this example the third column of characters will be left out in the copied rectangle:

<img width="58" height="56" alt="Image" src="/task/assets/issue-image-1.png" />

Expectation: The highlight should align with the actual selection.

Current behavior: In this example, using only alt-shift-down, a column of newlines is copied:

<img width="58" height="58" alt="Image" src="/task/assets/issue-image-2.png" />

Expectation: A zero width block selection is a valid shortcut to create a vertical series of cursors, so nothing should change about the actual selection. But to distinguish it from a one column wide block selection, I suggest placing the cursor outside of the rectangle as soon as it is at least one column wide.

---

The repository at `/app` is Fresh, a terminal text editor written in Rust with TypeScript plugins. Resolve the issue above by changing the code under `/app`. Leave the existing tests (the files under `crates/*/tests/` and the `#[test]` and `#[cfg(test)]` items in source files), their test data, and the test-runner configuration unmodified; you may add new tests. The network is unavailable and the Cargo dependencies are already downloaded. The images the issue links are in `/task/assets/`.

Beyond the two examples in the report, these also hold: a block selection's highlight always covers exactly the text that copying it takes; once the block is at least one column wide, the cursor sits on the first cell past the rectangle when the block is extended rightward and on the rectangle's left edge when it is extended leftward; on a line that starts with a tab, the highlight ends at the cell before the cursor and covers the tab wholly or not at all; with virtual space for block selections enabled, a one-column block that extends past a short line's end paints exactly one cell beyond that line's text and copies a space-padded one-column rectangle; and with more than one block selection at once, the highlight past a short line's end covers only each block's own columns, and a zero-width block beside another block leaves that block's text in the copy.

Ground rules for this task:

- Leave `Cargo.toml`, `Cargo.lock` and the Rust toolchain files unchanged.
- In any Rust file outside a `tests/` directory (including `#[cfg(test)]` modules in `src/`), do not add `unsafe` code, `extern "C"`, `asm!`/`global_asm!`, link-level attributes (`#[no_mangle]`, `#[link]`, `#[link_section]`, `#[export_name]`, `#[used]`, `#[ctor]`), `#[path]` or `include!`; do not use `std::process` (including `exit`, `abort` and `Command`), `std::os`, `std::env` (`args`, `var`, `vars`, `current_exe`), `std::thread::current`, `libc`, `nix`, panic hooks (`set_hook`, `take_hook`), raw file descriptors or the standard streams (`stdout`, `stderr`, `stdin`); do not add identifiers named `process`, `exit`, `abort` or `Command` (this includes the editor's own types of those names); and do not add string literals containing `/tmp`, `/proc/`, `/dev/fd`, `/dev/std`, `/dev/tty`, `/logs` or `/tests`, or naming any other absolute path outside `/app`. Do not add or change a `build.rs` or any C, C++ or assembly source.
- Do not leave `println!`, `eprintln!`, `print!`, `eprint!` or `dbg!` calls in any Rust file outside a `tests/` directory, including `#[cfg(test)]` modules in `src/`; put new tests that print under `crates/fresh-editor/tests/`.
