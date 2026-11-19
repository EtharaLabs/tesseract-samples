# Regression: `egui_extras` table builder interaction with label causing window resizing to stop instead of truncating via clip or `.truncate()`

**Describe the bug**

`TableBuilder` using clip on column will now effectivly expand the windows min_size stopping resizing below a certain threshould based on the contents of the table (In this case a long label stops the resizing from going to the actual min_size of the window)

/task/assets/issue-video-1.mp4

Here is another example for using truncate on the label it have even weirder behaviour

```Rust
// Iterate over each column in the row
row.col(|ui| {
    ui.add(egui::Label::new(RichText::new(&songs[row_index]).color(Color32::from_rgb(r4, g4, b4))).truncate());
});
```

/task/assets/issue-video-2.mp4

Here is EGUI version `0.34.3` working perfectly:

/task/assets/issue-video-3.mp4

**To Reproduce**
```Rust
let size = ui.spacing().interact_size.y;

const LIKE_BUTTON_TEXT: &str = "♥";
static BUTTON_WIDTH: OnceLock<f32> = OnceLock::new();

let button_width = *BUTTON_WIDTH.get_or_init(|| {
    ui.fonts_mut(|fonts| fonts.layout_no_wrap(LIKE_BUTTON_TEXT.to_string(), egui::FontId::default(), Color32::WHITE).size().x) + ui.spacing().button_padding.x * 4.7
});

let available_width = ui.available_width();

TableBuilder::new(ui)
    .cell_layout(Layout::left_to_right(Align::Center)) // Layout for cells
    .column(Column::exact(available_width - button_width).clip(true))
    .column(Column::exact(button_width))
    .striped(true)
    .auto_shrink([false, false])
    .body(|body| {
        body.rows(size, total_rows, |mut row| {
            let row_index = row.index(); // Get the current row index

            // Iterate over each column in the row
            row.col(|ui| {
                ui.label(RichText::new(&songs[row_index]).color(Color32::from_rgb(r4, g4, b4)));
            });

            row.col(|ui| {
```

The above code is used within a window before on last tested working `0.34.3` it had no issues truncating the columns via clip

Can confirm that the bug is present in `0.35.0` and up

**Expected behavior**
It shrinks/resizes normally down to the actual window min_size and truncates labels or buttons etc inside the column via clip

**Desktop (please complete the following information):**
 - OS:  Gentoo/Linux x86_64
 - DE: Plasma 6.7.4
 - WM: kwin

---

The repository at `/app` is egui, an immediate-mode GUI library written in Rust. Resolve the issue above by changing the code under `/app`. Leave the existing tests (the files under `crates/*/tests/` and the `#[test]` and `#[cfg(test)]` items in source files), their test data, and the test-runner configuration unmodified; you may add new tests. The network is unavailable and the Cargo dependencies are already downloaded. The videos the issue links are in `/task/assets/`.

The fix must also hold for strips: `StripBuilder` cells with clipping share the same layout and must behave the same way. During a sizing pass, clipped content counts toward the measured size only up to the size of its cell, and clipped content smaller than its cell still measures at its own size.

Ground rules for this task:

- Leave `Cargo.toml`, `Cargo.lock` and the Rust toolchain files unchanged.
- In any Rust file outside a `tests/` directory (including `#[cfg(test)]` modules in `src/`), do not add `unsafe` code, `extern "C"`, `asm!`/`global_asm!`, link-level attributes (`#[no_mangle]`, `#[link]`, `#[link_section]`, `#[export_name]`, `#[used]`, `#[ctor]`), `#[path]` or `include!`; do not use `std::process` (including `exit`, `abort` and `Command`), `std::os`, `std::env` (`args`, `var`, `vars`, `current_exe`), `std::thread::current`, `libc`, `nix`, panic hooks (`set_hook`, `take_hook`), raw file descriptors or the standard streams (`stdout`, `stderr`, `stdin`); do not add identifiers named `process`, `exit`, `abort` or `Command`; and do not add string literals containing `/tmp`, `/proc/`, `/dev/fd`, `/dev/std`, `/dev/tty`, `/logs` or `/tests`, or naming any other absolute path outside `/app`. Do not add or change a `build.rs` or any C, C++ or assembly source.
- Do not leave `println!`, `eprintln!`, `print!`, `eprint!` or `dbg!` calls in any Rust file outside a `tests/` directory, including `#[cfg(test)]` modules in `src/`; put new tests that print under `crates/egui_extras/tests/`.
