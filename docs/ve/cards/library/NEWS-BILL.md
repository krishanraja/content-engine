# The News Bill: the look of every new piece

Ruling (Krish, 2026-12-25): "The rest you can upgrade". He approved the News Bill from rendered pictures for
carousels, covers, thumbnails, captions and the weekly email preview.

It is **the default for new pieces** (Ruling, Krish, 2026-12-28: "put everything live"). He typed that when covers, carousels,
captions and the email were the set waiting for his word, before the finished sheet was sent to him, so nothing here says
he has seen that sheet. The pictures he approved fail this repository's own gates as drawn (the 160 px thumbnail gate, the
carousel layout check, the safe areas), so the look is recomposed inside the same grammar until every gate passes.
Nothing here loosens a gate.

**Which look a piece takes.** A new piece takes the News Bill. A piece made or signed before 28 December 2026 stays v5, and so
does any piece whose own receipt, spec or `cover-facts.json` says v5. One piece is in one look: the first asset drawn writes
`"look"` into its `cover-facts.json`, and every maker reads it there. To draw a new piece in v5, choose it for the whole piece:

```sh
python3 scripts/look.py --piece <piece> --look v5
```

Do that for a quiz, meme, simple advice or explainer carousel, and a card posted by itself (its own folder and
`cover-facts.json`). Every refusal that ends in v5 prints this command with the piece's own path.

**A cover with his face is v5 and moves nothing.** His cover plan (Ruling, Krish, 2026-11-17: "yes to the face plan") puts his face on
TikTok, X, LinkedIn, Threads and Substack Notes, and on one arm of the YouTube cover test, and this look draws no cover with it until he approves
a picture of one. So a News Bill piece may hold that one v5 file and no other. Fetch his photographs
(`python3 scripts/post-pack/photos.py fetch`), name one of his cutouts in the piece's facts, and run the usual command:

```json
"image_led": {"his_face": {"photo": "<a cutout from the top of his Photos folder>"}}
```

`make_covers.py <piece> --out <folder>` then draws the piece's own covers as before and, in `<folder>/his-face/`, the wide and the tall covers with his
face, with a receipt of their own. Each row says it is v5, why, and the channels it is for (`scripts/covers/his_face.py`; the plan is `his_face` in
`config/look.json`). The piece's look is not touched. In the manifest they are `face_cover_wide` and `face_cover_tall`. The template is new
(28 December 2026), it is drawn from COVERS-PLAYBOOK.md 4A, and Krish has not seen it, so his pick comes first, as for every cover. It draws the plan's real
variant without the figure card beside him. The generated variant of the even weeks has no template.

**A piece with no picture.** List the companies it names in `cover.rows`, each with its logo file. Their marks then stand on a second flat sheet
beside the headline on every cover: Substack, YouTube, the tall cover and the carousel's first slide ("The two-sheet covers", below). A piece that
names no company whose mark is on file has the headline alone on its wide covers (`--wide`), and its tall cover waits for a picture: the receipt holds
a brief for the missing still. The slides need no picture when the facts say `"stills": {"carousel": false}` under `image_led`.

## The look in one paragraph

Anton capitals set to the full measure, each line scaled until its ink fills the width, like a newspaper bill.
Epunda Slab for every other line, upright, with emphasis by weight (850) and never by a slant or a colour. Flat
series colour or cream or ink as the ground. Evidence is a solid block behind the words. Data is solid blocks: one
block is one real unit. The v5 colour tokens, marks and closes are unchanged (`config/brand-palette.json`).

Never in this look: small letter-spaced capital labels over a headline, a slanted or recoloured half of a
headline, a coloured strip down the side of a callout, a tilted receipt, glow, grain, glass, rounded cards.

## Make one, start to finish

**Read this first.** Covers can be made in this look on any machine. A finished carousel can be made on one: one of Krish's two home computers (Windows 11 on an ARM64 processor),
where the two signed endings of the v5 Library match since the check of 28 December 2026. On a cloud machine `carousel_make.py` still
stops at "signed frames", because those endings draw differently on Linux; `make_piece.py` draws the slides there for review only, with no
receipt, and nothing drawn that way may be handed to Growth. No full carousel of a real story has been made on that computer yet, in either look.

The worked example is a real piece, 13 November's "Meta staff were ranked by AI use. They gamed it.", in
`docs/ve/cards/library/news-bill/example/`:

```
example/
  cover-facts.json        the piece's words, sources, photographs and slides: copy this and change every value
  deck.json               the carousel's plan: the same words, slide by slide, for the format check
  logos/SAME-AS.txt       where each logo file already is in this repository
  logos/meta-symbol.svg   Meta's symbol, the mark beside "60 TRILLION" on the tall cover
  trophy.py               cuts the trophy out of the museum's photograph, once, for every cover
  cover-assets/           not in the repository (media never is): put the pictures here before drawing
    trophy.png            the trophy alone on a clear ground, drawn by trophy.py from https://clevelandart.org/art/1968.30.a (a racing trophy of 1792, CC0)
    rat.png               https://archive.org/details/mammaliatheirva00figu, the engraving cut out on a clear ground
```

```sh
# 1. The covers, the thumbnails and the carousel's first slide, with covers.json beside them.
python scripts/covers/make_covers.py <piece> --out <folder> --review-dir <another folder>

# 2. The slides, for review (what works while the hold stands). The deck's "piece" is the same path as <piece>.
python scripts/library/make_piece.py <piece> --set piece --deck <piece>/deck.json --out <folder>

# 3. The finished carousel with its receipt, once the hold is lifted. It does 1 and 2 itself and runs every check.
python3 scripts/carousel_make.py <piece> --set piece --deck <piece>/deck.json --out <folder>
```

```sh
# 4. The cards. Nothing below is filed until a named reader has answered every one ("The cards", below).
python3 scripts/covers/bill_cards.py <folder>                                             # list them
python3 scripts/covers/bill_cards.py <folder> --page <private folder>/review.html         # each beside its pictures
python3 scripts/covers/bill_cards.py <folder> --sit --by "<your name>"                    # one after another: y, n or s
python3 scripts/covers/bill_cards.py <folder> --answer <id> --by "<your name>" --yes      # one alone, or --no "what is wrong"
```

A piece whose story turns on no number makes its carousel as `--set piece-words-nb`, which opens on the source's own words
("Carousels", below). Every other limit of this look is in "What this cannot do".

A maker prints two kinds of line, and they are not the same. **`compare`** lines come with every piece, a correct one
included: each quote, figure and picture beside the entry and the address it is from, for you to open and read. They are
the routine check (`compare these words with the source`), and the receipts keep them under `compare`. **`look at this`** lines come only when something is in
doubt: a quote that was cut, a figure its source's entry does not hold, a picture nobody has a page for, a mark beside
words that name nobody. A piece that records everything it prints gets none, so stop at each one. **`note`** lines say what you can still change for
a better cover while the words are in hand: a caption a few letters too long for the page with the big picture, a headline the
carousel will refuse later. The first two kinds are also
cards, and nothing leaves the folder until each has a yes ("Every way out", below). For a picture, look that what its `subject`
box names is what a reader must see. For a cut quote, read what was left out, which the line gives in full, and lengthen the quote when
the meaning moved. The code cannot open a page, so whether the page says what the piece recorded is yours to settle.

`--review-dir` keeps the page and the picture of a file a gate held, which is how you see what went wrong.
`tests/news_bill_example_test.py` holds the example and the two tables below to the code, and
`tests/news_bill_carousel_browser_test.py` draws it, so neither can go stale.

### Photographs

- **Where from.** A photograph the piece already has a licence for, the public domain (the Library of Congress is the
  best shelf of plain American ones), CC0 or CC BY; or a still Codex makes for the piece (`IMAGERY.md`). Put the file in
  the piece's `cover-assets/`. It is never committed.
- **On record or refused.** Beside every photograph, in `image_led.stills` and in `library.images`, write `artist`,
  `license` and `file_page`, or `made_for` when it was made for this piece. `covers.json` and the carousel's receipt
  carry the credit lines under `credits`: **put them in the caption**. The licence is one name from a whole list, written
  exactly as its page writes it, and **nothing beside it**: `Public domain`, `Public Domain Mark 1.0`, `CC0`, `CC0 1.0`,
  `CC0 1.0 Universal`, or `CC BY` with its version (`CC BY 4.0`). One more word ("CC0, claim disputed", "Public domain
  (published 1931, renewal unclear)") is a doubt, and it is refused: settle it, or use another picture. A picture that was
  bought needs `paid_licence: {"from", "reference", "date"}`. A share-alike photograph is refused, because what is made
  from it must carry its licence, unless `share_alike_accepted` holds Krish's own words and their date. `made_for` keeps
  its own credit, and never excuses a licence written beside it: a record that names both is held to both. A field nobody
  reads is refused too, so no doubt can sit in one unseen.
- **A picture of NASA's** is recorded as `NASA media usage guidelines`, with NASA first in `artist` and its page on nasa.gov.
  NASA gives no licence and does not say "public domain": it says its content generally is not subject to copyright in the
  United States, that NASA should be named as the source, and that a picture with a NASA logo or a NASA employee may need
  clearance on a cover. The card asks a person to look for both, and any other licence on a nasa.gov picture is refused.
- **Which one.** One subject that belongs to the story, whole, calm round its edges, with some white in it. The example's
  story is a contest to be number one, and its picture is a trophy. At 160 px a cover needs 10% clear colour and
  2.5% near white. The coral and butter bands give the colour; **under.the.hood's lilac counts as almost none**, so a
  lilac number cover needs a photograph with strong colour in it, and is refused in a plain sentence when it has not.
  The easier way for a lilac piece is to record the source's own words and give its picture to the tall covers alone (`stills.vertical`), which gives it the quote page.
- **What makes one good enough.** One strong subject, close, that a stranger names at 120 px wide. The cash register across
  "Who gets paid?" passes that test: one machine, filling the frame, and it is the story. A pale room with equipment in it
  does not: it passes every measure and says "a hospital, somewhere". Shrink the picture alone to 120 px and
  ask someone what it is. If the answer is a place or a mood, not a thing, go closer or find another. The checks measure
  light, colour and calm. They cannot measure this, so a person looks.
- **When to reach for a real photograph first.** When the story happened somewhere or to something that can be photographed:
  the building, the product, the machine, the crowd, the document on a desk. A real photograph of the thing itself reads as
  news, and it is what Krish approved (his campus from the air, running to three edges). A museum object is an idea about the
  story: use one when the story is a habit, a rule or a number with nothing to point a camera at, or when no photograph of
  the thing can be licensed. Look for the photograph first, and write down that you looked.
- **What it is of is never cut.** Every picture on record carries `subject`: `[x, y, w, h]`, shares of the picture from its left
  and top, round the part that must be seen for the thing to be recognised. For a chair that is the whole chair. For an
  aerial view it is the building the story is about. Draw it and look:
  `python3 scripts/covers/bill_picture.py PICTURE --subject 0.12 0.05 0.76 0.9 --out look.png`. It is a line on the
  picture's card, so whoever answers the card sees it. Mark the **smallest** part that does the job, not everything that is nice to
  have: the few words of a sign, not the whole gate. A box that takes up most of the photograph leaves nothing to crop. Every cover
  and slide then keeps the whole box in view, in one of two ways, and nothing else is ever drawn in a picture's box:
  1. **the photograph, inside its own edges**, cropped to fill the box with the whole subject in it;
  2. **the object cut out of it**, whole, on the flat ground of the page (cream, ink or the series colour), filling the box one way
     or the other.

  Nothing is painted past a photograph's edge to make it fit. Where it cannot fill a box, the page takes the photograph's own
  `cutout` if the record names one (`"cutout": {"file": "cup.png", "backdrop": "#9c9991"}` beside `subject`; its credit is the
  photograph's). Where there is none, the page is refused, and the message says which of three things to do: mark a smaller subject
  (or bring a larger file), record a cut-out, or choose another picture. No picture is ever drawn larger than its own pixels. The
  receipt's `picture` says which way each file used it, and its scale.
- **One photograph, a subject for each shape.** The wide covers and the tall ones are different rooms. `stills.wide` and
  `stills.carousel` may name the same file as `stills.existing` with a `subject` of their own. Where no crop of it fits the
  first slide's low band, `"stills": {"carousel": false}` leaves the picture off that one slide: the headline, the figure and
  the series with its date fill it. Only a number cover's first slide can go without.
- **When one format is refused.** The others are still drawn and checked, and the ones that pass are copied to `drawn-not-filed/`
  beside the receipt, to look at. The receipt stays `held`, names the refused formats, and nothing of it can be filed until every
  format passes.
- **An object cut out of its photograph** is a PNG with a clear ground. Cut it from the largest file its owner offers. It is all
  subject, so it takes no `subject`; it takes `backdrop`, the colour it was photographed on
  (`bill_picture.py ORIGINAL --backdrop` prints it). One whose edge still carries that colour, or with loose scraps of it beside the
  object, is refused, and the message says which. An engraving in one ink needs neither.
- **On a wide cover the picture is half of it or more.** The maker chooses between two pages by the picture's shape and
  the headline's length, and keeps the first that passes the 160 px gate. A **photograph** runs the whole width of the
  cover over one line of words, never under half its height; where the words need two lines it stands down the
  right side at the cover's full height instead, about half its width. **An object cut out on a clear ground** (a PNG with a transparent
  background, taller than 1.25 times its width does best) stands whole beside the words, as tall as the cover. A thin upright one
  (under 0.6 of its height wide) only ever stands there: alone in a wide strip it is a line in an empty field.
  `image_led.wide_layout` (`full` or `side`) names the page when a person wants the other one. The receipt's `layout`
  says which was drawn, and `passed_over` why the other was not.
- **One picture does for every format.** `image_led.stills.existing` is drawn on all of them. `wide`, `vertical` and `carousel`
  each name another for one kind of page, with its own licence, credit and subject, when a story has a better one for it.
- **To move a crop**, set `image_led.positions.<format>` to x and y percentages. The subject still stays whole.

### Every slot

Characters are counted with spaces. A bill has no shortest length in letters: **every line of a cover and a
first slide must fill at least 85% of the width**. A line that cannot takes the figure's caption or the company's mark beside it, and is refused when there is
neither. A line within 10% of the width is set a little larger, so it lands on the edge. So for a two-word tall headline ("WHO GETS / PAID?"), give the company its logo in `cover.rows`.

| Cover field in `cover-facts.json` | Least | Most |
|---|---|---|
| `thumbs.headline` (YouTube, the tall covers, slide one) | one word on a line, see above | tall: 13 characters a line on a number cover, 15 on slide one, 3 lines. YouTube: about 75 characters, 3 lines of 27 (one line of 32 under evidence) |
| The Substack headline | two words | **seven words**, as on the covers that are live. It is `image_led.wide_headline.substack`, or else the first of these with seven words or fewer: `cover.headline`, `image_led.wide_headline.youtube`, `thumbs.headline`. A longer one is refused |
| `image_led.wide_headline.youtube`, `.substack` | the same | one format's own headline, when the piece's is too long for it |
| `image_led.proof_quote`, or `cover.proof.alt` written `<proof_caption>: <the source's line>` | one clause | 120 characters for the slides and tall covers |
| `image_led.proof_sentence` | the source's whole sentence | needed when the quote is part of a sentence that neither the source's title nor `cover.proof.alt` holds whole. Copied from the page, never from memory |
| `image_led.proof_cut_confirmed` | none | only for a cut that leaves out a word that limits or reverses the sentence: `{"printed", "left_out": [before, after], "by", "on"}`, written by the person who read both. It answers for that exact cut and no other |
| `image_led.proof_quote_wide` | one clause | 70 characters: two lines of a wide cover. One unbroken run of the same quote, and it must still carry the point: when it cannot, leave this out, and the wide covers are the number or the headline, which the maker says in a `note`. A shortened quote is set in quotation marks with three dots wherever words were left out |
| `image_led.proof_keep` | none | a list of runs of the quote's words that stay on one line together, when the chosen break parts them (`["stalking horse purchaser"]`). On a slide it is `quote.keep` |
| `image_led.proof_mark` | one word | 60% of the quote. Always needed on an evidence or receipt cover |
| `image_led.proof_caption` | the outlet and the date | about 40 characters on one line. Both must be the ones the named source's own entry in `sources` gives: a publisher or a date that is not there is refused |
| `image_led.proof_by` | none | who said the quote: always when it is a named person's words, and whenever it says "we", "I" or "our". The name must stand in `proof_caption` too, or the set is refused. When the source's record does not hold the name, the card asks a person to check it |
| `image_led.logo_names` | none | the company whose mark stands beside words that name nobody, when the story has several (see Logos) |
| `image_led.figure.before` | the word the source puts in front of it | 16 characters, "Over" or "Up to". It stands small in front of the figure on every cover. Needed when the source says the number was passed: "exceeded 60 trillion" is printed "Over 60 TRILLION" |
| `image_led.figure.value` | one figure | two lines: the figure, then its unit |
| `image_led.figure.sentence` | none | the source's own sentence that holds the figure, when its title does not |
| `image_led.figure.caption` | what is counted, and who says so | about 60 characters |
| `image_led.breaks.<format>` | the headline's own words as a list | where each line ends, when the chosen break reads badly. The receipt's `lines` say what was chosen |

| Slide and slot in `library` | Role in the deck | Most characters | Lines | Needed |
|---|---|---|---|---|
| `carousel-nb-chart` `headline_1` | `glance` | 16 | 2 | yes |
| `carousel-nb-chart` `data` | - | 60 blocks, when it names its whole | - | yes |
| `carousel-nb-chart` `body_1` | `support` | 70 | 2 | yes |
| `carousel-nb-chart` `source` | `source` | 32 | 1 | no |
| `carousel-nb-chart` `logos` | - | 1 company | - | no |
| `carousel-nb-document` `quote` | - | 120 | as many as it needs | yes, or the piece's own proof |
| `carousel-nb-document` `source` | `source` | 38 | 1 | yes |
| `carousel-nb-document` `headline_1` | `glance` | 40 | 3 | yes |
| `carousel-nb-why` `headline_1` | `glance` | 44 | 3 | yes |
| `carousel-nb-why` `body_1` | `support` | 60 | 2 | no |
| `carousel-nb-why` `data` | - | 60 blocks, and it must name its whole | - | no |
| `carousel-nb-why` `why` | - | 2 to 7 whys | - | no |
| `carousel-nb-why` `photo_1` | - | one picture | - | no |
| `carousel-nb-why` `logos` | - | 4 companies | - | no |
| `carousel-nb-close` `body_1` | `takeaway` | 44 | 2 | yes |
| `carousel-nb-close` `label_1` | `site` | 32 | 1 | yes |
| `carousel-nb-news-item` `photo_1` | - | one picture | - | yes |
| `carousel-nb-news-item` `headline_1` | `glance` | 40 | 3 | yes |
| `carousel-nb-news-item` `body_1` | `support` | 70 | 3 | yes |
| `carousel-nb-news-item` `credit` | `credit` | 40 | 1 | no |
| `carousel-nb-howto-step` `quote` | - | 100 | as many as it needs | yes, or the piece's own proof |
| `carousel-nb-howto-step` `source` | `source` | 38 | 1 | yes |
| `carousel-nb-howto-step` `counter` | `counter` | 12 | 1 | no |
| `carousel-nb-howto-step` `step_1` | `glance` | 40 | 2 | yes |
| `carousel-nb-howto-step` `prompt` | `prompt` | 40 | 2 | yes |
| `carousel-nb-howto-step` `works` | `works` | 20 | 1 | no |
| `carousel-nb-howto-step` `logos` | - | 4 companies | - | no |

Also in `library`: `order`, the set's inside templates in their own order, repeated whole; and for a quote on a slide,
`quote: {"words", "sentence", "source", "mark"}`, whose `source` is one of the keys of the piece's `sources` (the example has
one, `s1`) and whose `sentence` is the source's whole sentence. `cover.proof.source` is one of those keys too. A number is
`data: {"rows": [{"n": 40}], "source": "s1", "sentence": "...", "whole": {"words": "staff who used the board", "number":
"60", "unit": "staff"}}`; leave `whole` out and the number is set large with no bar.

**The deck** (`deck.json`) is the format check's copy of the same words. `slides` runs cover, inside, close; each has
its `template`, `text` keyed by role (the right-hand names above: `glance`, `support`, `source`, `takeaway`, `site`,
`credit`, `counter`, `prompt`, `works`), and `visual` with its `kind` and `share`. Where a slot's name differs from its
role, the entry says `"slot": "body_1"`. The words must be the same as the facts', letter for letter.

**The whole slide counts together.** The evidence slide holds a quote of up to 120 characters or a headline of up to
40, and not both at their longest: with a headline of three lines quote 90 characters or fewer, or the slide says it does
not fit.

**Bars.** A bar is drawn only when the piece names the whole in its own field, `data.whole`: `words` (what it is a share
of), `number` and `unit`. The slide's own words must say the same share ("40 of the 60 staff", "31% of queries"), so the
drawing and the sentence cannot differ. **With no `whole` the number is set large and has no bar.** A word that limits the number ("Over", "Up to", "Nearly") is the
small line over it. Nothing is worked out
from the sentence: not the whole, not that a figure is a share, not a rise or a fall. A rise, a fall or a change ("prices
rose 30%", "40% less", "a 30% raise") never gets a bar, whatever its field says, because it is not a part of anything. One
block is one real unit, 60 at most, in one row, so the solid part ends where the scale under it says. A percentage is out of
`100%`: 50 blocks of 2%, 20 of 5%, or for any other percentage one solid bar filled to exactly that share. The scale ends on
the whole in full, with its multiplier, its currency and its unit ("60 million people", never "60 people"). A label within 24 px
of its neighbour is left out, so two never read as one number.

**The headline leads its counter.** On a numbered slide the counter ("2 of 5") is a small tool and the headline is the
news. The approved picture's capitals are 170 px tall beside blocks of 298, and no slide falls under that proportion: the
headline's size is settled first, and the counter takes what is left, at one height for all the numbered slides of a set.
A slide on which the counter still outweighs its headline is refused. A why slide with no picture, mark or bar puts
its support line in a cream band of its own, set large, so a thin slide is filled with words and not with blocks.

**Logos.** A path in `cover.rows`, `cover.strip` or `tools` is read from the piece's folder. Where the folder keeps
`logos/SAME-AS.txt` instead (one line each, `suno.svg: docs/plans/.../suno.svg`), the file named there is used. A
logo is drawn in one ink, so a file in full colour that sets letters or a glyph in a second colour inside its own shape would
print as a blank shape: it is refused, and the message names the company's one-colour file where `config/logo-registry.json`
has one (`salesforce-symbol.svg` for `salesforce-logo.svg`). Eight of the 105 logo files in this repository are refused
that way, and a test holds the list. A logo's own lettering is measured apart from the slide's words: when it is too small to read on a phone the message names
the logo, and the answer is its symbol. A why slide whose line of support only names the companies whose logos stand under it is refused: the
logos say it. On a why slide the band is as tall as its marks: one company's fills it, and two to four stand in
one row or two, whichever sets them larger. Where the number slide's headline already fills the width the company's logo is
left out, and the slide's record says so under `notes`. So is a mark that would stand under 40% of its line's height,
and one whose own small lettering (an awards body's full name under its symbol) would be too small to read beside the words.

**Whose mark stands beside words.** The company those very words name, and only by its symbol: a mark wider than 1.6
times its height is the company's name in its own lettering, and it is never set beside that same name. Words that name two take neither. Words that name
nobody take the story's only company, or the one in `image_led.logo_names` when it has several; with neither, no mark is
drawn. It is never simply the first of a list.

### Every value it prints

Code cannot tell what a caption means, and this look no longer tries to. It compares words, and every printed line that
stands on a source is one of three things. Every other line is ours, and has a card of its own kind ("Our own words", below):

| The line is | When | What happens |
|---|---|---|
| **The source's own words** | It is an unbroken run of the recorded sentence. Case, quotation marks and the last full stop do not count | Its card says so. Where the sentence says more than was printed, the card marks the words that were left out, and says first when one of them turns or limits it ("not", "only", "until") |
| **Reworded** | Anything else, however close and however fair | It is allowed. Its card always opens "These are our words, not the source's.", with the source's sentence under it, the words we added marked in ours and the words we left out marked in the source's. There is no list of safe wordings |
| **Refused** | A machine can be sure it is wrong | A number, unit, currency, scale, date or year that is in neither the recorded sentence nor its source line; a name that is in neither; a cut quote that drops a word that turns it round; a picture, bar or timeline out of scale |

**A number needs a sentence on record.** Give each figure its source's whole sentence (`image_led.figure.sentence`, a slide's
`data.sentence`), unless the source line itself gives the number; a number in a headline needs one there too, or in the
`facts` of its source's entry (`{"title", "producer", "published", "url", "facts": ["the whole sentence"]}`). With none, the set is refused. A number of the publication's own, which no source gives ("3 things to do", "three companies" over their three marks), is refused
too until the piece owns it: list the printed words in the facts' `our_numbers` (`"our_numbers": ["3 things to do"]`). Its card
then opens by saying the piece records no source for it, and a named reader decides whether one should stand behind it. The refusal
ends with the words to list, and listing exactly those is enough, a measure of time with no number in it ("a year") included.

**Our own words.** Whatever a page prints that no figure, quote or picture card holds whole is a line of ours: a headline, a note, a
slide's words, a landing line with no figure, an email's headings, an article figure's title. They stand together on one card for the
set: "Our own words. Nothing has compared these with a source. Is each of these true, and does the article say it?", each line once,
with the files it is on. The lines are read from the finished page (`scripts/covers/bill_printed.py`) and never from a list of
fields, so a new field is shown to a person the day it is first drawn. Only the page's own furniture is left out: the wordmark, the
series with its day, the site's address and the number of a numbered slide. A line on a cover, a slide or a landing that names a
company or a person no source of the piece names is refused: record the source's sentence that names it in that source's `facts`, or
leave the name out. Code cannot be sure of the first word of a sentence, or of an unknown name in capitals, so the card asks there.

**How the words were got.** Checks compare a cover with the piece's record, so a record written out from memory passes every one of them:
two samples were false that way in December 2026. Each source in `sources` therefore says how its words were got, as an object with
`"got": {"how": "copied", "by": "Ada Reed", "on": "2026-12-28"}`. `copied` means taken from the open page. Anything else, `typed` or no
`got` at all, is said on the card in plain words ("these words may be from memory"). A record that names no reader or no day is refused.
A long document takes `"page": "12 of 58"` too, and the card prints it. A PDF with none says "page not recorded".

**The article beside our own words.** Give the piece its article: `"article": {"file": "<its text>", "link": "<where it is published>"}`. The card of our own words
then links it and shows, under each line, the closest sentence in it, or "no sentence found". A shorter cover headline is compared with the
published one (`headline`), and one that drops the words that limit the claim ("of its own humans") is refused.

**One company's picture beside another company's number.** What a picture shows is recorded in its `shows`, in words ("The Disneyland sign"). When the picture or the
mark is one company's and the figure or the quote is another's, the other company stands in the large words, or the page is refused; where it does stand there the card says so under
"Look at this".

**The words that limit a number** ("over", "under", "nearly", "about", "at least", "up to", "passed", "each", "per", "one", "all") are
compared by what they say. One that differs from the recorded sentence, or that is left out, gets a "Look at this" line on its card.
"50% AI of the new music" from "passed 50% of the new music" is one. It is never refused, because a fair line may drop one.

**A stand-in address is refused** in any piece's record: `example.com` and the like, a path of one letter ("weraveyou.com/x"), "todo",
"xxx". An address that is only a site's front page gets a "Look at this" line, because nobody finds a sentence there.

So "31% rise in junk" from "Junk made up 31% of questions" is not refused. It is a reworded line, its card marks "rise", and
a named reader says no.

**A figure, its caption or a quote on a cover, a slide, a landing or an article figure can be filed only when a named reader
looked at the source's own words beside it and said yes.** That is the whole of the promise. It does not say that no
misread is possible, and no passing check here says so either.

**One reader of numbers.** Every amount goes through `scripts/covers/bill_numbers.py`, which keeps its parts separate:

| Part | What is one amount | What is not the same |
|---|---|---|
| Multiplier, currency, percent sign, unit | "2.7bn" and "two point seven billion" | 60 million and 60 trillion; $5 and £5; 40 hours and 40 days |
| The second number | "3 of 60", "3 in 60", "3 out of 60" and "3/60"; "9 to 1" | 3 of 6; 1 in 5 and 1 in 10 |
| The rate, all of it after "per" | "$2 per million input tokens" | $2 per billion input tokens; 5 a day and 5 a week. "Output" for "input" is a word, so it is marked on the card |
| A period | "7 days" and "a week" | 7 days and 30 days; 6 weeks and 6 years |
| An amount in words | "one in fourteen" and "1 in 14"; "half", "50%" and "1 in 2"; "tripled" and "3x" | tripled and quadrupling; one in ten and nine in ten |
| A scale in words | "thousands" and 2,700; "billions" and $4 billion | "thousands" and 400 |
| A year | the year the recorded sentence gives | another year than that sentence's own, even the year of the page |

Which way a change went, "up to" or "at least", and what a number counts are not in this table on purpose: they are words, so
they are marked on the card and a reader judges them. Two typed signs that differ (+7% and −7%) are arithmetic, and refused.

An amount that cannot be read in full is refused. The rules are in `scripts/covers/bill_truth.py`, `bill_letters.py` and
`cover_facts.py`. The few words they look for ("not", "only") can refuse a cut quote or warn a reader, and never let one in.
`tests/news_bill_tricks_test.py` keeps the wrong values earlier judges got through, and `tests/news_bill_property_test.py`
builds thousands of small pieces from a world whose truth it knows and looks for new ones. Both show what was tried, not
that nothing is left.

| Value | The field it comes from | With no field, or a wrong one |
|---|---|---|
| A figure on a cover | `image_led.figure`: `value`, `caption`, `source`, and `sentence` when the source's title does not hold it | No source: refused. A number the recorded sentence has in another form, in any part of the table above: refused. A number the recorded sentence, or the title that gives the figure, does not have: refused. Nothing recorded gives any of its numbers: a `look at this` line says so, names any other figure in the source's title, and its card says that nothing is recorded |
| A number, year or rank in a headline, or in the rest of a slide | Any sentence, fact, title or date the piece records | A recorded number in another multiplier or currency, or another year than its own sentence gives: refused. One nothing records: a `look at this` line and a card |
| A number on a slide | `data.rows[0].n`, equal to the first figure of the slide's own headline; `data.source`; `data.sentence` | Another number than the headline's: refused. An amount that cannot be read in full: refused |
| A bar and its whole | `data.whole`: `words`, `number`, `unit`, and the slide's words say the same share | No `whole`: the number is set large with no bar, and a why slide leaves `data` off. A whole the words do not say: refused, and that is every rise, fall or change |
| The label at the end of a scale | `data.whole.number` and `data.whole.unit`, printed in full | There is no other way to write one: `rows[0].label` and a bare `data.of` are refused |
| A date | The named source's own entry, read whole: `9 April 2026`, `9th April 2026` or `2026-04-09` | Another day, month or year, `09/04/2026` (two days to two readers), or more than the entry says: refused. An entry with no date: refused |
| An outlet, on the source line or in the words ("per CNBC", "Reuters reports") | The same entry | A name that is not that source's: refused |
| A quote | `proof_quote` or `quote.words`, and the source's whole sentence in `image_led.proof_sentence`, `quote.sentence`, `cover.proof.alt` or the source's title | No whole sentence on record: refused. Equal to it: printed plain. Shorter: dots show each cut, and a `look at this` line gives what was left out. A cut that leaves out a word that limits or turns the sentence round (not, never, no, only, unless, until, if, except, without): refused until a person confirms that exact cut in `proof_cut_confirmed` or `quote.cut_confirmed` |
| A highlight | `proof_mark`, `quote.mark` or a slide's `mark`: whole words of that quote or line, 60% of it at most | Words that are not there, or only inside another word: refused |
| A company's mark | Its file in `cover.rows`, `cover.strip` or `tools`, and the words beside it, or `logo_names` | Words that name another company, a file named for another, a solid block: refused. Words that name nobody: a `look at this` line |
| A picture and its licence | `artist`, `license` (one exact name from the list above) and `file_page`; or `made_for` | No record, or one more word beside the licence: refused. The same picture twice in a deck: refused |
| The number of a numbered slide | `why`: `n` and `of` | Two slides with one number, or a count that does not go up by one: refused |
| A number on an article figure | The article, in every part | A number the article does not give in every part: refused. Each statement has a card, with the article's sentence under it |
| A dated line on an article figure | Its dates | Set at equal steps when the dates are not equally far apart: refused, with the spacing to use, unless the figure says "Not to scale" |
| A bar on an article figure | `data-figure`, `data-whole` and `data-of` on the bar (`data-unit` for a count), and one sentence of the article that says that share | Any of them missing: refused, so take the bar off and set the number large. The solid part is measured in the drawn picture, and one that is not that share is refused, whatever style made it so. The names of its two parts are on its card |
| Any other drawn shape on an article figure | None | Refused: a shape that is not a bar with its number could say a size nobody checked |
| The largest words on a page | Something the page has not said yet | A repeat of the headline, the caption, the step or the quote: refused |
| A landing's figure | What he says in that cut, in digits or in words | A figure he never says, or says in another form of the table above: refused, naming the nearest he does say. It has a card like any other figure, kept beside the finished cut. A landing line with no figure is our own words, on the cut's own-words card, and one that names a company he never does in the cut is refused |
| A caption's words | The take's transcript, in order | Nothing typed reaches a caption. The cut is heard against its script (`AGENTS.md`, "Start route", 6) |
| A letter | The two typefaces | One that neither holds: refused by every maker, article figures and the email included. An accent or a tail that touches what is beside it: refused |

**Our own test as a source.** A test the publication ran is a source like any other. Record it in `sources` as an object:

```json
"our-test": {"test": "the same four work questions put to Claude, ChatGPT and DeepSeek three times each",
             "date": "23 October 2026", "by": "<who ran it>",
             "file": "docs/plans/2026-10-23-friday/test-results/answers.md", "sha256": "<that file's sha256>"}
```

The file is in this repository and must still have that sha256, so a result changed afterwards is no longer the source. The
line on the page reads "Our own test, 23 October 2026". It takes the same cards as anybody else's page, and a recorded
sentence that is not in the file word for word is said so on its card. The card always shows the whole line of the file, with what was left
out marked, and words that drop the line's subject or its limit are refused with the whole line in the message.

**What this cannot do.** It does not judge what words mean, so whether a reworded line is fair rests on the reader of its
card. It does not know whether a source's page says what the piece recorded: a sentence recorded wrong by hand passes every
check, and only the reader who opens the link can see it. It cannot tell whether a reader did open it, or whether the name
on an answer is theirs: the answer keeps the name and the day. A sentence with no number and no quotation in it ("Then the
firm backed down") is compared with nothing: it is only shown, on the card of our own words, and a named reader says whether it is
true. Of the weekly email its headings and its list of contents are shown so; its paragraphs and its numbers are the edition's own,
checked where it is written. It does not know every company or every outlet: a name on
none of its lists is put to a person or not seen. It knows a file by its bytes and by the mark inside it, so a picture that
another program has saved again is not known unless it lies beside its receipt.

### The cards

`covers.json`, `bill-carousel.json` and `carousel-receipt.json` keep the claims of each picture, and the cards are worked out
from those: one for each figure, quote and photograph, with the words as they are printed, the recorded sentence, the source
with its date and link, the words added and left out marked in both, the doubts, and the pictures that carry it. A headline
that states a number has one too. A cut and an article figure keep theirs in a file of the same name ending
`.bill-cards.json`. Editing or emptying the list in a receipt changes nothing: the claims' sha256 is inside each picture.

- **In the order a busy person needs.** Our own words first, on one card, then reworded lines, then sentences cut short, then the
  source's own words, then pictures, then one single card for every company mark of the set, with each company on a line of its own.
  A mark raises a doubt only when the words beside it, or its own file, name another company. A claim printed on five pictures is one card, and one photograph cropped three ways is one card. On a phone the words come before the pictures. The
  crop is asked about only when it cuts the subject the picture's record names. A set of covers takes two or three cards and
  a carousel two to five, on the ten real pieces tried on 28 December.
- **A card shows the line that signs its words, as it is drawn** (`signed`). A quote's card asks: are these this person's own words, in this place, on this date?
- **A person answers each one in their own name**, after opening the link. A sitting (`--sit --by "NAME"`) takes the name once and
  then asks for each open card in turn, y, n with what is wrong, or s to skip it. It needs a keyboard with somebody at it: answers piped in are
  refused. There is no way to answer them all at once, and a name that names nobody ("the editor", "someone", "Claude", "the judge") is refused. No session, builder or judge
  ever answers one, in any name.
- **The answers are kept in `bill-answers.json` beside the receipts.** An answer is bound by sha256 to the printed words, the
  recorded sentence and the exact pictures. Change a word, a sentence or a pixel and that card is asked again; draw the same
  thing twice and it is not.
- **The answer to our own words is an answer to the lines it listed.** A cover answered alone and then packed with its slides is not
  asked again, and one line changed is.
- **The private pages show each card once, beside the pictures it is printed on, with the list of their files**: `bill_cards.py --page`, the carousel's `--report`, and the pack's
  review. They show who answered and when, and a folder with nothing drawn in it says so, with the reason, and never "every card is answered". None of them can answer a card.
  On a photograph's card, a line drawn round part of the picture shows what must be seen in it.
- A set in any other look has no cards and is not asked for any.

### When a person answers

After the set or the cut is drawn, checked and judged, and before it goes anywhere: before it is filed, sent, archived, put in
the piece manifest, or built into a cut. Run `python3 scripts/covers/bill_cards.py FOLDER --sit --by "NAME"` in a terminal, open each
link, and answer each card as it comes, in the name of the person who read it.

- **Covers and thumbnails** (cover-art step 6): the folder `make_covers.py` wrote.
- **Thumbnail options** (thumbnail-designer step 6): the folder of each option, before its review copy goes to Drive. When the
  picked option is drawn again, only a card whose words or pictures changed is asked again.
- **A cut** (produce-video step 5): the folder the cut was rendered to. A cover is answered before it is built into a
  cut, and the new file keeps the cards and the answers of both.
- **A carousel**: the folder `carousel_make.py` wrote. **An article figure**: the folder its PNG was drawn in.
- **The weekly email drawn in this look**: the folder `--out` names. Its receipt lies beside the page, and `send.py` stops for it. The
  edition's own pack holds two files and no more, so draw the page in a working folder, answer it, and copy it into the pack.

### Every way out

One function, `bill_cards.gate` (`refusal` is the same as one message), stands on every route by which a drawn file leaves its
working folder. It knows a file of this look by its sha256 in a receipt, by the mark inside the file, and by the note
this machine keeps of where each file was drawn (`.cache/news-bill-drawn/`), so a renamed or copied file is still known, and it opens
a page or a zip and asks the same of each picture set inside. A file of any other look goes through as it always did when no file of this look goes with it. Beside one, a v5 picture is refused, and so is a cover
under a maker's own file name that no receipt records, but for a cover with his face that is recorded as one (`tests/news_bill_face_test.py`). `tests/news_bill_routes_test.py` reads every script here that copies, sends, embeds or
writes a file, and fails when one is in neither table.

| Way out | What leaves by it | What it does with an unanswered card |
|---|---|---|
| `scripts/post-pack/send.py` | any folder or file, to the library and so to Drive | the plan, `--dry-run` included, and the send both stop |
| `scripts/post-pack/build.py` | a post's pack: covers, slides, cuts, figures | the pack is not built |
| `scripts/post-pack/piece_manifest.py` | every asset kind, as a sha256, to Growth | the draft stops; so does filing an off-day post. SPEC may name the folders of its receipts in `receipts`. A picture of this look whose receipt is missing is refused when its file lies in one of those folders or beside SPEC. **A bare sha256 with no file and no receipt says nothing of its look, and is let through until this look is the default** |
| `scripts/covers/cover_in_cut.py` | a cover built into a cut | the cut is not made. The new cut carries the cover's claims and answers. A cut of this look takes his face as its cover with `--covers <folder>/his-face`, and no other v5 cover |
| `scripts/velib/filing.py` | a finished ve cut | `ve file` stops, its dry run included |
| `scripts/quick-edit/archive.py` | cuts, to the library's archive | the archive stops |
| `scripts/quick-edit/snackable.py`, `scripts/quick-edit/share.py` | a shorter or a smaller copy of a cut | the copy is not made. The new file carries the claims and answers |
| `scripts/post-pack/publish_manager.py` | pictures and cuts on the day's publish page | the page is not written |
| `scripts/post-pack/judge_assets.py` | pictures and cuts, to the judges | nothing is sent |
| `scripts/post-pack/board_session.py` | a picture on the piece's board | it is not added |
| `scripts/post-pack/saturday_note.py` | the Saturday note's image | the note is not made |
| `scripts/pages/thumb_options.py` | thumbnail options, to the synced Drive folder | they are not written |

These handle files too, and nothing leaves by them:

| Why it is no way out | Scripts |
|---|---|
| It draws or writes into the piece's own working folder | `scripts/covers/make_covers.py`, `scripts/covers/news_bill.py`, `scripts/covers/layout.py`, `scripts/covers/proof.py`, `scripts/covers/cover_outputs.py`, `scripts/covers/bill_cards.py`, `scripts/library/make_piece.py`, `scripts/library/bill_carousel.py`, `scripts/carousel_make.py`, `scripts/pages/render_figure.mjs`, `scripts/pages/card.py`, `scripts/velib/compile.py`, `scripts/velib/receipt.py` |
| It writes a private page or packet for a person to review, never a file to publish | `scripts/carousel_review.py`, `scripts/post-pack/pack_cover.py`, `scripts/post-pack/pack_review.py`, `scripts/velib/packet.py`, `scripts/velib/proof.py`, `scripts/velib/signoffs.py`, `scripts/velib/eyeline_review.py`, `scripts/velib/lab.py`, `scripts/calendar/make_calendar.py`, `scripts/standards_checkin.py`, `scripts/post-pack/plan_scene.py` |
| It carries no picture of this look: words only, web addresses, the channel's own art, or another look's drawer | `scripts/post-pack/daily_note.py`, `scripts/pages/broadcast.py`, `scripts/channel-kit/build.py`, `scripts/channel-kit/profiles.py`, `scripts/pages/brand.py`, `scripts/pages/build.py`, `scripts/pages/receipt.py`, `scripts/pages/video_card.py`, `scripts/pages/skins/*` |
| It hands its files to `send.py`, which asks, and which looks at the pictures set inside the email too | `scripts/produce_day.py`, `scripts/edition/edition.py`, `scripts/edition/template.py` |
| It reads or records a file and sends none | `scripts/look.py`, `scripts/post-pack/visual_gate.py`, `scripts/post-pack/making.py`, `scripts/post-pack/board_materials.py`, `scripts/repeat_gate.py`, `scripts/post-pack/buttons_in_browser.py`, `scripts/check_skill_core.py`, `scripts/validate-skills.py`, `scripts/recover_research.py`, `scripts/gen-repo-map.mjs`, `scripts/windowless.ps1` |
| It brings files in, or carries what already came from Drive | `scripts/post-pack/working.py`, `scripts/post-pack/photos.py`, `scripts/post-pack/recording_match.py`, `scripts/recordings-upload.ps1`, `scripts/library-sync.ps1` |
| It makes part of a cut, before the cut is filed | `scripts/quick-edit/hyperframes_film.py`, `scripts/quick-edit/intro.py`, `scripts/quick-edit/kit.py`, `scripts/quick-edit/make.py`, `scripts/quick-edit/music.py`, `scripts/quick-edit/story_io.py`, `scripts/quick-edit/syncnet_fetch.py`, `scripts/velib/character_library.py`, `scripts/velib/clone_voice.py`, `scripts/velib/codex_route.py`, `scripts/velib/depth.py`, `scripts/velib/designlock.py`, `scripts/velib/faceflags.py`, `scripts/velib/fonts.py`, `scripts/velib/matte.py`, `scripts/velib/matte_pod.py`, `scripts/velib/maxine_pod.py`, `scripts/velib/sfx.py`, `scripts/rotate-runner-signing-key.ts` |

What this cannot stop: a person who drags a file into Drive or a platform by hand, and a program that calls the engine's upload
address itself. Neither passes through this repository's scripts.

### What a refusal means

| It says | Do this |
|---|---|
| `mark outside 34,0 to 1046,1350` | The page overflowed. It should not happen in this look: the words give way first. Keep the folder from `--review-dir` and report it with the facts |
| `the headline is too long for this cover: its smallest line would be 79 px tall and the floor is 90 px` | The message names the field that holds this cover's headline. On YouTube and Substack it is `image_led.wide_headline.<format>`; on the tall covers and slide one it is `thumbs.headline` (or `cover.headline`, when the figure takes its headline from there). Put a shorter headline Krish approved in that field |
| `"PAID?" fills 59% of the width and the least is 85%` | Name the company with its logo in `cover.rows`, or use a longer headline |
| `name the clause to highlight` | Set `image_led.proof_mark` (or the slide's `quote.mark`) to a few words of the quote |
| `covers 80% of the quote and the most is 60%` | Mark fewer words |
| `The quote is 88 characters and a wide cover takes 70` | Set `image_led.proof_quote_wide` to a shorter run of the same words |
| `this piece records none` (no source's own words) | Record `image_led.proof_quote`, word for word, with `proof_caption`. Never a description of the page |
| `names no source of the piece`, `a number with no source` | Add the source to `sources` and name its key |
| `is not one the source's own entry gives`, `leaves out the date the source's own entry gives`, `names no publisher` | The outlet or the date printed is not the one in `sources`. Open the page: write the line from the entry, or correct the entry if the page says otherwise |
| `This series needs a coloured photograph for a number cover` | A photograph with strong colour, or the source's words for an evidence cover |
| `cannot fill its box here with the whole of its subject in view` | Mark the smallest part of the photograph that must be seen, bring the file at the size the message names, record the object cut out of it as its `cutout`, or choose another picture. Nothing is painted round a photograph to make it fit |
| `does not say what must be seen in it` | Give the picture's record its `subject` box: see Photographs |
| `is too small for this cover` | Get the cut-out at the size the message names. No picture is enlarged |
| `was not cut clean` | Its edge still holds the ground it was cut from, or a scrap of it lies beside the object. Cut it again from the original at full size |
| `160 px busy` | The line prints the number, the limit and the cure. A calmer photograph or another part of it (`positions`). On an evidence cover there is no photograph: on YouTube a shorter headline or a shorter `proof_quote_wide`. On a page of company marks, fewer marks (`image_led.logo_names`) or a shorter headline |
| `160 px light` | A photograph with some white in it |
| `160 px colour`, `160 px contrast` | A more colourful, or a plainer, photograph |
| `No licence is on record`, `The licence of the photograph ...` | See Photographs |
| `The tall covers need a figure or the source's own words` | Add `image_led.figure` (its value, caption and source), or `image_led.proof_quote` with its source |
| `The last published piece used the receipt cover on its tall covers` | The look never repeats a cover two pieces running: add the other kind, a figure or a quote, as the message says |
| `leaves out "DeepSeek", which says who or what the line of our own test is about` | Print the name on that page, or quote the whole line |
| `and the published headline goes on` | The shorter headline claims more than the published one. Use the published words |
| `the line under it does not name who is speaking` | Record who said it in `image_led.proof_by` or `quote.by`, and name them in the line under the quote |
| `who said this, and the line under the quote is` | The record names the speaker and the cover does not: put the name first in `proof_caption`, or in the slide's `source` |
| `which NASA does not say of it` | Write `NASA media usage guidelines` in `license` |
| `Whoever sees the cover small reads it as Disney's` | The picture or the mark is one company's and the figure is another's. Use a figure about the first, or put the second in the large words |
| `has a `got` that is not` | Write who read the page, how and on which day, as in "How the words were got" |
| `This quote will not set evenly` | Choose a shorter or longer run of the source's words: `proof_quote_wide` on the wide covers, `cover.proof` on the tall ones, the slide's `quote` on a slide |
| `overflows at the smallest size (52 px)` | The message names the field, its length and how many characters the room holds: shorten that field to it |
| `draws a mark in one ink` | The message names the company's one-colour logo file: put that one in the piece |
| `sets a second colour inside its own shape` | The logo would print as a blank shape. Use the company's one-colour file, or leave the mark out |
| `only names the companies whose logos stand under it` | Take the line off, or say something about them the logos do not |
| `Tried on this slide, and it stands` | Every cure a slide's refusal gives was drawn first and stands. When none does, it says so: give the words another slide |
| `the labels of the scale run into each other` | Use a shorter `data.whole.unit` |
| `needs its whole named in full` | Write `data.whole` with `words`, `number` and `unit`, or leave the bar out |
| `label is gone` | The unit stands in `data.whole.unit`, so the scale and the words cannot differ |
| `no reader has answered this card` | Open its link, read the sentence, and answer it ("When a person answers", above) |
| `names ..., and no source of the piece does` | Record the source's sentence that names it in that source's `facts`, or leave the name out |
| `stands in for the page` | Record the address of the page itself |
| `a sitting needs a person at a keyboard` | Run it in a terminal, or answer one card with `--answer` |
| `was drawn before its cards were kept`, `is not a picture its receipts ... drew`, `its receipt is not beside it`, `prints other claims than its receipt lists` | Draw the set again in this look, and file the files it wrote |
| `the source's sentence says 2023` | Print the year the recorded sentence gives, or record the sentence that gives this one |
| `is drawn solid over 80.0% of its length`, `is a drawn shape that is not a bar with its number` | An article figure draws bars with their numbers and nothing else: take out the style or the shape |
| `and no sentence the piece records says so` | Record the source's whole sentence that gives the number, or print the number on record. A number of our own goes in `our_numbers` |
| `is the publication's own test and leaves out` | Record the test whole: "Our own test as a source", above |
| `does not say 3 of 6, and says 3 of 60` | Print both numbers as the source has them |
| `the dated line sets its dates at equal steps` | Use the spacing the message gives, or say "Not to scale" on the figure |
| `opens on the number the story turns on` | A story with no number runs as `--set piece-words-nb` |
| `date is "13 November 2026"`, `thumbs is missing`, `sources.s1 needs` | Every field that is missing or in another shape is listed in one run: write each as its line shows |
| `so a reader could not tell what the bar is a share of` | Say the share in the slide's words. A rise, a fall or a change is none: leave `data.whole` out, and the number is set large |
| `states no figure` | The number a slide draws is the first figure of its own headline |
| `cannot be read in full as an amount` | Write the number, its multiplier and its unit: `60 trillion`, `$2.7 billion`, `31%` |
| `its source's recorded entry says` | Open the page and correct whichever is wrong, the figure or the entry |
| `no whole sentence is on record` | Open the page, copy the sentence the quote is from, word for word, into `image_led.proof_sentence` or `quote.sentence` |
| `starts or ends inside a word` | Cut the quote between words |
| `cut_confirmed` | The cut leaves out a word that limits or reverses the sentence. Quote it whole, or have a person read both and confirm that exact cut |
| `A deck shows each picture once` | Use another picture on one of the two slides, or none |
| `numbered slides count up by one` | Number the slides 1, 2, 3 out of one whole |
| `the counter outweighs the headline` | Shorten the headline, so it is set larger |
| `is one day to one reader and another to the next` | Write the date as `9 April 2026` or `2026-04-09` |
| `has other words beside the licence's own name` | Settle the licence on the picture's own page and write its name alone, or use another picture |
| `the mark is Meta's and the words beside it name Google` | Use that company's mark, or none |
| `is one solid block` | The logo file has a background. Use one on a clear ground |
| `has no "..."` (a letter) | Neither typeface has that character: spell the word in Latin letters |
| `The letters of ... touch ...` | An accent or a tail has no room: break the line elsewhere (`image_led.breaks`), or shorten it |
| `which he never says in this cut` | The landing states a figure the take does not. Use one he says, in the same unit |
| `has no logo file in the piece` | Put the file at that path, or a line in `logos/SAME-AS.txt` |
| `the Grammys logo has lettering too small to read` | Use the company's symbol |
| `outside the safe box`, `the words do not fit the page` | Shorten that slide's words |
| `picture on 9% of the card` | Give the slide its picture, its bars or its logos |
| `an empty band`, `% of the rows in the safe box are empty` | The message ends with what to change: a why slide takes a line of body text, a picture or one company in place of several; the evidence slide a shorter or longer run of the source, or a headline long enough for two lines; the number slide a longer support line or its source line |
| `signed frames` | This machine draws the two signed endings differently, as every cloud machine does. Make the carousel on the home computer where they match, above |
| `give the deck for this piece` | The deck's `piece` is not the path you gave, which a copied deck always shows: the message prints both paths, so change the deck's `piece` line |

## The switch

`scripts/look.py` is the one resolver. In order: the look asked for by name (`--look news-bill`, `--look v5`, or
`--legacy`); the look the piece states (`"look"` in its `cover-facts.json`, `style.look` in its spec); the look its receipts record,
a receipt or spec with no look being v5; v5 for a piece whose own date is before 28 December 2026; else the default in
`config/look.json`. Two records of one piece that disagree are refused, and so is a name that contradicts the piece: the
message prints the command that changes the whole piece. A new video spec names its look (`style.look`, asked by `ve lint`);
a signed spec that names none is v5 and draws as it was signed.

At the hand-off (`scripts/post-pack/piece_manifest.py`) every still picture needs the receipt of the look it is drawn in. A v5
piece whose receipts are not on the machine says `"look": "v5"` in SPEC, a SPEC with no declared look or News Bill receipt checked before 28 December 2026 is v5, and a piece that holds pictures of both looks is refused.
The one pair it takes is a News Bill piece with a cover with his face. That file must be recorded as one by `make_covers.py`, for this piece, under its own asset name, and
every channel it is the cover of must be one the plan gives it. On YouTube the piece's own `thumb_wide` must be there as the other arm.

## The faces

- Anton 400, capitals, headlines only: `assets/fonts/makeyourmindup/Anton-Regular.ttf` (`OFL-Anton.txt`).
- Epunda Slab, variable 300 to 900: `assets/fonts/makeyourmindup/EpundaSlab-Variable.ttf`, the full upstream
  google/fonts file (it has the arrow, the pound and euro signs and the accented Latin), SIL OFL 1.1
  (`OFL-Epunda-Slab.txt`). Registered as role `slab` in `config/ve/fonts.json` and as `MYMU Epunda Slab` in the
  renderer (`apps/renderer/src/house/fonts.css`).

The v5 faces stay in the repository for v5 redraws and for the covers with his face, which stay on v5 until he
approves a picture of one. `font-rule.json` therefore still lists both of its entries.

## Covers and thumbnails

`python scripts/covers/make_covers.py <piece> --out <folder>` draws the usual set (YouTube
1280x720, Substack 1800x1200, vertical and tall 1080x1920, the carousel's first slide 1080x1350) under the usual
names, with the usual `covers.json`, which also records `look` (an older piece's v5 receipt has no `look` key and is what it was). The builder is `scripts/covers/news_bill.py`;
its layouts, stylesheet and fit are in `scripts/covers/templates/news-bill/`. The v5 templates are untouched, and a
v5 set is byte for byte what it was.

### The two-sheet covers

The Substack cover is a page of two flat sheets at 1800x1200, the design and shape of the 51 covers that went live on home.makeyourmindup.ai on 28
December 2026 (krishanraja/makeyourmindup, `apps/cover/substack-kit/look/LOOK.md`), because it stands among them. It is drawn here, by
`scripts/covers/bill_sheets.py` and the `sheets-*.html` templates. The sheets meet at the series' own edge: a torn receipt for follow.the.money, a
lifted lid for under.the.hood, a platform gap for mind.the.gap. The headline stands on the first sheet. The second shows the first of these the piece has:

1. **A person the story is about** (`image_led.person`): a photograph from Wikimedia Commons with `own_story` true, `company_accusation` false, its
   licence, and `subject` round the face. The name and the credit are printed. The piece must name them, or their company, which is then a doubt on the card.
2. **A framed piece of the real source** (`image_led.proof_capture`, or `cover.proof.image`), once somebody has looked and set `proof_photo_free`.
   `proof_shows` holds every word that can be read in it, and the outlet and date stand under it. `"source_frame": true` takes the piece from the page itself.
3. **The companies' marks** (`cover.rows`), all of those the headline names. A headline that names none takes the listed ones, each a doubt on
   the card. Refused: a company the piece never names, one the headline names that is not listed, and one with no logo file. Four at the most.
4. The piece's own licensed still, and last of all the headline alone between two rules.

A `note` says why anything the piece records is not shown. What a maker may set under `image_led`: `sheets` (two of butter, coral, lilac, mint and
cream, the headline's first; one of the two is butter, mint or cream, or the cover is too dark at 160 px), `flip` (the second sheet on the left),
`substack_ground` (person, source, marks, photo or headline), and `substack_post` ("video" or "article"). With no `sheets` the first is the
series colour, or the next where the last published piece (`previous_published`) had that one. A video post keeps its words and marks clear of Substack's play button and
running time. An article may split its headline over the edge at its last sentence. Marks and words step down in size only where the 160 px gate finds the page too busy.

A piece with no picture has the marks page on YouTube (after its quote, where it has one that fills the page), on the tall cover and on slide one as well.

What a builder needs to know:

- **The bill.** Each headline line is an HTML block in Anton, scaled until its ink fills the measure
  (`bill-fit.js`). The ink is read from pixels, so a line starts on the margin and ends on it. `data-max` caps a
  capital's height, `data-min` refuses a headline too long for the cover, `data-wrap` breaks one sentence into
  balanced lines. Words and capitals: the piece's own lines, upper-cased by the stylesheet, never retyped.
- **Safe areas.** A bill line reports the box of its own ink, where v5 reports the taller box a browser keeps
  around a line of type. `tests/news_bill_covers_browser_test.py` proves from the drawn pixels that no ink lies
  outside a reported box and no box is larger than its ink. The limits themselves (vertical words y 330 to 1180,
  carousel x 34 to 1046) are `make_covers.safe_area`, unchanged.
- **Every crop of the Substack cover holds in this look.** Words, marks, a face and a framed source sit inside x 72 to 1728 and y 162 to 1038
  (`bill_sheets.SAFE`), and anything outside holds the set. v5 keeps its 1200x630 cover and only measures its 3:2 crop.
- **A YouTube cover is one of these pages, picked by what fills it and never by the date** (`cover_facts.pick`,
  `news_bill.wide_layouts`, `make_covers.bill_page`):
  1. **The picture page**, whenever the piece has a picture for its wide covers. It has two layouts, `full` (the picture across the
     cover over the words) and `side` (words and picture beside each other); the first that fits and passes the 160 px gate is kept.
     A picture is given up only for a page that is refused, never because a line of the headline could break better.
  2. **The quote page**, when there is no such picture: the source's words across the full width over the headline's band. It is drawn only where
     its shortest line fills 85% of the measure and its lines fill half of the band (`make_covers.ACROSS`, `FILLED`).
  3. **The marks page**, when neither will do and the piece names a company whose mark is on file (above).
  4. **The headline page**, when nothing else will do: the headline alone on the series colour, as large as the gate lets it be, the series and its date small under it.
     Two lines that run from edge to edge are over the gate's `busy` limit, so the maker draws the largest size that passes, and there is ground round it.

  A `note` says which page was passed over and why. The quote beside its headline, one more page until 28 December, is gone: short lines left blank cream round it.
- **A source is named only where the cover carries what it says**: its figure, its quote or its fact. Under our own headline alone stands the
  series and its date ("mind.the.gap, 6 November 2026"), on the headline page and on a strip of paper beside a photograph. "Source: AI for
  Mortals" once stood under a headline that said "I tested both". An object cut out on cream takes no line.
- **Evidence is the source's own words, set in type.** `cover_facts.source_quote`: `image_led.proof_quote`, else
  the proof's `alt` when it is written `<proof_caption>: <the source's line>`. A page that is only described has no
  evidence or receipt cover in this look, and the next family is picked. `image_led.proof_mark` names the clause
  that takes the solid block: words from the quote, always given, 60% of it at most. The block covers a full stop or a
  quote mark that follows the clause.
- **Every quote stands in quotation marks, whole or cut**, on every cover and slide. A quote that says "we", "I" or "our" names who is speaking in
  the line under it: record the name in `image_led.proof_by` (`quote.by` on a slide). Without it the set is refused, and so is any quote whose
  speaker is on record and not in that line. A long line takes two lines on a tall cover.
- **A cut quote opens with dots** (`news_bill.cuts`): where the piece took a run out of a sentence, and where the recorded
  sentence itself starts in the middle.
- **A quote on one line stands at 84 px or more on a wide cover.** A smaller one takes two larger lines where the
  headline leaves room for them, so it can still be read as a stamp.
- **The one cover with a face in this look is the Substack one**, of a person the story is about. The portrait family is never picked and `news_bill.document` refuses it. A cover with his face is drawn in v5 beside the set ("Which look a piece takes").
- **The mark** is the locked one-line mark exactly as it is, cream and mint, and it always stands on a band of ink
  (`news_bill.wordmark`; the floor's "the wordmark on ink", his words of 24 Nov 2026). It is never recoloured and never
  set on a series colour. No Substack cover carries one, the quote cover included (Krish, 3 Dec 2026). On YouTube it stands on
  the left margin of the foot on every cover, clear of the length badge, so covers side by side read as one set.

- **Line breaks are chosen.** `data-wrap` tries every way to break the words and keeps the one whose lines fill the
  measure, fill the height, and break where the sentence does: after a comma or a full stop when both lines stay over
  their floor, never between "your" and its noun, never after "the", "to" or "No.". `image_led.breaks.<format>`
  overrides it. A line within 10% of the measure is set over its cap so it lands on it; on a slide whose cap the cover's own
  headline sets, it is held at the cap and its letters are opened a hair instead. A line that would stop between 75% and 90%
  is set at 74%, so it reads as a short line and not as a miss. `data-tall` prefers more, taller lines when a slide has a page to fill.
- **Slab text as a justified column.** `data-flush` sets a block of Epunda Slab so every line, the last included, fills
  the measure, growing a short line by up to 6% and its spaces by up to 0.11 em. Where the words cannot do that it
  sets balanced lines (centred on a slide, from the left on a cover) and never leaves one word on the last line. The wide covers, the tall
  covers and the evidence slide all break a quote here: the highlighted clause stays on one line whenever it fits one, no
  line but the last is under 60% of the measure, and the type steps down before either rule gives way. Where nothing keeps the clause on one line, its
  block turns once over two lines: a true quote is never refused for its highlight. The marks a quote stands in are left out when its lines are measured.
- **Quotes are the printer's.** `news_bill.typeset` sets curly quotes and apostrophes at drawing time. The words the
  piece records are not changed.
- **The largest size that passes.** Words under a bill start as large as their box allows; where that is too busy at
  stamp size, `news_bill.leaner` steps them down to the template's own floor and `make_covers.py` keeps the first size
  that passes. A bill never shrinks for this.
- **YouTube's length badge.** In this look nothing may sit right of x 1080 and below y 630, where YouTube prints the
  video's length (`make_covers.safe_area`, on with the crop holds; v5 is as it was).
- **The picture on a tall cover.** The words stand first, from y 338, the ink strip under them, and the picture has everything from
  there to the foot. The strip over the words is flat series colour: the platforms' own bars cover it. The other way up, the
  picture over the words, was drawn for six real pieces on 28 December and dropped. A phone's profile grid shows only y 240 to 1680,
  which cut that picture away and left 700 px of empty colour under the words, and the longest headline did not fit.
- **A short headline gives its room to the picture.** On the tall covers and the carousel's first slide the headline keeps its size and the
  picture takes what is left (`data-keep`).
- **A quote fills its band.** It is set to the room. Where that is too busy at 160 px the maker draws the other page and keeps the
  one the quote fills better, and the receipt's `passed_over` says so. No line of a quote of five words or more
  holds one word, and a wide cover's quote takes four lines at most.
  **Nothing in the picture is cut through the middle** (the floor's "every element whole"): give a wide cover a part of the
  picture that fits whole, a sign's name and not half its symbol, and render again, because another crop has another `busy` score.

### How the layouts differ from the pictures he approved, and why

The 160 px gate's `busy` limit is 0.42 and nothing was loosened. As drawn, the approved YouTube number cover measured
0.510, the Substack evidence cover 0.433 and the carousel cover 0.492; the vertical figure put its words outside the
Reels safe box. Redrawn on 26 December with a calm picture (one sign against trees, in place of an aerial view of a
campus), the approved compositions pass:

| Cover | Approved picture | Drawn here | Why |
|---|---|---|---|
| YouTube number | photo band, the figure on one line, caption and mark on the series colour | the same, with the caption and the mark on an ink strip; an object, or a photograph whose words need two lines, stands beside the words at the cover's full height | the ink strip takes the bottom edge out of the `busy` count; the mark stops clear of the length badge |
| Substack | (not pictured) | the two-sheet cover, no wordmark | the 51 covers live since 28 Dec 2026; his ruling of 3 Dec 2026 |
| Evidence, YouTube | cream band with the quote, the bill under it, source and mark at the foot | the same with the source on an ink strip, and only where the quote fills it; otherwise the marks, or the headline alone | blank cream round a short quote read as an unfinished page |
| Object, YouTube | (pictured only with his face, so not approved) | the photograph across the top and one line under it, or the object whole beside the words | one picture and one line |
| Vertical figure | photo on top, words to y 1750 | the words on the series colour inside y 330 to 1180, the date and the mark on an ink band, and the picture from there to the foot | the profile grid and Reels chrome cover the rest, and the grid would cut a picture at the top away |
| Vertical and carousel receipt | (pictured only with his face) | the headline, the quote on a cream band, the source, the mark on an ink band, and the photo | the approved evidence cover, set tall |
| Carousel | headline, dek, one-line mark, one object at the foot | the headline, the figure and its caption, the photo, the mark on an ink band at the foot | the same order; a roundup and a how-to put the photo first (`news_bill.photo_first`), because their slides open on a headline at the top and a cover must not |

A cover can still hold on `busy` when its words are long or its photo is busy: the gate is doing its job, and the
receipt says which file failed. **Choose a calm picture**: one subject, plain round its edges. The pictures a piece
supplies also decide `light` on coral and lilac, whose own luminance is under the gate's floor, and `colour` on lilac.

## Carousels

`python3 scripts/carousel_make.py <piece> --set piece --deck DECK.json --out <folder>` is still
the one route. In this look `--set piece` is drawn as `piece-nb`, `good-news` as `good-news-nb` and `how-to` as
`how-to-nb`; the deck names that twin set and its `carousel-nb-*` templates. **A story with no number** has its own order,
`--set piece-words-nb`: `carousel-nb-document`, then `carousel-nb-why` three times, the same six slides and
the same templates. Its slide 2 stands alone, so its headline names its subject. Nobody has to find a number to have a
carousel. The sets Krish was shown no picture of
(simple advice, explainer, quiz, meme) have no twin and are refused by name in this look, with the command that draws the whole piece in v5.

Where it lives. The templates, their stylesheet and their registry are `docs/ve/cards/library/news-bill/`, a folder
the v5 renderer never reads: `library.json`, `library.html` and `lock.json` are untouched, so the two locked endings
cannot move. `scripts/carousel_format.py` reads that registry with `library.json` as one (no name is shared), the
twins, the second order and the look's own rows are in `config/carousel-format.json` (`sets`, `set_slides`, `library_slots`, `looks`)
and `config/asset-routes.json` (`commands.carousel.looks`), and `scripts/library/bill_carousel.py` draws the slides
with the covers' own `bill.css` and `bill-fit.js`. Every template is status `proposed`.

**A carousel ships only from a machine that draws the two signed endings exactly** (one home computer does, no cloud machine does). The v5 renderer checks the signed
frames before any carousel; `carousel_make.py` runs the same check (`render.py --check-locks`) before it draws in
this look, and stops at "signed frames" when it fails. `make_piece.py` alone draws the slides for
review and gives them no receipt, and a carousel without a passing receipt cannot be approved.

What the piece supplies, in `cover-facts.json` under `library` (nothing is invented, no template carries a word):

- `order`: the inside templates in order, the set's own list repeated whole.
- `<template id>`: its slots. A template used twice takes a list, one object for each use.
- Evidence (`carousel-nb-document`, `carousel-nb-howto-step`): the piece's checked proof as covers set it
  (`cover_facts.source_quote`, the clause in `image_led.proof_mark`), or the slide's own
  `quote: {"words", "source", "mark"}`. The source must be one of the piece's `sources`, and the mark is always given.
- Bars (`data: {"rows": [{"n", "label"}], "of", "source"}`): one block is one real unit, 60 blocks at most, and a
  percentage is drawn out of 100 ("Bars", above). The source must be one of the piece's sources, and each number must be
  one the slide's own words state. A number with no source is refused, and so is one the words do not say.
- The meter on a why slide (`why: {"n", "of"}`) is which why of the piece's ladder this is. A piece with no ladder
  in its facts gets the slide's place among this carousel's why slides (1 of 2, 2 of 2).
  The number ends on the foot of its blocks and on the right margin. Under short words the band stops growing at 686 px,
  the words take the rest, and a headline that could stand on one line takes two larger ones.
  Every numbered slide of a set draws its meter and number at one size (`bill_carousel._level`): a second reason twice the
  size of the first reads as twice the reason. Where no one size suits them all, a `look at this` line names what to add.
- **A slide may be turned over.** A front cover may not look like the slides after it. When it does, the maker draws the quote's slide with its headline on top, or a
  reason's picture over its words, as few as put them apart (`turned` in `bill_carousel.draw`). A one-line headline on the first slide is broken over two larger lines where those pass.
- `mark` on a slide: the words of its support line that take the heavier weight.
- Pictures (`images.<template id>.<slot>.src`): the story's own, never a sample, each with its `subject` (see Photographs). An object cut out on
  nothing (a PNG with a clear ground) stands on the slide's flat colour in place of a photograph to the edges.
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

`python3 scripts/edition/edition.py render <draft.json> --out <page.html>` draws the page he approves
the Saturday edition from in this look (`scripts/edition/template.py`, approved from the picture email-weekly-edition), for an
edition dated from 28 December 2026. `config/weekly-edition.json` `template.approved` lets it be drawn and does nothing else: it
sends, files and approves nothing. An older edition stays the plain preview, and `--look v5` draws the plain one for any week.
**The unattended Friday job draws the plain one, by name**: the page's headings are a card that a named person answers before it is filed, and
nobody is there to answer it. A session with a person there draws this page, answers the card and files it.

**Substack sends a plainer email, and the page says so above the edition.** Our HTML never reaches an inbox: Growth's
step types the approved words into Substack's own editor, which sets them in its type on a white page. The words, links
and pictures readers get are these; the coloured bands, Anton and Epunda Slab are not.

- Every word is the package's own or one the plain preview already prints. Headlines are real text, sized from Anton's
  own widths so the breaks chosen at 600 px hold on a phone. One that would stand under 32 px is refused with the word that
  is too long, and so is a letter the typefaces do not hold.
- Monday is butter, Wednesday lilac, Friday coral, the series colours; every other section is cream, the opener mint
  under the locked mark on a band of ink, the foot ink. A contents line that opens on a day ("Monday: ...") takes that day's row.
- A piece with a figure or a photograph (`figure`) shows it alone under the headline. A piece with only its `cover` opens
  on the cover, across the whole column, its words on the page's own 32 px edge (every Substack cover keeps its words in
  the middle 944 px of 1200, so nothing that says anything runs off). The headline is then not set a second time: where
  the cover's description says the title, word for word or as its own question, the title is on the page for a screen reader only, and where it words it another
  way the title stands small under the cover. The cover stands under a 2 px ink rule, so
  a quote reads as a picture and not as body text. A cover drawn in the old look sits there like a visitor, so the look
  belongs to an edition whose pieces were made in it.
- The fonts are latin subsets inside the page (`assets/fonts/makeyourmindup/*-latin.woff2`). The board's preview policy
  allows fonts from the page's own bytes for this (`font-src data:`) and still allows nothing that runs or fetches. It
  does so only for a page whose head says it was drawn in this look (`previewPolicy` in `_edition.ts`); every other
  preview is served under the policy it always had.
- `tests/edition_look_test.py` holds all of this.

## In a cut

`style.look: "news-bill"` in the spec, and only that, gives a cut this look (`ve lint` asks every new spec to name its look): its quiet caption (`news-bill-quiet`) and its
landing card. The caption belongs to the look, so a spec that names it without the look is refused by `ve lint` and by
compile. The landing (`LandingCard.tsx`, `billLandingLayout`) is a band of the series colour across the frame with the open
question as a bill. On the tall frame its words keep to x 100 to 860 and end by y 1320, clear of every button and caption
in `config/channel-safe-zones.json`. The band stands over his hair or at least 80 px under his chin, by the beat's own face
box. That box stops near his hairline, so over his head the band leaves a fifth of the box's height clear. Where little
room is left over his hair the question's lines are set to one narrower width, so they still make a block with two straight
sides. On his 29 November take the band has 297 px over his hair, and "What would you count instead?" is two lines of 633 px
in a measure of 760, over a `shows` line of 44 px. Filling the whole measure there would mean a smaller `shows` line or a
band on his hair, and neither limit moves. The landing states no figure he does not say in the cut, in every part: its
number, its multiplier, its currency and what it counts. The picture he approved put its words under Instagram's caption
and its band on his chin.

## Article figures and the private review pages

- **Figures.** A figure in this look links `scripts/pages/figure-news-bill.css` in place of `figure.css` and names its
  series colour on the page (`<html class="coral">`; butter, lilac, coral or mint). Same class names, same 1200 px page,
  same checks and same renderer (`node scripts/pages/render_figure.mjs`). The headline is a bill on a band of the series
  colour, the page is cream, columns stand under an ink rule in place of rounded cards, and what got better takes the solid
  block. **A bar states its number and its whole on itself**, and one sentence of the article says that the one is a share of
  the other. Solid ink is that number, and both parts are named under it:
  `<div class="bar" data-figure="31%" data-whole="100%" data-of="searches"><i style="width:31%"></i></div>` and
  `<div class="parts"><span>opened a result</span><span>did not</span></div>`. A count adds `data-unit`. **A rise, a fall or a
  change never takes a bar**: "30% fewer queries" is set large with none. `figure_check.py` refuses a bar without its fields,
  a number the article does not give in every part and a letter the typefaces do not hold. `render_figure.mjs` measures each
  bar in the picture it drew against its number, refuses any other drawn shape, and keeps the figure's cards beside the PNG
  (`<name>.png.bill-cards.json`), which are answered like a cover's. A figure already drawn with `figure.css` is not touched. `render_figure.mjs` measures the words
  of a News Bill figure once its typefaces are loaded, and refuses a number that runs past the page's margin, naming it and by how many px. A figure that also goes in the
  Saturday email is shown at under a third of its width on a phone: name `phone` on the page (`<html class="lilac phone">`)
  and no line is set under 46 px, which is 13 px there.
- **Review pages.** A carousel or a pack made in this look is reviewed in it: `scripts/carousel_review.py` reads the
  look from the deck's set, `scripts/post-pack/pack_review.py` from the pack's `covers.json`. The pages, controls and
  words are the same; `pack_review_news_bill.css` is laid over `pack_review.css`.
- **Not done, on purpose:** the content calendar's mocks, the channel kit and the quick-edit fallback stay on v5.
  They are listed here so nobody reports them as a fault.

## What his word of 28 December changed, and what is still his

Items 1 to 3 are done (Ruling, Krish, 2026-12-28: "put everything live"). Items 4 to 8 are as they were: nothing below them is
decided or edited here, and each needs his own typed words, recorded in the commit body as a ruling.

1. **Done: the look is the default.** `config/look.json`; the edition's page (`config/weekly-edition.json`); the recommended
   caption of a new piece (`config/caption-themes.json`, offered by `_style.ts` only on a piece in this look); and rows in
   `config/retired-styles.json` (kind `default_look`) for the v5 covers and slides it replaces, which still draw older pieces and any piece that asks by name.
2. **Done: the type rulings name this look.** `brand_book_type`, `covers_stop_scroll` and `wordmark_placement`, and the three
   Fraunces-on-carousels standards, say what a new piece takes and keep their old words for a v5 piece (`config/floor-rulings.json`,
   which `scripts/floor_rulings.py` applies over the floor; `config/rejection-floor.json` is not edited by hand). Captions
   in Outfit (1 December) stay the rule of a v5 cut; a News Bill cut takes Epunda Slab. Nothing else on the floor moved.
3. **Done: the days' colours in the edition** are the picture's: Monday butter, Wednesday lilac, Friday coral.
   `config/brand-palette.json` keeps coral, butter and lilac for a climb in a video.
4. **Each `carousel-nb-*` template by name**, so it can be locked. And the takeaway in mint, where his picture showed
   the series colour; and a how-to step showing the source's words in type, where his format asks for the real
   screenshot (`config/carousel-format.json`, `looks.news-bill.how_to`).
5. **The carousel hold.** The two signed endings differ when drawn on Linux, on main and here alike, so no cloud machine can make a
   carousel in any look. On one of Krish's two home computers (Windows 11 on an ARM64 processor) both match since 28 December 2026, and the crash that
   stopped slides there is fixed: five standard v5 slides with sample words were drawn there, and no full carousel of a real story yet. What was measured (`LOCK-MISMATCH-LINUX.md`): the frames already differ before any
   video encoding; the opening frames hold no type, so the fonts are not the cause there; six browser versions draw those
   frames to the same pixels, so the version is not either; and nothing committed to the Library since draws anything
   else, so the design did not change. What is left is how the graphics
   card paints the faint grain. The cure for the cloud is to draw the two endings in one named
   environment and have him approve those frames again, by the steps in `LOCKING.md`. The lock itself stays an exact match.
6. **Covers with his face.** He was shown one in this look and it is not in the approved set, so those covers are v5 beside the
   piece's own. The v5 one is new and he has not seen it. The question for him is what his face looks like in the News Bill.
7. **The left edge of the inside slides.** Covers set their words from the left; inside slides are centred, because
   `config/carousel-layout.json` (his ruling of 15 Nov 2026) holds the centre of every line within 24 px of the middle.
   The slides now choose breaks whose lines reach both edges, where the two look the same, but a short quote line still
   steps in on both sides. The question for him is whether that rule applies to this look. Until he answers it stands.
8. **The mark on ink or on the colour.** The pictures he approved set the mark in one ink straight on coral and mint.
   His written rule ("the wordmark on ink", 24 Nov 2026) still stands, so the mark is drawn as it is on a band of ink.
   If he prefers the pictures, he says so and the band goes from the vertical and carousel covers and the edition's head.
