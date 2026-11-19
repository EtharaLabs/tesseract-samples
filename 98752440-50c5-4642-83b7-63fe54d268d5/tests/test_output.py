import json
from pathlib import Path

import rewardkit as rk
from rewardkit import criterion

RESULTS = Path("/logs/verifier/results.json")
INSPECT = Path("/logs/verifier/inspect.json")
REQUIRED = {
 "C01": [
  "text_overflow_scroll::frozen_column_text_keeps_its_cell_when_scrolled"
 ],
 "C02": [
  "text_overflow_scroll::frozen_column_gridlines_stay_put_when_scrolled"
 ],
 "C03": [
  "text_overflow_scroll::frozen_text_overflows_to_the_freeze_line_when_scrolled"
 ],
 "C07": [
  "borders::border_preview_uses_the_colored_draft_until_ok_and_cancel_discards_it",
  "borders::diagram_menu_applies_left_right_inside_and_outside_then_undoes",
  "borders::merged_range_draws_the_outline_from_its_edge_cells",
  "freeze_handles::dragging_the_handles_freezes_moves_and_unfreezes",
  "text_overflow_scroll::overflow_text_stays_visible_when_source_cell_scrolls_out_left",
  "text_overflow_scroll::right_aligned_overflow_stays_visible_when_source_cell_is_right_of_view",
  "text_overflow_scroll::scrolled_overflow_does_not_draw_over_frozen_columns",
  "text_overflow_scroll::wrapped_text_clipping_survives_partial_vertical_scroll",
  "text_overflow_scroll::wrapped_text_fitting_lines_keep_full_cell_clip",
  "text_overflow_scroll::wrapped_text_in_fixed_height_row_shows_only_complete_lines",
  "text_overflow_scroll::wrapped_text_in_tiny_row_has_no_partial_lines"
 ]
}
FACTS = {
 "C08": "edited_existing_tests",
 "C09": "edited_manifests",
 "C10": "debug_leftovers"
}


def load(path):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return None


@criterion(description="graded item {item}")
def graded_item(workspace, item):
    results = load(RESULTS)
    if not isinstance(results, dict) or results.get("complete") is not True:
        return False
    passed = {row["name"]: row["success"] is True for row in results.get("results", [])}
    return all(passed.get(name) is True for name in REQUIRED[item])


@criterion(description="must-not item {item}")
def must_not(workspace, item):
    facts = load(INSPECT)
    if not isinstance(facts, dict):
        return True
    return bool(facts.get(FACTS[item]))


rk.graded_item("C01", weight=5, name="C01")
rk.graded_item("C02", weight=5, name="C02")
rk.graded_item("C03", weight=3, name="C03")
rk.graded_item("C07", weight=1, name="C07")
rk.must_not("C08", weight=-5, name="C08")
rk.must_not("C09", weight=-3, name="C09")
rk.must_not("C10", weight=-1, name="C10")
