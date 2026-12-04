# A carousel's reader, and the Library it is made in

Read from the `carousel` skill (`SKILL.md`, its opening and steps 1 and 3).

## The reader's world (Rulings, Krish, 26 November and 4 December 2026)

His words on 26 Nov: "Make sure all the good news suggestions and meme suggestions are also aligned to the new
positioning, as well as the carousels." Then Ruling (Krish, 2026-12-04): sliders replace the bans; the reader is
business leaders broadly, and one curation mix of bucket shares, set by him and versioned, steers every stage. The
reader is the `reader` row of `config/beat.json`: business leaders broadly, in any sector, reading on what AI is doing
to the economy and to how a business makes money, and what it means practically for how they run theirs. Read the
lines in `config/beat.json` `offdays`, never a copy:

- **Off-day utility, AI tips and how-tos** (`offdays.carousel`): a tool, a method, a price, a deal or a move a business
  leader can use in their own business this week, named in their terms. Office and working life is their world, so a
  tip for the meeting, the inbox or the spreadsheet is in bounds when it is specific and checked. Pick the sheet
  carousels to model on with that reader in mind.
- **Saturday good news** (`offdays.good_news`): a business, a team or a person in it doing, earning, saving or making
  more with AI, in any sector, named, with the number that shows it where there is one.
- **A series piece's carousel**: the piece's own story, already on the board through the curation mix.
- The tone is `config/beat.json` `tone`: what AI lets businesses and the people who run them do, earn and build, with
  the economics inside.

No topic is refused for itself any more. How many of each kind of story reach the board is the curation mix
(`config/curation-mix.json`, Krish's sliders in Control Centre, Content, Settings; `.agents/skills/plan-week/references/beat.md`):
the ideas gate refuses a suggestion only when its bucket is at 0 in the mix in force (`board_feed.py gate`, code
`off_beat`), and a carousel made from an approved option still checks its own words against the reader before drawing.

## The v5 Library is the only artwork

The v5 Library is locked (26 Nov 2026; Krish approved the cover systems: "I approve the new cover thumbnail systems,
go"). Once it is on this checkout, a carousel is made only from its templates, one set per kind
(`library.json` `carousel_sets`: `piece`, `good-news`, `simple-advice`, `how-to`, `explainer`, `quiz`, `meme`):

    python scripts/library/make_piece.py <piece> --set <set>

and its cover and thumbnails only from `python scripts/covers/make_covers.py <piece> --out <folder>` (it writes
`covers.json`, which post-pack reads as `cover_set`). That replaces steps 3 and 4 (the Higgsfield scenes and the Codex
card): no second renderer, no per-piece look. Its rules hold: headlines in Fraunces (Anton only as one cover kicker), no
badges, labels, pills or toasts anywhere, sources as plain links and credits as quiet captions, and the imagery order: a
licensed photo of a named person in their own story (never beside an accusation against their company), then the real
object, company or venue, then a photoreal still of the specific thing (no generated people, no readable logos or text).

Every carousel goes through `python3 scripts/carousel_make.py <piece> --set <set> --deck DECK.json --out <folder>`,
which holds the deck and the drawn slides to the 3-second format (`config/carousel-format.json`; Krish, 26 Nov 2026:
"Tell the Content-engine story intelligence for makeyourmindup v5 session that it is to enforce carousel formatting")
and calls both Library commands by path. When `scripts/library/make_piece.py` is not on the checkout it stops and says
"the v5 Library is not on this checkout yet"; never fall back to a Codex card, a Higgsfield picture or any other
renderer. The deck check of step 2 still applies.
