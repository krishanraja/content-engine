# The News Bill: the look beside v5

Ruling (Krish, 2026-12-25): "The rest you can upgrade". He approved the News Bill from rendered pictures for
carousels, covers, thumbnails, captions and the weekly email preview.

It is **opt-in**. `config/look.json` keeps `default: "v5"` and holds no date that flips it. The approved pictures
fail this repository's own gates as drawn (the 160 px thumbnail gate, the carousel layout check, the safe areas),
so the look is recomposed inside the same grammar until every gate passes, and Krish sees the recomposed renders
before any default changes. Nothing here loosens a gate.

## The look in one paragraph

Anton capitals set to the full measure, each line scaled until its ink fills the width, like a newspaper bill.
Epunda Slab for every other line, upright, with emphasis by weight (850) and never by a slant or a colour. Flat
series colour or cream or ink as the ground. Evidence is a solid block behind the words. Data is solid blocks: one
block is one real unit. The v5 colour tokens, marks and closes are unchanged (`config/brand-palette.json`).

Never in this look: small letter-spaced capital labels over a headline, a slanted or recoloured half of a
headline, a coloured strip down the side of a callout, a tilted receipt, glow, grain, glass, rounded cards.

## The switch

`scripts/look.py` is the one resolver. In order: the look asked for by name (`--look news-bill`, `--look v5`, or
`--legacy`); the look the piece's own receipt or spec already records; a receipt or spec with no look is v5; else
the default in `config/look.json`. Two records of one piece that disagree are refused.

## The faces

- Anton 400, capitals, headlines only: `assets/fonts/makeyourmindup/Anton-Regular.ttf` (`OFL-Anton.txt`).
- Epunda Slab, variable 300 to 900: `assets/fonts/makeyourmindup/EpundaSlab-Variable.ttf`, the full upstream
  google/fonts file (it has the arrow, the pound and euro signs and the accented Latin), SIL OFL 1.1
  (`OFL-Epunda-Slab.txt`). Registered as role `slab` in `config/ve/fonts.json` and as `MYMU Epunda Slab` in the
  renderer (`apps/renderer/src/house/fonts.css`).

The v5 faces stay in the repository for v5 redraws and for the covers with his face, which stay on v5 until he
approves a picture of one. `font-rule.json` therefore still lists both of its entries.

## Covers and thumbnails

`python scripts/covers/make_covers.py <piece> --look news-bill --out <folder>` draws the usual set (YouTube
1280x720, Substack 1200x630, vertical and tall 1080x1920, the carousel's first slide 1080x1350) under the usual
names, with the usual `covers.json`, which now also records `look`. The builder is `scripts/covers/news_bill.py`;
its layouts, stylesheet and fit are in `scripts/covers/templates/news-bill/`. The v5 templates are untouched, and a
v5 set is byte for byte what it was.

What a builder needs to know:

- **The bill.** Each headline line is an HTML block in Anton, scaled until its ink fills the measure
  (`bill-fit.js`). The ink is read from pixels, so a line starts on the margin and ends on it. `data-max` caps a
  capital's height, `data-min` refuses a headline too long for the cover, `data-wrap` breaks one sentence into
  balanced lines. Words and capitals: the piece's own lines, upper-cased by the stylesheet, never retyped.
- **Safe areas.** A bill line reports the box of its own ink, where v5 reports the taller box a browser keeps
  around a line of type. `tests/news_bill_covers_browser_test.py` proves from the drawn pixels that no ink lies
  outside a reported box and no box is larger than its ink. The limits themselves (vertical words y 330 to 1180,
  carousel x 34 to 1046) are `make_covers.safe_area`, unchanged.
- **Substack's 3:2 crop holds in this look.** Every word sits inside x 128 to 1072, and a word outside it holds the
  set. v5 still only measures it (`cover_outputs.SUBSTACK_3X2_HOLDS`).
- **Evidence is the source's own words, set in type.** `cover_facts.source_quote`: `image_led.proof_quote`, else
  the proof's `alt` when it is written `<proof_caption>: <the source's line>`. A page that is only described has no
  evidence or receipt cover in this look, and the next family is picked. `image_led.proof_mark` names the clause
  that takes the solid block; it must be words from the quote.
- **No cover with a face.** The portrait family is never picked in this look and `news_bill.document` refuses it.
- **The mark** is the locked one-line mark exactly as it is, cream and mint, and it always stands on a band of ink
  (`news_bill.wordmark`; the floor's "the wordmark on ink", his words of 24 Nov 2026). It is never recoloured and never
  set on a series colour. Substack covers carry no mark (Krish, 3 Dec 2026).

- **Line breaks are chosen.** `data-wrap` tries every way to break the words and keeps the one whose lines fill the
  measure, fill the height, and break where the sentence does: never after "the", "to" or "No.", never in the middle of
  a second sentence. `data-tall` prefers more, taller lines when a slide has a page to fill.
- **Slab text as a justified column.** `data-flush` sets a block of Epunda Slab so every line, the last included, fills
  the measure, growing a short line by up to 6% and its spaces by up to 0.11 em. Where the words cannot do that it
  sets balanced lines (centred on a slide, from the left on a cover) and never leaves one word on the last line.
- **Quotes are the printer's.** `news_bill.typeset` sets curly quotes and apostrophes at drawing time. The words the
  piece records are not changed.
- **The largest size that passes.** Words under a bill start as large as their box allows; where that is too busy at
  stamp size, `news_bill.leaner` steps them down to the template's own floor and `make_covers.py` keeps the first size
  that passes. A bill never shrinks for this.
- **YouTube's length badge.** In this look nothing may sit right of x 1080 and below y 630, where YouTube prints the
  video's length (`make_covers.safe_area`, on with the crop holds; v5 is as it was).
- **Where the subject sits.** `image_led.positions` gives one format its own `[x, y]` when a crop three times as wide
  as another needs it: `{"carousel": [50, 55]}`.
  **Nothing in the picture is cut through the middle** (the floor's "every element whole"): the wide number strip is more
  than four times as wide as it is tall, so give it a part of the picture that fits whole, a sign's name and not half its
  symbol, and render again, because another crop has another `busy` score.

### How the layouts differ from the pictures he approved, and why

The 160 px gate's `busy` limit is 0.42 and nothing was loosened. As drawn, the approved YouTube number cover measured
0.510, the Substack evidence cover 0.433 and the carousel cover 0.492; the vertical figure put its words outside the
Reels safe box. Redrawn on 26 December with a calm picture (one sign against trees, in place of an aerial view of a
campus), the approved compositions pass:

| Cover | Approved picture | Drawn here | Why |
|---|---|---|---|
| YouTube number | photo band, the figure on one line, caption and mark on the series colour | the same, with the caption and the mark on an ink strip | the ink strip takes the bottom edge out of the `busy` count; the mark stops at x 1060, clear of the length badge |
| Substack number | (not pictured) | the YouTube cover inside x 128 to 1072, no mark | the 3:2 crop; his ruling of 3 Dec 2026 |
| Evidence, both wide covers | cream band with the quote, the bill under it, source and mark at the foot | the same, the source on an ink strip | as above |
| Object, both wide covers | (pictured only with his face, so not approved) | the picture across the top, the headline as a bill under it | one picture and one line |
| Vertical figure | photo on top, words to y 1750 | words inside y 330 to 1180, the date and the mark on an ink band, photo below | the profile grid and Reels chrome cover the rest |
| Vertical and carousel receipt | (pictured only with his face) | the headline, the quote on a cream band, the source, the mark on an ink band, and the photo | the approved evidence cover, set tall |
| Carousel | headline, dek, one-line mark, one object at the foot | the headline, the figure and its caption, the photo, the mark on an ink band at the foot | the same order; a roundup and a how-to put the photo first (`news_bill.photo_first`), because their slides open on a headline at the top and a cover must not |

A cover can still hold on `busy` when its words are long or its photo is busy: the gate is doing its job, and the
receipt says which file failed. **Choose a calm picture**: one subject, dark or plain round its edges. The pictures a
piece supplies also decide `light` on coral and lilac, whose own luminance is under the gate's floor.

## Carousels

`python3 scripts/carousel_make.py <piece> --set piece --deck DECK.json --out <folder> --look news-bill` is still
the one route. In this look `--set piece` is drawn as `piece-nb`, `good-news` as `good-news-nb` and `how-to` as
`how-to-nb`; the deck names that twin set and its `carousel-nb-*` templates. The sets Krish was shown no picture of
(simple advice, explainer, quiz, meme) have no twin and are refused by name in this look. They stay v5.

Where it lives. The templates, their stylesheet and their registry are `docs/ve/cards/library/news-bill/`, a folder
the v5 renderer never reads: `library.json`, `library.html` and `lock.json` are untouched, so the two locked endings
cannot move. `scripts/carousel_format.py` reads that registry with `library.json` as one (no name is shared), the
twins and the look's own rows are in `config/carousel-format.json` (`sets`, `set_slides`, `library_slots`, `looks`)
and `config/asset-routes.json` (`commands.carousel.looks`), and `scripts/library/bill_carousel.py` draws the slides
with the covers' own `bill.css` and `bill-fit.js`. Every template is status `proposed`.

**No carousel ships in this look while the carousel hold in NOW.md stands.** The v5 renderer checks the signed
frames before any carousel; `carousel_make.py` runs the same check (`render.py --check-locks`) before it draws in
this look, and stops at "signed frames" when it fails. `make_piece.py --look news-bill` alone draws the slides for
review and gives them no receipt, and a carousel without a passing receipt cannot be approved.

What the piece supplies, in `cover-facts.json` under `library` (nothing is invented, no template carries a word):

- `order`: the inside templates in order, the set's own list repeated whole.
- `<template id>`: its slots. A template used twice takes a list, one object for each use.
- Evidence (`carousel-nb-document`, `carousel-nb-howto-step`): the piece's checked proof as covers set it
  (`cover_facts.source_quote`, the clause in `image_led.proof_mark`), or the slide's own
  `quote: {"words", "source", "mark"}`. The source must be one of the piece's `sources`.
- Bars (`data: {"rows": [{"n", "label"}], "of", "source"}`): one block is one real unit, 60 blocks at most. The
  source must be one of the piece's sources, and each number must be one the slide's own words state. A number
  with no source is refused, and so is one the words do not say.
- The meter on a why slide (`why: {"n", "of"}`) is which why of the piece's ladder this is. A piece with no ladder
  in its facts gets the slide's place among this carousel's why slides (1 of 2, 2 of 2).
- `mark` on a slide: the words of its support line that take the heavier weight.
- Pictures (`images.<template id>.<slot>.src`): the story's own, never a sample. `cutout: true` is an object cut out on
  nothing (a PNG with a clear ground), which stands on the slide's flat colour in place of a photograph to the edges.
- `logos` on the number slide (one, beside the figure), a why slide (up to four, on an ink band) and a how-to step (up
  to four, beside its `works` label): companies the piece names in `cover.rows`, `cover.strip` or `tools`, each from its
  own logo file, drawn in one ink and sized to cover the same area.

### How the slides differ from the pictures he approved, and why

`config/carousel-layout.json` (his ruling of 15 Nov 2026) is unchanged. As drawn, the approved slides failed it: the
cover was 1.23 times the inside headlines where 1.3 is asked and differed from them in 0 of 3 ways, type sat in a 60 px
margin, body ink was 29 px, lines were set off centre, and the document slide had no picture. What moved:

| Slide | Approved picture | Drawn here | Why |
|---|---|---|---|
| Every slide | a 60 px margin | one margin of 86 px on the cover and every slide | type stays 80 px in, and the deck shares one left edge |
| Every inside slide | bills up to 257 px tall | capitals held to the drawn cover's headline over 1.32 (`bill_carousel.inside_cap`), the number slide and the close excepted | the cover's headline must be 1.3 times the middle inside one |
| Every inside slide | text set from the left | justified columns, or balanced lines centred | each line's centre within 24 px of the middle |
| Every inside slide | labels of 42 px | nothing under 52 px, and every drawn slide measured | 35 px of ink in a line of type |
| Number | the numeral at the left, the unit, blocks, a scale, two labels | the same, the company's mark beside the numeral when the piece gives one, one caption | a numeral alone at the left is off centre, so with no mark it is centred |
| Evidence | all cream, the source's mark and title over the quote, the bill at the foot | the source and its date over a rule, the quote, the bill on a band of the series colour | a picture on 12% of the card |
| Why | the number top left, a question as the headline, bars under it | the meter at the left and its number at the right, a statement as the headline, then the piece's bars, its picture, its object or its logos | his rules: no number in the top-left corner, and an inside slide never asks a question |
| Close | the mark and the takeaway recoloured in the series colour | the locked S3h mark as it is, the whole takeaway in mint to the width of the mark, the site | the mark and its colours are locked, and the close's payoff is mint |
| Good-news item | headline, text at the left, a cut-out object at the right | headline, one line, then the photograph to the edges or the object on the other ground | centred lines |
| How-to step | bill, quote on cream, the words to type, tool marks | the same; the tools row appears when the piece names its tools | |

`tests/news_bill_carousel_browser_test.py` draws a piece carousel, a good-news roundup and a how-to behind their
covers and passes all three through `carousel_layout.problems`.

## The weekly edition's preview

`python3 scripts/edition/edition.py render <draft.json> --look news-bill --out <page.html>` draws the page he approves
the Saturday edition from in this look (`scripts/edition/template.py`, approved from the picture email-weekly-edition).
Left off, the preview is the plain one it was, and `config/weekly-edition.json` `template.approved` is still false:
turning it on is his decision, with the look.

**Substack sends a plainer email, and the page says so above the edition.** Our HTML never reaches an inbox: Growth's
step types the approved words into Substack's own editor, which sets them in its type on a white page. The words, links
and pictures readers get are these; the coloured bands, Anton and Epunda Slab are not.

- Every word is the package's own or one the plain preview already prints. Headlines are real text, sized from Anton's
  own widths so the breaks chosen at 600 px hold on a phone.
- Monday is butter, Wednesday lilac, Friday coral, the series colours; every other section is cream, the opener mint
  under the locked mark on a band of ink, the foot ink. A contents line that opens on a day ("Monday: ...") takes that day's row.
- A piece shows its figure, else its cover. A cover drawn in the old look sits in a coloured band like a visitor, so
  the look belongs to an edition whose pieces were made in it.
- The fonts are latin subsets inside the page (`assets/fonts/makeyourmindup/*-latin.woff2`). The board's preview policy
  allows fonts from the page's own bytes for this (`font-src data:`) and still allows nothing that runs or fetches.
- `tests/edition_look_test.py` holds all of this.

## Article figures and the private review pages

- **Figures.** A figure in this look links `scripts/pages/figure-news-bill.css` in place of `figure.css` and names its
  series colour on the page (`<html class="coral">`; butter, lilac, coral or mint). Same class names, same 1200 px page,
  same checks and same renderer (`node scripts/pages/render_figure.mjs`). The headline is a bill on a band of the series
  colour, the page is cream, columns stand under an ink rule in place of rounded cards, a bar is drawn to the true
  ratio, and what got better takes the solid block. A figure already drawn with `figure.css` is not touched.
- **Review pages.** A carousel or a pack made in this look is reviewed in it: `scripts/carousel_review.py` reads the
  look from the deck's set, `scripts/post-pack/pack_review.py` from the pack's `covers.json`. The pages, controls and
  words are the same; `pack_review_news_bill.css` is laid over `pack_review.css`.
- **Not done, on purpose:** the content calendar, the channel kit and the quick-edit fallback stay on v5 until the
  look is the default. They are listed here so nobody reports them as a fault.

## What is still Krish's, and what each yes changes

Nothing below is decided or edited here. Each needs his own typed words, recorded in the commit body as a ruling.

1. **The look becomes the default**, from the finished sheet of approved picture beside real render. Then, and only
   then: `config/look.json` `default` to `news-bill`; `config/weekly-edition.json` `template.approved` and the edition's
   default look; `config/caption-themes.json` moves the recommended caption; `_style.ts` offers it on the board; rows in
   `config/retired-styles.json` for the v5 covers and slides it replaces. Pieces already made or signed stay v5.
2. **The type rulings it replaces.** `config/floor-rulings.json` `brand_book_type` ("Use Anton for headlines, Fraunces
   for the human line and DM Mono for evidence labels"), `covers_stop_scroll` and `wordmark_placement` (a full-bleed
   photograph burning into ink, a cream headline, the V4 mark), the Fraunces-on-carousels entries in
   `config/rejection-floor.json`, and his 1 December ruling that captions are set in Outfit. Until he says so,
   `scripts/floor.py` keeps printing all of them, and this look disagrees with them on purpose.
3. **The days' colours in the edition.** `config/brand-palette.json` keeps coral, butter and lilac for a climb. The
   picture he approved colours Monday, Wednesday and Friday with them.
4. **Each `carousel-nb-*` template by name**, so it can be locked. And the takeaway in mint, where his picture showed
   the series colour; and a how-to step showing the source's words in type, where his format asks for the real
   screenshot (`config/carousel-format.json`, `looks.news-bill.how_to`).
5. **The carousel hold.** The two signed endings still differ when drawn on Linux (NOW.md, 23 December), so no carousel
   in any look can be made on this route. Someone checks them on the computer where they were signed, or he approves
   them again from a Linux render. This look does not touch either ending.
6. **Covers with his face.** He was shown one and it is not in the approved set, so those covers stay v5.
7. **The mark on ink or on the colour.** The pictures he approved set the mark in one ink straight on coral and mint.
   His written rule ("the wordmark on ink", 24 Nov 2026) still stands, so the mark is drawn as it is on a band of ink.
   If he prefers the pictures, he says so and the band goes from the vertical and carousel covers and the edition's head.
