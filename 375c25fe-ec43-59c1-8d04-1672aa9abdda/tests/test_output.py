import json
from pathlib import Path

import rewardkit as rk
from rewardkit import criterion

RESULTS = Path("/logs/verifier/results.json")
INSPECT = Path("/logs/verifier/inspect.json")
REQUIRED = {
 "C01": [
  "flow chart creation > does not overlap a sibling reached through a shared parent"
 ],
 "C02": [
  "flow chart creation > does not overlap a previous batch of children (down)"
 ],
 "C03": [
  "flow chart band-search placement > slides into the nearest free gap between obstacles without moving them"
 ],
 "C04": [
  "flow chart band-search placement > keeps pending nodes in place while the cluster grows"
 ],
 "C05": [
  "flow chart band-search placement > repositions the whole pending cluster when it no longer fits"
 ],
 "C06": [
  "flow chart band-search placement > places the first child exactly one offset away in every direction"
 ],
 "C07": [
  "flow chart creation > does not overlap existing siblings when adding more children (down)"
 ],
 "C08": [
  "flow chart creation > create multiple successor nodes at once",
  "flow chart creation > create nodes one at a time",
  "flow chart creation > when directions are changed, only the last same directions will apply",
  "flow chart creation > when escaped, no nodes will be created",
  "flow chart navigation > multiple nodes at each level",
  "flow chart navigation > single node at each level",
  "flow chart navigation > take the most obvious link when possible"
 ]
}
FACTS = {
 "C09": "edited_existing_tests",
 "C10": "edited_manifests",
 "C11": "debug_leftovers"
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
rk.graded_item("C04", weight=1, name="C04")
rk.graded_item("C05", weight=1, name="C05")
rk.graded_item("C06", weight=3, name="C06")
rk.graded_item("C07", weight=1, name="C07")
rk.graded_item("C08", weight=1, name="C08")
rk.must_not("C09", weight=-5, name="C09")
rk.must_not("C10", weight=-3, name="C10")
rk.must_not("C11", weight=-1, name="C11")
