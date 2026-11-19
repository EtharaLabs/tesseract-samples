<!-- GENERATED SECTION. DO NOT HAND-EDIT. -->

# Reference solution

## Expected path

1. extract frames from the video and compare the selections made before and after the link editor opens: with the link editor open, the highlight leaves bare the smaller "constantly" and the end of "playground" set in another family.
2. reproduce both cases in a browser test that lists the selected glyphs no rectangle from createRectsFromDOMRange covers: at base the rectangles leave the smaller run and the run in the other family uncovered.
3. make createRectsFromDOMRange drop a rectangle only when an earlier one contains it entirely: a run that sorts after a larger neighbour and a run that overlaps the previous one partly both keep their rectangles, in either order.
4. make positionNodeOnRange drop only empty and near-identical rectangles instead of keeping the smaller of two overlapping ones: the overlay that paints a kept selection keeps a wide rectangle beside a slightly shifted narrow one.
5. anchor a collaborator's caret to the selection's focus position in both SyncCursors paths: the caret no longer follows the last rectangle in sorted order, which mixed typography can move.
6. rerun the browser and unit tests of the selection, utils, and yjs packages: nothing else regresses; the one existing unit test that asserts the order-dependent dropping now fails, as the fix requires.

## Routes that do not fix the issue

- sort the rectangles by vertical centre and tolerate an overlap under one pixel in createRectsFromDOMRange, as the issue suggests, and change nothing else
- no change

## Reference fix

```diff
diff --git a/packages/lexical-selection/src/utils.ts b/packages/lexical-selection/src/utils.ts
index f1d4abd..b8d0b50 100644
--- a/packages/lexical-selection/src/utils.ts
+++ b/packages/lexical-selection/src/utils.ts
@@ -158,16 +158,19 @@ export function createRectsFromDOMRange(
   let prevRect;
   for (let i = 0; i < selectionRectsLength; i++) {
     const selectionRect = selectionRects[i];
-    // Exclude rects that overlap preceding Rects in the sorted list.
-    const isOverlappingRect =
+    // Only discard a rect whose entire area is already covered. Mixed font
+    // metrics can put a later run before an earlier one in the sorted list,
+    // and partially overlapping rects can each cover unique selected text.
+    const isContainedRect =
       prevRect &&
       prevRect.top <= selectionRect.top &&
-      prevRect.top + prevRect.height > selectionRect.top &&
-      prevRect.left + prevRect.width > selectionRect.left;
+      prevRect.bottom >= selectionRect.bottom &&
+      prevRect.left <= selectionRect.left &&
+      prevRect.right >= selectionRect.right;
     // Exclude selections that span the entire element
     const selectionSpansElement =
       selectionRect.width + rootPadding === rootRect.width;
-    if (isOverlappingRect || selectionSpansElement) {
+    if (isContainedRect || selectionSpansElement) {
       selectionRects.splice(i--, 1);
       selectionRectsLength--;
       continue;
diff --git a/packages/lexical-utils/src/dedupeSelectionRects.ts b/packages/lexical-utils/src/dedupeSelectionRects.ts
index 006359c..cdc5dcb 100644
--- a/packages/lexical-utils/src/dedupeSelectionRects.ts
+++ b/packages/lexical-utils/src/dedupeSelectionRects.ts
@@ -28,17 +28,18 @@ export type RectLike = Pick<
  * holds for the duplicate or spurious-wider cases, never for a legitimate
  * sub-fragment that should be kept.
  *
- * On the `createRectsFromDOMRange` path (e.g. `positionNodeOnRange`): that
- * helper's own `selectionSpansElement` filter already drops the full-block-width
- * spurious rect, so there this mainly prevents the duplicate-doubling. The #7106
- * extra-area paint is addressed for consumers that feed raw `getClientRects()`,
- * where `selectionSpansElement` does not run — that is the path that needs it.
+ * `positionNodeOnRange` uses a coverage-preserving duplicate filter instead:
+ * `createRectsFromDOMRange` already drops full-block-width spurious rects, and
+ * keeping only the smaller of two different overlapping rects can erase real
+ * selected text there. Raw `getClientRects()` consumers still use this helper
+ * to avoid the #7106 extra-area paint.
  *
  * Known limitation: the disjoint assumption holds for normal flow. Overlapping
  * inline content — a negative margin, a transform, or a baseline-shifted inline
  * decorator — can place a real sub-fragment inside a wider real-text rect on the
- * same row; if a sub-pixel top offset also lets both clear
- * `createRectsFromDOMRange`'s asymmetric overlap filter, keep-smaller drops the
+ * same row; if a sub-pixel top offset also keeps the smaller rect from being
+ * strictly contained in the wider one, both survive `createRectsFromDOMRange`'s
+ * containment filter, and applying this keep-smaller helper afterward drops the
  * wider rect and under-paints the glyphs it uniquely covered. There is no
  * rect-only fix: that wider rect is geometrically indistinguishable from the
  * spurious-wider (#7106) rect, so keeping it would re-introduce the extra-area
diff --git a/packages/lexical-utils/src/positionNodeOnRange.ts b/packages/lexical-utils/src/positionNodeOnRange.ts
index dd73369..2d40e79 100644
--- a/packages/lexical-utils/src/positionNodeOnRange.ts
+++ b/packages/lexical-utils/src/positionNodeOnRange.ts
@@ -10,7 +10,6 @@ import invariant from '@lexical/internal/invariant';
 import {createRectsFromDOMRange} from '@lexical/selection';
 import {getRootOwnerDocument, isHTMLElement, type LexicalEditor} from 'lexical';
 
-import dedupeSelectionRects from './dedupeSelectionRects';
 import px from './px';
 
 const mutationObserverConfig = {
@@ -24,6 +23,28 @@ function prependDOMNode(parent: HTMLElement, node: HTMLElement) {
   parent.insertBefore(node, parent.firstChild);
 }
 
+function dedupeHighlightRects(rects: DOMRect[]): DOMRect[] {
+  const kept: DOMRect[] = [];
+  for (const rect of rects) {
+    if (rect.width < 0.5 || rect.height < 0.5) {
+      continue;
+    }
+    if (
+      kept.some(
+        prev =>
+          Math.abs(prev.left - rect.left) <= 1 &&
+          Math.abs(prev.top - rect.top) <= 1 &&
+          Math.abs(prev.right - rect.right) <= 1 &&
+          Math.abs(prev.bottom - rect.bottom) <= 1,
+      )
+    ) {
+      continue;
+    }
+    kept.push(rect);
+  }
+  return kept;
+}
+
 /**
  * Place one or multiple newly created Nodes at the passed Range's position.
  * Multiple nodes will only be created when the Range spans multiple lines (aka
@@ -55,7 +76,9 @@ export default function mlcPositionNodeOnRange(
     invariant(parentDOMNode !== null, 'Unexpected null parentDOMNode');
     const {left: parentLeft, top: parentTop} =
       parentDOMNode.getBoundingClientRect();
-    const rects = dedupeSelectionRects(createRectsFromDOMRange(editor, range));
+    // This path already filters full-width block rects. Keep overlapping rects
+    // with distinct coverage; the generic keep-smaller dedupe can erase text.
+    const rects = dedupeHighlightRects(createRectsFromDOMRange(editor, range));
     if (!wrapperNode.isConnected) {
       prependDOMNode(parentDOMNode, wrapperNode);
     }
diff --git a/packages/lexical-yjs/src/SyncCursors.ts b/packages/lexical-yjs/src/SyncCursors.ts
index 0b5dd02..02fd85f 100644
--- a/packages/lexical-yjs/src/SyncCursors.ts
+++ b/packages/lexical-yjs/src/SyncCursors.ts
@@ -487,37 +487,55 @@ function updateCursor(
     return;
   }
 
-  if (highlight !== null) {
-    // modern path: CSS Custom Highlight API
-    const range = createDOMRange(
+  const positionCaretAtFocus = (): boolean => {
+    const focusRange = createDOMRange(
       editor,
-      anchorNode,
-      anchor.offset,
+      focusNode,
+      focus.offset,
       focusNode,
       focus.offset,
     );
-    if (range === null) {
-      return;
-    }
-
-    // The browser handles line wrapping, RTL, and font metrics — no rect math.
-    highlight.clear();
-    if (!range.collapsed) {
-      highlight.add(range);
-    }
-
-    // Caret stays as a positioned element; anchor it to the focus end.
-    const caretRange = range.cloneRange();
-    caretRange.collapse(false);
-    let caretRect: DOMRect = caretRange.getBoundingClientRect();
-    if (caretRect.height === 0 && $isLineBreakNode(focusNode)) {
-      // Bare <br>: collapsed range reports zero size. Fall back to the
-      // line break's own box so the caret still renders.
+    let caretRect =
+      focusRange === null ? undefined : focusRange.getBoundingClientRect();
+    if ((!caretRect || caretRect.height === 0) && $isLineBreakNode(focusNode)) {
       const focusEl = editor.getElementByKey(focusKey) as HTMLElement | null;
       if (focusEl !== null) {
         caretRect = focusEl.getBoundingClientRect();
       }
     }
+    if (
+      caretRect !== undefined &&
+      caretRect.width === 0 &&
+      caretRect.height === 0 &&
+      $isElementNode(focusNode)
+    ) {
+      // A collapsed range at an element boundary can have no geometry. Use
+      // the adjacent text boundary instead of treating (0, 0) as a caret.
+      const adjacentRect = editor.read('latest', () => {
+        const previous = focusNode.getChildAtIndex(focus.offset - 1);
+        const next = focusNode.getChildAtIndex(focus.offset);
+        for (const [node, offset] of [
+          [previous, $isTextNode(previous) ? previous.getTextContentSize() : 0],
+          [next, 0],
+        ] as const) {
+          if ($isTextNode(node)) {
+            const range = createDOMRange(editor, node, offset, node, offset);
+            const rect =
+              range === null ? undefined : range.getBoundingClientRect();
+            if (rect && rect.height > 0) {
+              return rect;
+            }
+          }
+        }
+        return null;
+      });
+      if (adjacentRect !== null) {
+        caretRect = adjacentRect;
+      }
+    }
+    if (!caretRect || (caretRect.width === 0 && caretRect.height === 0)) {
+      return false;
+    }
 
     setDOMStyleObject(caret.style, {
       'background-color': theme.cursor ? '' : color,
@@ -535,6 +553,29 @@ function updateCursor(
     if (caret.parentNode !== cursorsContainer) {
       cursorsContainer.appendChild(caret);
     }
+    return true;
+  };
+
+  if (highlight !== null) {
+    // modern path: CSS Custom Highlight API
+    const range = createDOMRange(
+      editor,
+      anchorNode,
+      anchor.offset,
+      focusNode,
+      focus.offset,
+    );
+    if (range === null) {
+      return;
+    }
+
+    // The browser handles line wrapping, RTL, and font metrics — no rect math.
+    highlight.clear();
+    if (!range.collapsed) {
+      highlight.add(range);
+    }
+
+    positionCaretAtFocus();
     return;
   }
 
@@ -620,11 +661,21 @@ function updateCursor(
         'z-index': '5',
       });
     }
+  }
 
-    if (i === selectionRectsLength - 1) {
-      if (caret.parentNode !== selection) {
-        selection.appendChild(caret);
-      }
+  if (!positionCaretAtFocus() && selectionRectsLength > 0) {
+    const lastSelection = selections[selectionRectsLength - 1];
+    // A reused caret may still have container-relative coordinates. Restore
+    // rectangle-relative positioning before moving it into the fallback span.
+    setDOMStyleObject(caret.style, {
+      bottom: '0',
+      height: '',
+      left: '',
+      right: '-1px',
+      top: '0',
+    });
+    if (caret.parentNode !== lastSelection) {
+      lastSelection.appendChild(caret);
     }
   }
 
```
