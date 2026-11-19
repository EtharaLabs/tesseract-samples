use egui::{Align, Context, Layout, UiBuilder, vec2};
use egui_extras::{Column, TableBuilder};

/// The width a sizing pass measures for one clipped table column holding content `content_width` wide.
fn measured_table_width(column: Column, content_width: f32) -> f32 {
    let ctx = Context::default();
    let mut measured = 0.0;
    let output = ctx.run_ui(Default::default(), |ui| {
        let mut ui = ui.new_child(UiBuilder::new().sizing_pass().max_rect(egui::Rect::from_min_size(
            ui.cursor().min,
            vec2(300.0, 200.0),
        )));
        TableBuilder::new(&mut ui)
            .cell_layout(Layout::left_to_right(Align::Center))
            .column(column)
            .vscroll(false)
            .body(|mut body| {
                body.row(20.0, |mut row| {
                    row.col(|ui| {
                        ui.allocate_space(vec2(content_width, 10.0));
                    });
                });
            });
        measured = ui.min_size().x;
    });
    output.drop_without_applying_deltas();
    measured
}

#[test]
fn clipped_content_smaller_than_its_cell_keeps_its_own_size() {
    for horizontal in [false, true] {
        let ctx = Context::default();
        let mut measured = egui::Vec2::ZERO;
        ctx.run_ui(Default::default(), |ui| {
            let mut ui = ui.new_child(UiBuilder::new().sizing_pass().max_rect(egui::Rect::from_min_size(
                ui.cursor().min,
                vec2(100.0, 80.0),
            )));
            let builder = egui_extras::StripBuilder::new(&mut ui)
                .clip(true)
                .size(egui_extras::Size::exact(40.0));
            let contents = |mut strip: egui_extras::Strip<'_, '_>| {
                strip.cell(|ui| {
                    ui.allocate_space(vec2(10.0, 12.0));
                });
            };
            if horizontal {
                builder.horizontal(contents);
            } else {
                builder.vertical(contents);
            }
            measured = ui.min_size();
        })
        .drop_without_applying_deltas();
        assert_eq!(measured, vec2(10.0, 12.0), "horizontal={horizontal}");
    }
    assert_eq!(measured_table_width(Column::exact(100.0).clip(true), 30.0), 30.0);
    assert_eq!(measured_table_width(Column::remainder().clip(true), 30.0), 30.0);
}

#[test]
fn clipped_remainder_column_measures_no_wider_than_its_space() {
    assert_eq!(measured_table_width(Column::remainder().clip(true), 400.0), 300.0);
    assert_eq!(measured_table_width(Column::remainder().clip(false), 400.0), 400.0);
}
