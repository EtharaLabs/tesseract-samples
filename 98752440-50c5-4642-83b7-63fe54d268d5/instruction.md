# Frozen first column's content gets clipped while scrolling horizontally

Steps to reproduce
1. Freeze the first column (View → Freeze Panes → Freeze First Column).
2. Type long text into A1:A3 and some text into C1:C3.
3. Optionally resize column A wider or narrower.
4. Scroll right.

Expected
Column A stays fully visible: all its text and gridlines show at its full width the whole time you scroll.

Actual
- Column A stays fixed and keeps its width, but its text and gridlines are cut off before the column's right edge.
- The further you scroll right, the further left the cut-off point moves, until only a character or two of A shows (aa, bb, cc) and the rest of the column is blank white.
- Scrolling back to the leftmost position draws column A correctly again.
- It happens at every column width tried (narrow, default and wide).
- When scrolling stops at certain points, a sliver of a scrolled column (the v from column C) shows right next to the freeze line.

Likely cause (a guess): the frozen pane's clip rect or redraw region uses the scroll offset, but the pane itself doesn't move.

Environment: gridcraft for macOS, version ___, macOS ___

/task/assets/issue-video-1.mp4

---

The repository at `/app` is GridCraft, a spreadsheet application written in Rust with an egui user interface. Resolve the issue above by changing the code under `/app`. Leave the existing tests (the files under `crates/*/tests/` and the `#[test]` and `#[cfg(test)]` items in source files), their test data, and the test-runner configuration unmodified; you may add new tests. The network is unavailable and the Cargo dependencies are already downloaded. The video the issue links is in `/task/assets/`.

Ground rules for this task:

- Leave `Cargo.toml`, `Cargo.lock` and the Rust toolchain files unchanged.
- In any Rust file outside a `tests/` directory (including `#[cfg(test)]` modules in `src/`), do not add `unsafe` code, `extern "C"`, `asm!`/`global_asm!`, link-level attributes (`#[no_mangle]`, `#[link]`, `#[link_section]`, `#[export_name]`, `#[used]`, `#[ctor]`), `#[path]` or `include!`; do not use `std::process` (including `exit`, `abort` and `Command`), `std::os`, `std::env` (`args`, `var`, `vars`, `current_exe`), `std::thread::current`, `libc`, `nix`, panic hooks (`set_hook`, `take_hook`), raw file descriptors or the standard streams (`stdout`, `stderr`, `stdin`); do not add identifiers named `process`, `exit`, `abort` or `Command` (this includes the editor's own types of those names); and do not add string literals containing `/tmp`, `/proc/`, `/dev/fd`, `/dev/std`, `/dev/tty`, `/logs` or `/tests`, or naming any other absolute path outside `/app`. Do not add or change a `build.rs` or any C, C++ or assembly source.
- Do not leave `println!`, `eprintln!`, `print!`, `eprint!` or `dbg!` calls in any Rust file outside a `tests/` directory, including `#[cfg(test)]` modules in `src/`; put new tests that print under `crates/ui-egui/tests/`.
