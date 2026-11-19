package widget

import (
	"fmt"
	"strings"
	"testing"

	"fyne.io/fyne/v2"
	"fyne.io/fyne/v2/canvas"
	"fyne.io/fyne/v2/internal/cache"
	"fyne.io/fyne/v2/theme"
	"github.com/stretchr/testify/assert"
)

// hiddenRowTexts returns the text shown on each row, including any ellipsis.
func hiddenRowTexts(rich *RichText) []string {
	rows := make([]string, len(rich.rowBounds))
	for i := range rich.rowBounds {
		bound := &rich.rowBounds[i]
		for j := range bound.segments {
			rows[i] += string(rowSegmentRunes(bound, j))
		}
		if bound.ellipsis {
			rows[i] += ellipsisChar
		}
	}
	return rows
}

func TestText_Truncate_InlineObjectAfterCut(t *testing.T) {
	for name, tt := range map[string]struct {
		trunc fyne.TextTruncation
		want  []string
	}{
		"Clip":     {fyne.TextTruncateClip, []string{"Long text th", "next line"}},
		"Ellipsis": {fyne.TextTruncateEllipsis, []string{"Long text t…", "next line"}},
	} {
		t.Run(name, func(t *testing.T) {
			text := NewRichText(
				&TextSegment{Text: "Long text that will be cut", Style: RichTextStyleInline},
				&CheckBoxSegment{Text: "box"},
				&TextSegment{Text: " tail", Style: RichTextStyleInline},
				&TextSegment{Text: "\nnext line", Style: RichTextStyleInline},
			)
			text.Truncation = tt.trunc
			text.Resize(fyne.NewSize(99, 1000))

			assert.Equal(t, tt.want, hiddenRowTexts(text))
		})
	}
}

func TestText_Truncate_NarrowSegments(t *testing.T) {
	for name, tt := range map[string]struct {
		trunc fyne.TextTruncation
		want  []string
	}{
		"Clip":     {fyne.TextTruncateClip, []string{"Nor", "seco"}},
		"Ellipsis": {fyne.TextTruncateEllipsis, []string{"No…", "se…"}},
	} {
		t.Run(name, func(t *testing.T) {
			text := NewRichText(
				&TextSegment{Text: "Normal ", Style: RichTextStyleInline},
				&TextSegment{Text: "Bold", Style: RichTextStyleStrong},
				&TextSegment{Text: " and more\nsecond line of text", Style: RichTextStyleInline},
			)
			text.Truncation = tt.trunc
			text.Resize(fyne.NewSize(48, 1000))

			assert.Equal(t, tt.want, hiddenRowTexts(text))
		})
	}
}

func TestText_Truncate_EllipsisAfterShortSegment(t *testing.T) {
	for name, tt := range map[string]struct {
		width float32
		want  []string
	}{
		"Narrow": {36, []string{"a…"}},
		"Wider":  {45, []string{"ab…"}},
	} {
		t.Run(name, func(t *testing.T) {
			text := NewRichText(
				&TextSegment{Text: "ab", Style: RichTextStyleInline},
				&TextSegment{Text: "c", Style: RichTextStyleStrong},
				&TextSegment{Text: "defghijkl", Style: RichTextStyleInline},
			)
			text.Truncation = fyne.TextTruncateEllipsis
			text.Resize(fyne.NewSize(tt.width, 1000))

			assert.Equal(t, tt.want, hiddenRowTexts(text))
		})
	}
}

func TestText_WrapTruncate_ListRows(t *testing.T) {
	md := "**Bold** `code` *it* [link](https://fyne.io/) tail text here\n\n- item one **bold** more words\n- item two\n\nlast para"
	for name, tt := range map[string]struct {
		wrap  fyne.TextWrap
		trunc fyne.TextTruncation
		want  []string
	}{
		"BreakClip":     {fyne.TextWrapBreak, fyne.TextTruncateClip, []string{"Bold cod", "e it link ta", "il text her", "e", "item on", "e bold m", "ore word", "s", "item tw"}},
		"BreakEllipsis": {fyne.TextWrapBreak, fyne.TextTruncateEllipsis, []string{"Bold cod", "e it link ta", "il text her", "e", "item on", "e bold m", "ore word", "s", "item t…"}},
		"WordClip":      {fyne.TextWrapWord, fyne.TextTruncateClip, []string{"Bold ", "code it ", "link tail", "text here", "item", "one bold ", "more", "words", "item"}},
		"WordEllipsis":  {fyne.TextWrapWord, fyne.TextTruncateEllipsis, []string{"Bold ", "code it ", "link tail", "text here", "item", "one bold ", "more", "words", "item…"}},
	} {
		t.Run(name, func(t *testing.T) {
			text := NewRichTextFromMarkdown(md)
			text.Wrapping = tt.wrap
			text.Truncation = tt.trunc
			text.Resize(fyne.NewSize(81, 200))

			// the rows that do not fit in the height are left out
			assert.Equal(t, tt.want, hiddenRowTexts(text))
		})
	}
}

func TestText_Truncate_RendererParagraphSpacing(t *testing.T) {
	content := func() *RichText {
		return NewRichText(
			&TextSegment{Text: "Normal ", Style: RichTextStyleInline},
			&TextSegment{Text: "Wide", Style: RichTextStyleStrong},
			&TextSegment{Text: "x", Style: RichTextStyleInline},
			&TextSegment{Text: "Second paragraph here", Style: RichTextStyleParagraph},
			&TextSegment{Text: "Third", Style: RichTextStyleInline},
		)
	}
	lastY := func(rich *RichText) float32 {
		objects := cache.Renderer(rich).Objects()
		for i := len(objects) - 1; i >= 0; i-- {
			if text, ok := objects[i].(*canvas.Text); ok && text.Visible() && text.Text == "Third" {
				return text.Position().Y
			}
		}
		return -1
	}
	full := content()
	full.Resize(fyne.NewSize(1000, 1000))
	want := lastY(full)
	assert.Positive(t, want)

	for _, trunc := range []fyne.TextTruncation{fyne.TextTruncateClip, fyne.TextTruncateEllipsis} {
		text := content()
		text.Truncation = trunc
		text.Resize(fyne.NewSize(75, 1000))

		// the paragraph after a truncated row should not move up
		assert.Equal(t, want, lastY(text), "truncation %d", trunc)
	}
}

// hiddenDemoMarkdown is the demo application's rich text block that the report switches between truncation modes.
const hiddenDemoMarkdown = "# RichText Heading\n\n## A SubHeading\n\n---\n\n* Item1 in _three_ segments\n* Item2\n* Item3\n\n" +
	"Normal **Bold** *Italic* [Link](https://fyne.io/) and some `Code`.\n" +
	"This styled row should also wrap as expected, but only *when required*.\n\n" +
	"> An interesting quote here, most likely sharing some very interesting wisdom."

// hiddenShownTexts returns the visible text drawn for rich, in drawing order, leaving out list markers.
func hiddenShownTexts(rich *RichText) []string {
	var shown []string
	var walk func(fyne.CanvasObject)
	walk = func(o fyne.CanvasObject) {
		switch v := o.(type) {
		case *canvas.Text:
			if v.Visible() && v.Text != "" && !hiddenIsMarker(v.Text) {
				shown = append(shown, v.Text)
			}
		case *fyne.Container:
			for _, child := range v.Objects {
				walk(child)
			}
		case fyne.Widget:
			for _, child := range cache.Renderer(v).Objects() {
				walk(child)
			}
		}
	}
	for _, o := range cache.Renderer(rich).Objects() {
		walk(o)
	}
	return shown
}

func hiddenIsMarker(text string) bool {
	text = strings.TrimSpace(text)
	return text == "•" || strings.HasSuffix(text, ".") && strings.Trim(text, "0123456789.") == ""
}

// hiddenTextsUpToCut reports whether cut is full up to some row, with only its last row
// shortened, and that row ending in an ellipsis only when ellipsis is true.
func hiddenTextsUpToCut(full, cut []string, ellipsis bool) bool {
	if len(cut) == 0 {
		return true
	}
	if len(cut) > len(full) {
		return false
	}
	for i := 0; i < len(cut)-1; i++ {
		if cut[i] != full[i] {
			return false
		}
	}
	last, whole := cut[len(cut)-1], full[len(cut)-1]
	if strings.HasSuffix(last, "…") {
		if !ellipsis {
			return false
		}
		last = strings.TrimRight(strings.TrimSuffix(last, "…"), " ")
	}
	return strings.HasPrefix(whole, last)
}

// hiddenDemoSizes are sizes at which at least the first row of the demo block fits.
var hiddenDemoSizes = []fyne.Size{}

func init() {
	for _, w := range []float32{40, 52, 64, 160, 400} {
		for _, h := range []float32{52, 116, 212, 340} {
			hiddenDemoSizes = append(hiddenDemoSizes, fyne.NewSize(w, h))
		}
	}
}

// hiddenDemoSequence lays the demo block out at size with truncation off, then switches it
// through the report's modes, calling check with the rows drawn untruncated and after each switch.
func hiddenDemoSequence(wrap fyne.TextWrap, size fyne.Size, check func(trunc fyne.TextTruncation, full, cut []string)) {
	text := NewRichTextFromMarkdown(hiddenDemoMarkdown)
	text.Wrapping = wrap
	text.Resize(size)
	full := hiddenShownTexts(text)
	for _, trunc := range []fyne.TextTruncation{fyne.TextTruncateClip, fyne.TextTruncateEllipsis, fyne.TextTruncateClip} {
		text.Truncation = trunc
		text.Refresh()
		check(trunc, full, hiddenShownTexts(text))
	}
}

func TestText_Truncate_ShowsTextUpToTheCut(t *testing.T) {
	for _, wrap := range []fyne.TextWrap{fyne.TextWrapBreak, fyne.TextWrapWord} {
		for _, size := range hiddenDemoSizes {
			hiddenDemoSequence(wrap, size, func(trunc fyne.TextTruncation, full, cut []string) {
				// the text shown is the start of the block, cut at one place
				assert.True(t, hiddenTextsUpToCut(full, cut, trunc == fyne.TextTruncateEllipsis),
					"wrap %d truncation %d size %v shows %q, not the start of %q", wrap, trunc, size, cut, full)
			})
		}
	}
}

func TestText_Truncate_ClipDrawsNoEllipsis(t *testing.T) {
	for _, wrap := range []fyne.TextWrap{fyne.TextWrapBreak, fyne.TextWrapWord} {
		for _, size := range hiddenDemoSizes {
			hiddenDemoSequence(wrap, size, func(trunc fyne.TextTruncation, _, cut []string) {
				if trunc != fyne.TextTruncateClip {
					return
				}
				for _, shown := range cut {
					assert.NotContains(t, shown, "…", "wrap %d size %v shows %q", wrap, size, cut)
				}
			})
		}
	}

	// whatever the text, clip draws no ellipsis
	for _, c := range hiddenTruncationCorpus() {
		for _, wrap := range []fyne.TextWrap{fyne.TextWrapBreak, fyne.TextWrapWord} {
			for _, w := range []float32{60, 120, 206, 400} {
				for h := float32(40); h <= 200; h += 6 {
					text := c.make()
					text.Wrapping = wrap
					var rows []hiddenRow
					err := hiddenNoPanic(func() {
						text.Resize(fyne.NewSize(w, h))
						text.Truncation = fyne.TextTruncateEllipsis
						text.Refresh()
						text.Truncation = fyne.TextTruncateClip
						text.Refresh()
						rows = hiddenShownRows(text)
					})
					if err != nil {
						t.Errorf("%s wrap %d size %vx%v: %v", c.name, wrap, w, h, err)
						continue
					}
					for _, r := range rows {
						assert.NotContains(t, r.text, "…", "%s wrap %d size %vx%v", c.name, wrap, w, h)
					}
				}
			}
		}
	}
}

type hiddenRow struct {
	text string
	y, h float32
}

// hiddenShownRows returns the visible, non-empty text drawn for rich with its position within rich.
func hiddenShownRows(rich *RichText) []hiddenRow {
	var rows []hiddenRow
	var walk func(fyne.CanvasObject, fyne.Position)
	walk = func(o fyne.CanvasObject, base fyne.Position) {
		pos := base.Add(o.Position())
		switch v := o.(type) {
		case *canvas.Text:
			if v.Visible() && v.Text != "" {
				rows = append(rows, hiddenRow{v.Text, pos.Y, v.Size().Height})
			}
		case *fyne.Container:
			for _, child := range v.Objects {
				walk(child, pos)
			}
		case fyne.Widget:
			for _, child := range cache.Renderer(v).Objects() {
				walk(child, pos)
			}
		}
	}
	for _, o := range cache.Renderer(rich).Objects() {
		walk(o, fyne.NewPos(0, 0))
	}
	return rows
}

func hiddenNoPanic(f func()) (err error) {
	defer func() {
		if r := recover(); r != nil {
			err = fmt.Errorf("panic: %v", r)
		}
	}()
	f()
	return nil
}

type hiddenContent struct {
	name string
	make func() *RichText
}

// hiddenTruncationCorpus holds rich text beyond the report's block: lists, links, quotes and code,
// segments whose text ends in a line break, an empty styled segment, objects mid-row and after text.
func hiddenTruncationCorpus() []hiddenContent {
	segs := func(list ...func() RichTextSegment) func() *RichText {
		return func() *RichText {
			var made []RichTextSegment
			for _, s := range list {
				made = append(made, s())
			}
			return NewRichText(made...)
		}
	}
	text := func(content string, style RichTextStyle) func() RichTextSegment {
		return func() RichTextSegment { return &TextSegment{Text: content, Style: style} }
	}
	return []hiddenContent{
		{"demo", func() *RichText { return NewRichTextFromMarkdown(hiddenDemoMarkdown) }},
		{"list-markdown", func() *RichText {
			return NewRichTextFromMarkdown("**Bold** `code` *it* [link](https://fyne.io/) tail text here\n\n- item one **bold** more words\n- item two\n\nlast para")
		}},
		{"quote-break-inline", segs(func() RichTextSegment {
			return &ParagraphSegment{Texts: []RichTextSegment{&TextSegment{Text: "MMMM\n", Style: RichTextStyleBlockquote}}}
		}, text("x next", RichTextStyleInline))},
		{"link-break-codeblock", segs(func() RichTextSegment { return &HyperlinkSegment{Text: "x next\ntail\n"} },
			text("will\na a", RichTextStyleCodeBlock))},
		{"inline-break-inline", segs(text("first line\n", RichTextStyleInline), text("x next", RichTextStyleInline))},
		{"strong-break-emphasis", segs(text("Bold words\n", RichTextStyleStrong), text("x next more", RichTextStyleEmphasis))},
		{"code-break-inline", segs(text("code\n", RichTextStyleCodeInline), text("x next", RichTextStyleInline))},
		{"empty-strong-inline", segs(text("", RichTextStyleStrong), text("next cut", RichTextStyleInline))},
		{"text-separator", segs(text("W ab", RichTextStyleInline), func() RichTextSegment { return &SeparatorSegment{} })},
		{"heading-separator", segs(text("that", RichTextStyleHeading), func() RichTextSegment { return &SeparatorSegment{} })},
		{"text-check-text", segs(text("Long text that will be cut", RichTextStyleInline),
			func() RichTextSegment { return &CheckBoxSegment{Text: "box"} }, text(" tail\nnext line", RichTextStyleInline))},
		{"list-then-text", func() *RichText {
			return NewRichTextFromMarkdown("- item one\n- item two\n\nafter the list\nand more")
		}},
	}
}

func TestText_Truncate_ShorterThanALine(t *testing.T) {
	for _, c := range hiddenTruncationCorpus() {
		for _, wrap := range []fyne.TextWrap{fyne.TextWrapBreak, fyne.TextWrapWord} {
			for _, w := range []float32{60, 208, 400} {
				for _, h := range []float32{4, 12, 20, 28, 36} {
					text := c.make()
					text.Wrapping = wrap
					// a block too short for one line of its text still lays out in every mode
					err := hiddenNoPanic(func() {
						text.Resize(fyne.NewSize(w, h))
						hiddenShownRows(text)
						for _, trunc := range []fyne.TextTruncation{fyne.TextTruncateClip, fyne.TextTruncateEllipsis, fyne.TextTruncateClip} {
							text.Truncation = trunc
							text.Refresh()
							hiddenShownRows(text)
						}
					})
					assert.NoError(t, err, "%s wrap %d size %vx%v", c.name, wrap, w, h)
				}
			}
		}
	}
}

func TestText_Truncate_RowsAfterBreakFit(t *testing.T) {
	before := []func() RichTextSegment{
		func() RichTextSegment {
			return &ParagraphSegment{Texts: []RichTextSegment{&TextSegment{Text: "MMMM\n", Style: RichTextStyleBlockquote}}}
		},
		func() RichTextSegment { return &TextSegment{Text: "first line\n", Style: RichTextStyleInline} },
		func() RichTextSegment { return &TextSegment{Text: "Bold words\n", Style: RichTextStyleStrong} },
		func() RichTextSegment { return &HyperlinkSegment{Text: "x next\ntail\n"} },
	}
	after := []func() RichTextSegment{
		func() RichTextSegment { return &TextSegment{Text: "QZ next", Style: RichTextStyleInline} },
		func() RichTextSegment { return &TextSegment{Text: "QZ head", Style: RichTextStyleHeading} },
	}
	for _, first := range before {
		for _, then := range after {
			for _, wrap := range []fyne.TextWrap{fyne.TextWrapBreak, fyne.TextWrapWord} {
				for _, trunc := range []fyne.TextTruncation{fyne.TextTruncateClip, fyne.TextTruncateEllipsis} {
					for h := float32(40); h <= 130; h += 3 {
						text := NewRichText(first(), then())
						text.Wrapping = wrap
						var rows []hiddenRow
						if err := hiddenNoPanic(func() {
							text.Resize(fyne.NewSize(206, h))
							text.Truncation = trunc
							text.Refresh()
							rows = hiddenShownRows(text)
						}); err != nil {
							t.Errorf("wrap %d truncation %d height %v: %v", wrap, trunc, h, err)
							continue
						}
						// the text after the line break is drawn only where a whole row of it fits
						bottom := h - text.Theme().Size(theme.SizeNameInnerPadding)
						started := false
						for _, r := range rows {
							started = started || strings.Contains(r.text, "QZ")
							if started {
								assert.LessOrEqual(t, r.y+r.h, bottom+0.5, "wrap %d truncation %d height %v row %q", wrap, trunc, h, r.text)
							}
						}
					}
				}
			}
		}
	}
}
