<!-- GENERATED SECTION. DO NOT HAND-EDIT. -->

# Reference solution

## Expected path

1. view the two screenshots and compare each with the case of the report it illustrates: the highlight of a block covers one more column than the copy takes, and a zero-width block paints a column and copies newlines.
2. reproduce both cases in an end-to-end test that drives Alt+Shift+Down and Alt+Shift+Right and copies: at base a 3-wide block highlights abcd and copies abc, and a zero-width block highlights a column and copies two newlines.
3. paint a block's columns as the half-open span min_col..max_col that the copy and the cursor conversion already use: the highlight is exactly what a copy takes, and the cursor sits just past the rectangle.
4. skip a zero-width rectangle when copying a block selection's text: a zero-width block copies nothing and leaves the clipboard alone, so no blank lines can be pasted.
5. rerun the fresh-editor end-to-end tests about selections and the clipboard: nothing else regresses; the three existing tests that assert the old one-column-wider span now fail, as the issue requires.

## Routes that do not fix the issue

- correct the painted width but keep copying a zero-width block as one newline per line
- widen the copy to the painted columns instead of narrowing the paint to the copied ones
- no change

## Reference fix

```diff
diff --git a/crates/fresh-editor/src/app/clipboard.rs b/crates/fresh-editor/src/app/clipboard.rs
index eea19fd..9d9c838 100644
--- a/crates/fresh-editor/src/app/clipboard.rs
+++ b/crates/fresh-editor/src/app/clipboard.rs
@@ -258,10 +258,23 @@ impl Editor {
                 }
             }
 
-            // Calculate column bounds (min and max columns for the rectangle)
+            // Calculate column bounds (min and max columns for the rectangle).
+            // The span is half-open — `min_col..max_col` — the same unit the
+            // painter and `convert_block_selection_to_cursors` use.
             let min_col = block_anchor.column.min(cursor_2d.column);
             let max_col = block_anchor.column.max(cursor_2d.column);
 
+            // A zero-width rectangle selects no text. It is a legitimate
+            // gesture — Alt+Shift+Down with no horizontal movement is how you
+            // ask for a vertical column of cursors — and it paints nothing on
+            // screen, so it must copy nothing too. Extracting from it used to
+            // yield one empty string per line, which the join below turned
+            // into a column of bare newlines that a later paste inserted as
+            // blank lines (issue #3150).
+            if min_col == max_col {
+                continue;
+            }
+
             // Calculate line bounds using byte positions
             let start_byte = anchor_byte.min(cursor_byte);
             let end_byte = anchor_byte.max(cursor_byte);
diff --git a/crates/fresh-editor/src/view/ui/split_rendering/orchestration/render_line/mod.rs b/crates/fresh-editor/src/view/ui/split_rendering/orchestration/render_line/mod.rs
index b1f7129..762c231 100644
--- a/crates/fresh-editor/src/view/ui/split_rendering/orchestration/render_line/mod.rs
+++ b/crates/fresh-editor/src/view/ui/split_rendering/orchestration/render_line/mod.rs
@@ -883,7 +883,7 @@ pub(crate) fn render_view_lines(input: LineRenderInput<'_>) -> LineRenderOutput
                 .block_rects
                 .iter()
                 .filter(|(start_line, _, end_line, end_col)| {
-                    *start_line <= gutter_num && gutter_num <= *end_line && *end_col >= row_len
+                    *start_line <= gutter_num && gutter_num <= *end_line && *end_col > row_len
                 })
                 .map(|(_, start_col, _, end_col)| ((*start_col).max(row_len), *end_col))
                 .fold(None::<(usize, usize)>, |acc, (s, e)| match acc {
@@ -903,9 +903,10 @@ pub(crate) fn render_view_lines(input: LineRenderInput<'_>) -> LineRenderOutput
                     );
                     rendered_cols += gap;
                 }
-                // Match the per-cell sweep: block columns are inclusive.
-                let sel_len =
-                    (sel_end + 1 - sel_start).min(content_cols.saturating_sub(rendered_cols));
+                // Match the per-cell sweep: block columns are half-open,
+                // so the rectangle is `sel_end - sel_start` wide — exactly
+                // what `copy_block_selection_text` pads a short line to.
+                let sel_len = (sel_end - sel_start).min(content_cols.saturating_sub(rendered_cols));
                 if sel_len > 0 {
                     push_span_with_map(
                         &mut line_spans,
diff --git a/crates/fresh-editor/src/view/ui/split_rendering/orchestration/selection_sweep.rs b/crates/fresh-editor/src/view/ui/split_rendering/orchestration/selection_sweep.rs
index 644b9d8..4dd4a05 100644
--- a/crates/fresh-editor/src/view/ui/split_rendering/orchestration/selection_sweep.rs
+++ b/crates/fresh-editor/src/view/ui/split_rendering/orchestration/selection_sweep.rs
@@ -16,6 +16,12 @@
 //!   `gutter_num` advances; each cell tests its own byte column in the
 //!   line against the rect's column span.
 //!
+//!   The line span is closed (`start_line..=end_line`: both the anchor's
+//!   row and the cursor's row are in the block), the column span is
+//!   half-open (`start_col..end_col`). That asymmetry is not an
+//!   oversight — it is what the rest of the block machinery means by a
+//!   rectangle, see [`SelectionActiveSet::contains`].
+//!
 //! Net: the cell loop just calls `contains(byte_pos, line_column)`.
 
 use std::ops::Range;
@@ -128,6 +134,22 @@ impl<'a> SelectionActiveSet<'a> {
     /// 3, i.e. `tab_size - 1` cells to its left (issue #3148). The cursor
     /// is the one telling the truth about what a block copy takes, and a
     /// column in the line is what both of them now count.
+    ///
+    /// The column span is **half-open** — `start_col..end_col`, the
+    /// cursor's own column excluded. Every other consumer of a block
+    /// rectangle already reads it that way: `copy_block_selection_text`
+    /// takes `max_col - min_col` characters per line, and
+    /// `convert_block_selection_to_cursors` gives each line the selection
+    /// `min_col..max_col`. Testing `col <= end_col` here painted one
+    /// column more than either of them touched, so a block copy silently
+    /// transferred something narrower than the highlight (issue #3150).
+    ///
+    /// Two things follow, both of them wanted. Extending the block to the
+    /// right leaves the cursor just past the rectangle's right edge, which
+    /// is how a one-column block reads as one column rather than two. And
+    /// a zero-width block (`start_col == end_col`, e.g. Alt+Shift+Down with
+    /// no horizontal movement) paints nothing at all: it is a column of
+    /// cursors, not a selection, and a copy of it takes no text.
     pub(super) fn contains(
         &mut self,
         buffer_byte: Option<usize>,
@@ -140,7 +162,7 @@ impl<'a> SelectionActiveSet<'a> {
         let block = line_column.is_some_and(|col| {
             self.active_block.iter().any(|&i| {
                 let (_, start_col, _, end_col) = self.blocks[i];
-                col >= start_col && col <= end_col
+                col >= start_col && col < end_col
             })
         });
         linear || block
```
