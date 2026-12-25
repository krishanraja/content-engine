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
