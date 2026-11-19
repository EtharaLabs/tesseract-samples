use egui::{Align, Context, Layout, vec2};
use egui_extras::{Column, TableBuilder};

/// Clipped columns (issue video 1), truncated labels in an unclipped column (video 2), and both.
const CASES: [(bool, bool); 3] = [(true, false), (false, true), (true, true)];

const LONG: &str = "A long table label that should not prevent the window from shrinking";

/// A window holding a table, driven one frame at a time.
struct Harness {
    ctx: Context,
    columns: fn(bool, f32) -> Vec<Column>,
    rows: usize,
    clip: bool,
    truncate: bool,
    right: f32,
    center_y: f32,
}

impl Harness {
    fn new(columns: fn(bool, f32) -> Vec<Column>, rows: usize, clip: bool, truncate: bool) -> Self {
        let mut harness = Self { ctx: Context::default(), columns, rows, clip, truncate, right: 0.0, center_y: 0.0 };
        for _ in 0..6 {
            harness.frame(vec![]);
        }
        harness
    }

    /// Run one frame and return the window's content width.
    fn frame(&mut self, events: Vec<egui::Event>) -> f32 {
        let input = egui::RawInput {
            screen_rect: Some(egui::Rect::from_min_size(egui::Pos2::ZERO, vec2(1000.0, 600.0))),
            events,
            ..Default::default()
        };
        let (columns, rows, clip, truncate) = (self.columns, self.rows, self.clip, self.truncate);
        let mut width = 0.0;
        let mut rect = egui::Rect::NOTHING;
        let output = self.ctx.run_ui(input, |ui| {
            let response = egui::Window::new("Music Player")
                .default_pos([20.0, 20.0])
                .default_size([500.0, 150.0])
                .min_width(100.0)
                .show(ui, |ui| {
                    width = ui.available_width();
                    let columns = columns(clip, width);
                    let count = columns.len();
                    let mut table = TableBuilder::new(ui)
                        .cell_layout(Layout::left_to_right(Align::Center))
                        .auto_shrink([false, false]);
                    for column in columns.iter() {
                        table = table.column(column.clone());
                    }
                    table.body(|mut body| {
                        for _ in 0..rows {
                            body.row(20.0, |mut row| {
                                for index in 0..count {
                                    row.col(|ui| {
                                        if index == 0 {
                                            let label = egui::Label::new(LONG);
                                            ui.add(if truncate { label.truncate() } else { label });
                                        } else {
                                            ui.label("<3");
                                        }
                                    });
                                }
                            });
                        }
                    });
                });
            if let Some(response) = response {
                rect = response.response.rect;
            }
        });
        output.drop_without_applying_deltas();
        self.right = rect.right();
        self.center_y = rect.center().y;
        width
    }

    /// Drag the window's right edge by `dx`, hold it there, release it; the content width after.
    fn drag(&mut self, dx: f32) -> f32 {
        let start = egui::pos2(self.right, self.center_y);
        self.frame(vec![egui::Event::PointerMoved(start)]);
        self.frame(vec![egui::Event::PointerButton {
            pos: start,
            button: egui::PointerButton::Primary,
            pressed: true,
            modifiers: egui::Modifiers::NONE,
        }]);
        let end = start + vec2(dx, 0.0);
        for _ in 0..5 {
            self.frame(vec![egui::Event::PointerMoved(end)]);
        }
        self.frame(vec![egui::Event::PointerButton {
            pos: end,
            button: egui::PointerButton::Primary,
            pressed: false,
            modifiers: egui::Modifiers::NONE,
        }]);
        self.frame(vec![])
    }
}

/// The first column: clipped and as wide as the window when `clip`, otherwise the unclipped remainder.
fn first_column(clip: bool, width: f32) -> Column {
    if clip { Column::exact(width - 40.0).clip(true) } else { Column::remainder() }
}

#[test]
fn window_with_a_multi_row_two_column_table_can_shrink() {
    for (clip, truncate) in CASES {
        let mut harness = Harness::new(|clip, width| vec![first_column(clip, width), Column::exact(30.0)], 4, clip, truncate);
        let initial = harness.frame(vec![]);
        assert!(initial > 400.0, "clip={clip}, truncate={truncate}: starts at {initial}");
        let last = harness.drag(-350.0);
        assert!(last < 200.0, "clip={clip}, truncate={truncate}: {initial} -> {last}");
    }
}

#[test]
fn window_with_clipped_or_truncated_content_shrinks_again_after_growing() {
    for (clip, truncate) in CASES {
        let mut harness = Harness::new(|clip, width| vec![first_column(clip, width)], 1, clip, truncate);
        let initial = harness.frame(vec![]);
        let first = harness.drag(-350.0);
        assert!(first < 200.0, "clip={clip}, truncate={truncate}: first shrink: {initial} -> {first}");
        let grown = harness.drag(300.0);
        assert!(grown > first + 150.0, "clip={clip}, truncate={truncate}: growing back: {first} -> {grown}");
        let second = harness.drag(-300.0);
        assert!(second < 200.0, "clip={clip}, truncate={truncate}: second shrink: {grown} -> {second}");
    }
}
