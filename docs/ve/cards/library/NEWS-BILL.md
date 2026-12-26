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
- **The mark** is the locked one-line mark with both of its colours set to ink (`news_bill.wordmark`); the file in
  `assets/brand/makeyourmindup/v5/` is not changed and `config/brand-palette.json` is not edited. Substack covers
  carry no mark (Krish, 3 Dec 2026).

### How the layouts differ from the pictures he approved, and why

The 160 px gate's `busy` limit is 0.42. The approved YouTube number cover measured 0.510, the Substack evidence
cover 0.433 and the carousel cover 0.492 as drawn; the vertical figure put its words outside the Reels safe box.
Nothing was loosened. The same parts were moved:

| Cover | Approved picture | Drawn here | Why |
|---|---|---|---|
| YouTube and Substack number | photo band on top, the figure on one line under it | the figure's lines on the series colour at the left, the photo a panel at the right | a full-width photo band and a one-line bill are both busy at stamp size; side by side they pass |
| YouTube and Substack evidence | cream band on top with the quote, the bill under it on the series colour | the bill at the left on the series colour, the quote on a cream panel at the right with the series-colour block | two stacked bands of type fail `busy` with most real quotes; the split passed with each of the three real quotes tried |
| Vertical figure | photo on top, words to y 1750 | words inside y 330 to 1180, photo below | the profile grid and Reels chrome cover the rest |
| Vertical and carousel receipt | cream band with the quote | the quote on the series colour with a cream block behind the key clause | a cream band adds two full-width edges; the block keeps the light the gate asks for |
| Carousel figure | (the pictured carousel cover is the pop-songs mock) | the headline bill, the figure and its caption as the dek, the photo band below | one hero picture, margins of 80 |
| Substack | one-line mark bottom right | no mark | his ruling of 3 Dec 2026 |

A cover can still hold on `busy` when its words are long or its photo is busy: the gate is doing its job, and the
receipt says which file failed. The pictures a piece supplies decide `light` on coral and lilac, whose own
luminance is under the gate's floor.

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
- Pictures (`images.<template id>.<slot>.src`): the story's own, never a sample.

### How the slides differ from the pictures he approved, and why

`config/carousel-layout.json` (his ruling of 15 Nov 2026) is unchanged. As drawn, the approved slides failed it: the
cover was 1.23 times the inside headlines where 1.3 is asked and differed from them in 0 of 3 ways, type sat in a
60 px margin, body ink was 29 px, lines were set off centre, and the document slide had no picture. The same parts
were moved until the check passes on the real files:

| Slide | Approved picture | Drawn here | Why |
|---|---|---|---|
| Every inside slide | headline from y 60, measure 60 to 1020 | nothing headline-sized above y 231, ink inside x 86 to 994 | the cover's headline starts at y 96, and a cover must sit somewhere the inside slides do not; type stays 80 px in |
| Every inside slide | bills up to 257 px tall | bill capitals capped at 132 px | the cover's headline must be 1.3 times the inside ones |
| Every inside slide | text set from the left margin | every line centred; a bill line that is capped is centred | each line's centre within 24 px of the middle |
| Every inside slide | labels of 42 px | no line under 74 px | 35 px of ink in a body line, and a line with no tall letter is only its x-height, half its size |
| Number | all on ink | the figure on a series-colour band, the unit, the blocks and the caption on ink | thin blocks are not read as picture, so the slide needs a block of colour as its anchor |
| Evidence | all cream, quote from the left | a cream band across a series-colour page, the source and the bill under it | a picture on 12% of the card, and a ground that stays the same whatever the length of the quote |
| Why | the number top left, a question as the headline | the meter at the left of the ink band and its number at the right; the headline is a statement | his rules: no number in the top-left corner, and an inside slide never asks a question |
| Close | the mark and the takeaway recoloured in the series colour | the locked S3h mark as it is, the site above it, the whole takeaway in ink on one mint block | the mark and its colours are locked; the close's payoff is mint; this look never colours half a line |
| Good-news item | cut-out object at the right, text at the left | the story's photograph across the top, the bill and one line under it | centred lines, and the headline below y 231 |
| How-to step | bill at the top, tool marks at the foot | the cream band first, then the step, then the words to type | the headline below y 231; tool marks are not built yet |

The slack on a slide (short words) is always taken up by a part that cannot be read as empty: the ink band and its
meter, the photograph, the cream band, the mint block, the blocks of the bars. `tests/news_bill_carousel_browser_test.py`
draws a piece carousel, a good-news roundup and a how-to behind their covers and passes all three through
`carousel_layout.problems`.

Still his to rule (listed for him, nothing here decides them): the takeaway on mint where the picture showed the
series colour; a how-to step showing the source's words in type where his format asks for the real screenshot
(`config/carousel-format.json`, `looks.news-bill.how_to`); each template approved by name before it can be locked.

