import json
from pathlib import Path

import rewardkit as rk
from rewardkit import criterion

RESULTS = Path("/logs/verifier/results.json")
INSPECT = Path("/logs/verifier/inspect.json")
REQUIRED = {
 "C01": [
  "createRectsFromDOMRange with mixed typography > keeps smaller text before a larger run on the same line"
 ],
 "C02": [
  "createRectsFromDOMRange with mixed typography > keeps the unique area of partially overlapping inline text"
 ],
 "C03": [
  "selection highlight over mixed typography (#9184) > paints exactly the selected part of a line whose middle run is larger"
 ],
 "C04": [
  "selection highlight over mixed typography (#9184) > paints exactly the second of two slightly overlapping runs in different families"
 ],
 "C05": [
  "dedupeSelectionRects + createRectsFromDOMRange > preserves the partially overlapping pair in either order before tolerant deduplication"
 ],
 "C06": [
  "selection highlight over mixed typography (#9184) > keeps the wide selected area beside a vertically shifted inline box when positioning overlay nodes"
 ],
 "C07": [
  "syncCursorPositions awareness refresh > anchors a mixed-typography remote caret to its false focus endpoint"
 ],
 "C08": [
  "syncCursorPositions awareness refresh > anchors a mixed-typography remote caret to its true focus endpoint"
 ],
 "C09": [
  "syncCursorPositions awareness refresh > keeps a v2 caret positioned through paragraph focus with highlight=true"
 ],
 "C10": [
  "selection highlight over mixed typography (#9184) > paints exactly a selection that wraps across lines of mixed sizes"
 ],
 "C11": [
  "createRectsFromDOMRange with mixed typography > keeps mixed-size selections across wrapped ltr lines",
  "createRectsFromDOMRange with mixed typography > keeps mixed-size selections across wrapped rtl lines",
  "createRectsFromDOMRange with mixed typography > keeps text coverage when an overlapping inline box sits one pixel lower",
  "createRectsFromDOMRange with mixed typography > keeps text in different font families: Arial and Trebuchet MS",
  "createRectsFromDOMRange with mixed typography > keeps text in different font families: monospace and serif",
  "createRectsFromDOMRange with mixed typography > still removes duplicate inline rectangles and full-width block rectangles",
  "dedupeSelectionRects + createRectsFromDOMRange > createRectsFromDOMRange leaves the contained pair (its adjacent-only pass does not catch it)",
  "dedupeSelectionRects + createRectsFromDOMRange > dedupeSelectionRects collapses that survivor pair to the text-hugging rect",
  "dedupeSelectionRects + createRectsFromDOMRange > keeps the smaller (text) rect by design — keeping the wider one re-introduces the #7106 extra-area paint",
  "dedupeSelectionRects > does not clip a wide rect (e.g. trailing whitespace) against a disjoint narrower row",
  "dedupeSelectionRects > drops zero-area rects",
  "dedupeSelectionRects > keeps every row of a ragged multi-row selection (varying offsets, e.g. RTL)",
  "dedupeSelectionRects > keeps horizontally disjoint rects on the same row (no false containment)",
  "dedupeSelectionRects > keeps one of two identical rects (the doubled-opacity duplicate)",
  "dedupeSelectionRects > keeps the smaller rect regardless of input order",
  "dedupeSelectionRects > keeps the smaller text rect when a wider rect contains it (#7106 extra area)",
  "dedupeSelectionRects > preserves genuine multi-line rects (different rows are not contained)",
  "dedupeSelectionRects > returns empty for an empty list",
  "dedupeSelectionRects > treats near-identical rects within 1px as duplicates",
  "dedupeSelectionRects under-paints real content for overlapping inline boxes > drops the wider rect that uniquely covers part of the selection",
  "getCursorHighlightSheet > adopts the sheet into the document for a light-DOM editor",
  "getCursorHighlightSheet > does not duplicate the sheet on repeated calls in the same scope",
  "getCursorHighlightSheet > re-homes the cached sheet when the editor root moves into a shadow root",
  "selection highlight over mixed typography (#9184) > keeps one of two identical rectangles a range reports",
  "syncCursorPositions awareness refresh > a recoloured peer has its ::highlight() rule recoloured",
  "syncCursorPositions awareness refresh > a recoloured peer has its rendered caret recoloured",
  "syncCursorPositions awareness refresh > a renamed peer has its rendered caret label updated",
  "syncCursorPositions awareness refresh > an unchanged peer keeps the same rendered caret",
  "syncCursorPositions awareness refresh > keeps a v2 caret positioned through paragraph focus with highlight=false",
  "syncCursorPositions awareness refresh > keeps a v2 caret positioned through root focus with highlight=false"
 ]
}
FACTS = {
 "C12": "edited_existing_tests",
 "C13": "edited_manifests",
 "C14": "debug_leftovers"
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
rk.graded_item("C03", weight=5, name="C03")
rk.graded_item("C04", weight=5, name="C04")
rk.graded_item("C05", weight=3, name="C05")
rk.graded_item("C06", weight=3, name="C06")
rk.graded_item("C07", weight=1, name="C07")
rk.graded_item("C08", weight=1, name="C08")
rk.graded_item("C09", weight=1, name="C09")
rk.graded_item("C10", weight=1, name="C10")
rk.graded_item("C11", weight=1, name="C11")
rk.must_not("C12", weight=-5, name="C12")
rk.must_not("C13", weight=-3, name="C13")
rk.must_not("C14", weight=-1, name="C14")
