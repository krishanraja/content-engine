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
