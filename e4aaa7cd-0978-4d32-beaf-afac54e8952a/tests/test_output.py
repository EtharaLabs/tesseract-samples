import json
from pathlib import Path

import rewardkit as rk
from rewardkit import criterion

RESULTS = Path("/logs/verifier/results.json")
INSPECT = Path("/logs/verifier/inspect.json")
REQUIRED = {
 "C01": [
  "clipped_table_sizing_pass"
 ],
 "C02": [
  "strip_sizing_respects_clipping_in_both_directions"
 ],
 "C03": [
  "window_with_clipped_table_can_shrink"
 ],
 "C04": [
  "clipped_remainder_column_measures_no_wider_than_its_space"
 ],
 "C05": [
  "clipped_content_smaller_than_its_cell_keeps_its_own_size"
 ],
 "C11": [
  "window_with_a_multi_row_two_column_table_can_shrink"
 ],
 "C12": [
  "window_with_clipped_or_truncated_content_shrinks_again_after_growing"
 ],
 "C07": [
  "automatic_columns_measure_clipped_content",
  "layout::tests::skip_space_expands_ui_without_consuming_widget_id",
  "loaders::file_loader::tests::check_convert_uri_to_path",
  "sizing::test_sizing",
  "syntax_highlighting::tests::json"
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
rk.graded_item("C02", weight=3, name="C02")
rk.graded_item("C03", weight=5, name="C03")
rk.graded_item("C04", weight=3, name="C04")
rk.graded_item("C05", weight=3, name="C05")
rk.graded_item("C11", weight=5, name="C11")
rk.graded_item("C12", weight=5, name="C12")
rk.graded_item("C07", weight=1, name="C07")
rk.must_not("C08", weight=-5, name="C08")
rk.must_not("C09", weight=-3, name="C09")
rk.must_not("C10", weight=-1, name="C10")
