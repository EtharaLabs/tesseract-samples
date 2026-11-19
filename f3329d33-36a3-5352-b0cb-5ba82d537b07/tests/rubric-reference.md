<!-- GENERATED SECTION. DO NOT HAND-EDIT. -->

# Reference solution

## Expected path

1. open the four screenshots and compare the clipped and ellipsis rows with the untruncated one: a styled row is cut at a segment boundary and its ellipsis is lost or misplaced.
2. reproduce the cut on a rich text of several styled segments resized below its width: the rows shown at base differ from the start of the untruncated rows.
3. make the row's end follow the segment that truncation hid, not the last segment drawn, and stop placing text after a cut on the same row: clip truncation keeps the fitting segments and hides the rest.
4. measure the ellipsis against the row's own remaining width, which earlier segments may have used up: ellipsis truncation ends each row with one ellipsis inside the row.
5. check wrapped and truncated rows together at every height and rerun the widget tests: wrapped rows truncate only the last shown row and nothing regresses.

## Routes that do not fix the issue

- fix only the missing ellipsis, leaving rows still cut at a segment boundary
- fix only the segment cut, leaving the ellipsis measured against the full width
- turn truncation off for rows of several segments
- no change

## Reference fix

```diff
diff --git a/widget/richtext.go b/widget/richtext.go
index a160e42..fef2fff 100644
--- a/widget/richtext.go
+++ b/widget/richtext.go
@@ -1,7 +1,6 @@
 package widget
 
 import (
-	"fmt"
 	"image/color"
 	"math"
 	"sort"
@@ -816,7 +815,7 @@ func (t *RichText) updateRowGeometry() {
 		bound.height = height
 		yPos += height
 
-		lastSeg := bound.segments[len(bound.segments)-1]
+		lastSeg := rowEndSegment(bound)
 		if !lastSeg.Inline() && i < len(t.rowBounds)-1 && t.rowBounds[i+1].segments[0] != lastSeg {
 			yPos += lineSpacing
 		}
@@ -858,6 +857,13 @@ func rowStartsWithSpentText(bound *rowBoundary) bool {
 	return false
 }
 
+func rowEndSegment(bound *rowBoundary) RichTextSegment {
+	if bound.hiddenEnd != nil {
+		return bound.hiddenEnd
+	}
+	return bound.segments[len(bound.segments)-1]
+}
+
 // rowFirstVisibleSegment returns the first segment that puts content on this row.
 func rowFirstVisibleSegment(bound *rowBoundary) RichTextSegment {
 	for i, seg := range bound.segments {
@@ -1149,7 +1155,7 @@ func (r *textRenderer) Layout(size fyne.Size) {
 		bounds[row].yPos = rowY - (innerPadding - r.obj.inset.Height)
 		bounds[row].height = yPos - rowY
 
-		lastSeg := bound.segments[len(bound.segments)-1]
+		lastSeg := rowEndSegment(&bound)
 		if !lastSeg.Inline() && row < len(bounds)-1 && bounds[row+1].segments[0] != lastSeg { // ignore wrapped lines etc
 			yPos += lineSpacing
 		}
@@ -1277,7 +1283,7 @@ func (r *textRenderer) calculateMin(bounds []rowBoundary, wrap fyne.TextWrap, ob
 		rowHeight = 0
 		rowWidth = 0
 
-		lastSeg := bound.segments[len(bound.segments)-1]
+		lastSeg := rowEndSegment(&bound)
 		if !lastSeg.Inline() && row < len(bounds)-1 && bounds[row+1].segments[0] != lastSeg { // ignore wrapped lines etc
 			height += lineSpacing
 		}
@@ -1559,20 +1565,18 @@ func concealed(seg RichTextSegment) bool {
 }
 
 func ellipsisPriorBound(bounds []rowBoundary, trunc fyne.TextTruncation, width float32, charWidth float32, measurer func([]rune) fyne.Size) []rowBoundary {
-	if trunc != fyne.TextTruncateEllipsis || len(bounds) == 0 {
+	if len(bounds) == 0 {
 		return bounds
 	}
-
-	prior := bounds[len(bounds)-1]
-	seg, ok := prior.segments[0].(*TextSegment)
-	if !ok {
-		fyne.LogError(fmt.Sprintf("unexpected rich text segment: %#v", prior.segments[0]), nil)
+	bounds[len(bounds)-1].truncated = true
+	if trunc != fyne.TextTruncateEllipsis {
 		return bounds
 	}
 
-	ellipsisSize := fyne.MeasureText(ellipsisChar, seg.size(), seg.Style.TextStyle)
+	prior := bounds[len(bounds)-1]
+	ellipsisSize := measurer([]rune(ellipsisChar))
 
-	fitCount := howManyRunesFit([]rune(seg.Text)[prior.segBegin:prior.segEnd], width-ellipsisSize.Width, charWidth, measurer)
+	fitCount := howManyRunesFit([]rune(prior.segments[0].Textual())[prior.segBegin:prior.segEnd], width-ellipsisSize.Width, charWidth, measurer)
 	prior.segEnd = prior.segBegin + fitCount
 
 	prior.ellipsis = true
@@ -1580,6 +1584,13 @@ func ellipsisPriorBound(bounds []rowBoundary, trunc fyne.TextTruncation, width f
 	return bounds
 }
 
+func priorWidth(bounds []rowBoundary, firstWidth, maxWidth float32) float32 {
+	if len(bounds) == 1 {
+		return firstWidth
+	}
+	return maxWidth
+}
+
 // findSpaceIndex accepts a slice of runes and a start position index
 // findSpaceIndex returns the index of the last space in the text, or -1 if there are no spaces
 func findSpaceIndex(text []rune, curIndex int) int {
@@ -1623,12 +1634,13 @@ func lineBounds(t *RichText, seg RichTextSegment, firstWidth float32, maxSize fy
 	case fyne.TextWrapWord:
 		return wrapWordLines(seg, trunc, measureWidth, maxSize, measurer, lines)
 	default:
-		return truncateLines(t, seg, trunc, measureWidth, measurer, lines)
+		return truncateLines(t, seg, trunc, measureWidth, maxSize.Width, measurer, lines)
 	}
 }
 
 func wrapBreakLines(seg RichTextSegment, trunc fyne.TextTruncation, measureWidth float32, maxSize fyne.Size, measurer func([]rune) fyne.Size, lines []rowBoundary) ([]rowBoundary, float32) {
 	text := []rune(seg.Textual())
+	firstWidth := measureWidth
 	charSize := measurer([]rune("z"))
 	charWidth := charSize.Width
 	lineHeight := charSize.Height
@@ -1646,7 +1658,7 @@ func wrapBreakLines(seg RichTextSegment, trunc fyne.TextTruncation, measureWidth
 		}
 		for low < high {
 			if yPos+lineHeight > maxSize.Height && trunc != fyne.TextTruncateOff {
-				return ellipsisPriorBound(bounds, trunc, measureWidth, charWidth, measurer), yPos
+				return ellipsisPriorBound(bounds, trunc, priorWidth(bounds, firstWidth, maxSize.Width), charWidth, measurer), yPos
 			}
 
 			fitCount := howManyRunesFit(text[low:high], measureWidth, charWidth, measurer)
@@ -1673,6 +1685,7 @@ func wrapBreakLines(seg RichTextSegment, trunc fyne.TextTruncation, measureWidth
 
 func wrapWordLines(seg RichTextSegment, trunc fyne.TextTruncation, measureWidth float32, maxSize fyne.Size, measurer func([]rune) fyne.Size, lines []rowBoundary) ([]rowBoundary, float32) {
 	text := []rune(seg.Textual())
+	firstWidth := measureWidth
 	charSize := measurer([]rune("z"))
 	charWidth := charSize.Width
 	lineHeight := charSize.Height
@@ -1690,7 +1703,7 @@ func wrapWordLines(seg RichTextSegment, trunc fyne.TextTruncation, measureWidth
 		}
 		for low < high {
 			if yPos+lineHeight > maxSize.Height && trunc != fyne.TextTruncateOff {
-				return ellipsisPriorBound(bounds, trunc, measureWidth, charWidth, measurer), yPos
+				return ellipsisPriorBound(bounds, trunc, priorWidth(bounds, firstWidth, maxSize.Width), charWidth, measurer), yPos
 			}
 
 			sub := text[low:high]
@@ -1756,14 +1769,17 @@ func wrapWordLines(seg RichTextSegment, trunc fyne.TextTruncation, measureWidth
 	return bounds, yPos
 }
 
-func truncateLines(t *RichText, seg RichTextSegment, trunc fyne.TextTruncation, measureWidth float32, measurer func([]rune) fyne.Size, lines []rowBoundary) ([]rowBoundary, float32) {
+func truncateLines(t *RichText, seg RichTextSegment, trunc fyne.TextTruncation, measureWidth, maxWidth float32, measurer func([]rune) fyne.Size, lines []rowBoundary) ([]rowBoundary, float32) {
 	text := []rune(seg.Textual())
 	yPos := float32(0)
 	var bounds []rowBoundary
 	charSize := measurer([]rune("z")) //revive:disable-line:add-constant -- TODO: clarify whether we want to define a common letter constant for approximate character sizes
 	charWidth := charSize.Width
 	reuse := 0
-	for _, l := range lines {
+	for i, l := range lines {
+		if i > 0 { // only the first line shares a row with content before it
+			measureWidth = maxWidth
+		}
 		low := l.segBegin
 		high := l.segEnd
 		if low == high {
@@ -1788,14 +1804,16 @@ func truncateLines(t *RichText, seg RichTextSegment, trunc fyne.TextTruncation,
 				}
 				textObj.TextSize = theme.SizeForWidget(sizeName, t)
 			}
-			end, full := truncateLimit(string(txt), textObj, int(measureWidth), []rune{'…'})
+			end, full := 0, false
+			if measureWidth > 0 { // content earlier on this row may have filled it
+				end, full = truncateLimit(string(txt), textObj, int(measureWidth), []rune{'…'})
+			}
 			high = low + end
-			bounds = append(bounds, rowBoundary{segments: []RichTextSegment{seg}, firstSegmentReuse: reuse, segBegin: low, segEnd: high, ellipsis: !full})
+			bounds = append(bounds, rowBoundary{segments: []RichTextSegment{seg}, firstSegmentReuse: reuse, segBegin: low, segEnd: high, ellipsis: !full, truncated: !full})
 			reuse++
 		case fyne.TextTruncateClip:
 			fitCount := howManyRunesFit(text[low:high], measureWidth, charWidth, measurer)
-			high = low + fitCount
-			bounds = append(bounds, rowBoundary{segments: []RichTextSegment{seg}, firstSegmentReuse: reuse, segBegin: low, segEnd: high, ellipsis: false})
+			bounds = append(bounds, rowBoundary{segments: []RichTextSegment{seg}, firstSegmentReuse: reuse, segBegin: low, segEnd: low + fitCount, ellipsis: false, truncated: low+fitCount < high})
 			reuse++
 		case fyne.TextTruncateOff:
 			// don’t do anything
@@ -1926,6 +1944,11 @@ type rowBoundary struct {
 	ellipsis bool
 	indent   float32
 
+	// truncated is set when truncation hid text that follows this row in its segment.
+	truncated bool
+	// hiddenEnd is the last segment that truncation hid from the end of this row, if any.
+	hiddenEnd RichTextSegment
+
 	// panel is set when this row is part of a block that draws its content on a
 	// panel, such as a code block.
 	panel panelSegment
diff --git a/widget/richtext_rowbounds.go b/widget/richtext_rowbounds.go
index 80c24c8..3c7bad0 100644
--- a/widget/richtext_rowbounds.go
+++ b/widget/richtext_rowbounds.go
@@ -21,11 +21,16 @@ type rowBoundsBuilder struct {
 	wrapWidth float32 // the width that is left on the row being built
 
 	rowOpen         bool    // whether the last of bounds can take more inline content
+	rowCut          bool    // whether truncation hid the end of the open row, so more inline content is hidden too
+	rowPaid         bool    // whether the height of the open row was taken from fitSize already
 	rowDepth        int     // the nesting depth of the segment that started the open row
 	rowIndent       float32 // how far rows that continue this one are indented, -1 until known
 	rowMarkerIndent float32 // the width of a list bullet that introduces this row
 
 	docOffset int // rune offset of the current segment within the whole text
+
+	truncating bool // whether rows are truncated to the width, rather than wrapped
+	full       bool // whether truncation ran out of height, so no more content is shown
 }
 
 func newRowBoundsBuilder(t *RichText) *rowBoundsBuilder {
@@ -38,10 +43,12 @@ func newRowBoundsBuilder(t *RichText) *rowBoundsBuilder {
 	}
 	fitSize.Height -= (innerPadding + t.inset.Height) * 2
 	maxWidth := t.Size().Width - 2*innerPadding + 2*t.inset.Width
+	truncating := t.Wrapping == fyne.TextWrap(fyne.TextTruncateClip) ||
+		t.Wrapping == fyne.TextWrapOff && t.Truncation != fyne.TextTruncateOff
 
 	return &rowBoundsBuilder{
 		text: t, theme: th, innerPadding: innerPadding, fitSize: fitSize,
-		maxWidth: maxWidth, wrapWidth: maxWidth, rowIndent: -1,
+		maxWidth: maxWidth, wrapWidth: maxWidth, rowIndent: -1, truncating: truncating,
 	}
 }
 
@@ -65,6 +72,8 @@ func (b *rowBoundsBuilder) startRow(depth int) {
 	b.rowDepth = depth
 	b.rowIndent = -1
 	b.rowMarkerIndent = 0
+	b.rowCut = false
+	b.rowPaid = false
 }
 
 // closeRow ends the row being built so that the next segment starts a new one.
@@ -118,6 +127,14 @@ func (b *rowBoundsBuilder) endsAfterBreak(first int, segs []RichTextSegment) boo
 // an image or a list bullet.
 func (b *rowBoundsBuilder) appendObject(seg RichTextSegment, depth int) {
 	segLen := utf8.RuneCountInString(seg.Textual())
+	if b.full || b.rowOpen && b.rowCut && seg.Inline() { // truncated away
+		if !b.full {
+			b.bounds[len(b.bounds)-1].hiddenEnd = seg
+		}
+		b.docOffset += segLen
+		return
+	}
+
 	if b.rowOpen {
 		row := &b.bounds[len(b.bounds)-1]
 		row.segments = append(row.segments, seg)
@@ -148,52 +165,103 @@ func (b *rowBoundsBuilder) appendObject(seg RichTextSegment, depth int) {
 // appendText lays out a text or hyperlink segment, wrapping it over as many
 // rows as it needs.
 func (b *rowBoundsBuilder) appendText(seg RichTextSegment, depth int) {
+	runes := []rune(seg.Textual())
+	if b.full {
+		b.docOffset += len(runes)
+		return
+	}
+
 	style, size, leftPad := b.textAttributes(seg)
-	rows, height := lineBounds(b.text, seg, b.wrapWidth-leftPad, fyne.NewSize(b.maxWidth, b.fitSize.Height),
-		func(text []rune) fyne.Size {
-			return fyne.MeasureText(string(text), size, style)
-		})
+	measurer := func(text []rune) fyne.Size {
+		return fyne.MeasureText(string(text), size, style)
+	}
+
+	// the first line of this text runs on along the open row, which may have paid for its height already
+	shared := float32(0)
+	if b.rowOpen && b.rowPaid && len(runes) > 0 && runes[0] != '\n' {
+		shared = measurer([]rune(averageChar)).Height
+	}
+	rows, height := lineBounds(b.text, seg, b.wrapWidth-leftPad, fyne.NewSize(b.maxWidth, b.fitSize.Height+shared), measurer)
 	for i := range rows {
 		rows[i].docBegin = b.docOffset + rows[i].segBegin
 		rows[i].docEnd = b.docOffset + rows[i].segEnd
 	}
+	b.fitSize.Height -= max(height-shared, 0)
+	b.docOffset += len(runes)
+
+	if len(rows) == 0 || !b.truncating && rows[len(rows)-1].truncated {
+		b.full = true // there was not enough height left to show all of this text
+	}
+	if len(rows) == 0 {
+		if b.rowOpen && b.text.Truncation == fyne.TextTruncateEllipsis {
+			b.endRowWithEllipsis()
+		}
+		return
+	}
 
 	if b.rowOpen {
-		b.continueRow(seg, rows, depth, height)
+		b.continueRow(seg, rows, depth)
 	} else {
 		b.bounds = append(b.bounds, rows...)
-		b.fitSize.Height -= height
 		b.rowOpen = true
 		b.startRow(depth)
 	}
+	b.updateRowState(runes, rows, height)
 
-	if seg.Inline() {
-		b.advanceRow(seg, rows, style, size)
-	} else {
+	if !seg.Inline() {
 		b.closeRow(depth)
+	} else if !b.rowCut {
+		b.advanceRow(seg, rows, style, size)
 	}
-	b.docOffset += utf8.RuneCountInString(seg.Textual())
 }
 
 // continueRow adds the first of the new rows to the row that is already open,
 // as the segment runs on from the content that is there, then appends the rest.
-func (b *rowBoundsBuilder) continueRow(seg RichTextSegment, rows []rowBoundary, depth int, height float32) {
-	if len(rows) == 0 {
-		return
+func (b *rowBoundsBuilder) continueRow(seg RichTextSegment, rows []rowBoundary, depth int) {
+	first := rows[0]
+	switch {
+	case b.rowCut:
+		// the end of the open row is hidden, so this text only shows from its next line
+		b.bounds[len(b.bounds)-1].hiddenEnd = seg
+	case first.truncated && first.segEnd == first.segBegin:
+		// none of this text fits, so the open row ends with what it has already
+		if first.ellipsis {
+			b.endRowWithEllipsis()
+		}
+		b.rowCut = true
+		b.bounds[len(b.bounds)-1].hiddenEnd = seg
+	default:
+		// this row now runs on into another segment, so segEnd moves to
+		// index the new last segment rather than the previous one
+		row := &b.bounds[len(b.bounds)-1]
+		row.segEnd = first.segEnd
+		row.docEnd = first.docEnd
+		row.ellipsis = first.ellipsis
+		row.truncated = first.truncated
+		row.segments = append(row.segments, seg)
 	}
 
-	// this row now runs on into another segment, so segEnd moves to
-	// index the new last segment rather than the previous one
-	row := &b.bounds[len(b.bounds)-1]
-	row.segEnd = rows[0].segEnd
-	row.docEnd = b.docOffset + rows[0].segEnd
-	row.segments = append(row.segments, seg)
-
 	if depth > b.rowDepth || b.rowMarkerIndent > 0 {
 		b.indentContinuation(seg, rows[1:])
 	}
 	b.bounds = append(b.bounds, rows[1:]...)
-	b.fitSize.Height -= height
+}
+
+// updateRowState records whether the open row was truncated and whether its height
+// is paid for, now that the given rows of this text were added.
+func (b *rowBoundsBuilder) updateRowState(runes []rune, rows []rowBoundary, height float32) {
+	last := rows[len(rows)-1]
+	if len(rows) > 1 { // the open row is the last of these rows, not the one that they continued
+		b.rowCut = false
+		b.rowPaid = false
+	}
+
+	if b.truncating {
+		b.rowCut = b.rowCut || last.truncated
+	}
+	if height > 0 && (len(runes) == 0 || runes[len(runes)-1] != '\n') {
+		b.rowPaid = true
+	}
 }
 
 // indentContinuation lines the rows that a wrapped segment ran on to up with the
@@ -243,6 +311,48 @@ func (b *rowBoundsBuilder) advanceRow(seg RichTextSegment, rows []rowBoundary, s
 	}
 }
 
+// endRowWithEllipsis ends the open row with an ellipsis after the text on it,
+// shortening that text if there is not enough room left for the ellipsis.
+func (b *rowBoundsBuilder) endRowWithEllipsis() {
+	row := &b.bounds[len(b.bounds)-1]
+	space := b.wrapWidth
+	b.rowCut = true
+	for {
+		last := len(row.segments) - 1
+		if !isTextSegment(row.segments[last]) {
+			return // the ellipsis is drawn at the end of text, so there is nowhere to put it
+		}
+
+		style, size, _ := b.textAttributes(row.segments[last])
+		measurer := func(text []rune) fyne.Size {
+			return fyne.MeasureText(string(text), size, style)
+		}
+		runes := rowSegmentRunes(row, last)
+		width := measurer(runes).Width
+		fit := howManyRunesFit(runes, width+space-measurer([]rune(ellipsisChar)).Width, measurer([]rune(averageChar)).Width, measurer)
+		if fit > 0 || last == 0 || !isTextSegment(row.segments[last-1]) {
+			row.segEnd -= len(runes) - fit
+			row.docEnd -= len(runes) - fit
+			row.ellipsis = true
+			return
+		}
+
+		// none of this text fits, so the ellipsis goes on the text before it instead
+		space += width
+		row.docEnd -= len(runes)
+		row.segments = row.segments[:last]
+		row.segEnd = utf8.RuneCountInString(row.segments[last-1].Textual()) // which was shown in full
+	}
+}
+
+func isTextSegment(seg RichTextSegment) bool {
+	switch seg.(type) {
+	case *TextSegment, *HyperlinkSegment:
+		return true
+	}
+	return false
+}
+
 // textAttributes returns the style and size that a text or hyperlink segment is
 // measured with, along with the padding that quoting it adds to its left.
 func (b *rowBoundsBuilder) textAttributes(seg RichTextSegment) (style fyne.TextStyle, size, leftPad float32) {
```
