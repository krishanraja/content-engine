# Brain Food, format 2: how to write each section

Ruling (Krish, 2026-12-02): "Go but switch over now", on the redesign filed that day in the research library
(`brain-food-redesign-2026-12-02`, on the Saturday card of the week of 30 Nov). The package is
`content-engine-edition/2`; every number below is a row in `config/weekly-edition.json`, which wins if they ever differ.

The unit is **a question with its evidence**, not an item. His pieces are the spine the week's evidence hangs from.
The edition is 800 to 1,100 words, three to five pictures, about five minutes to read.

## The order of work

1. **Find the question first.** Read the week's live pieces in `gathered.json` (their idea, thesis and body), then the
   candidates. Write down two or three candidate questions, each anchored in one of the week's pieces, with the
   candidates that would answer each. Choose by how well the question fits the pieces and how well the evidence answers
   it, never by how loud a news story was, and never by what Krish approved before (the anti-echo rule).
2. **Choose the question's evidence** (up to four items), then fill the clusters from what is left, then pick the week's
   numbers.
3. Check every claim against its primary source (step 4 of the skill), then write.

If no question honestly links a piece to the week's news, the question is the strongest piece's own question, with
one news item or none as evidence. A forced link reads worse than none.

## Each section

- **`opener`** (`text`, `signed`): two to five sentences, at most 90 words. One concrete moment from the week, a fact or a
  quote with who said or produced it, that raises the week's question. `signed` is true only when the words are
  Krish's own, given by him (his ruling of 26 Nov 2026: his handwritten opener and signed footnote are the one
  exception to the no-names rule; growth `docs/V5-REBRAND.md` section 3). Use his words verbatim. When he has not given
  them by the Friday run, write the publication's "we", set `signed` false, and the edition still waits for his press.
  His name, signature, headshot, krishraja.com and the mindmake.co line are never in the package: the Substack step
  places them from his private files.
- **`contents`** (`lines`): three to six lines, one a section, each saying what the reader will know or be able to tell.
- **`thread`** (`question`, `paragraphs`, `pieces`, `evidence`, `figure`): the week's question as its heading (at most 110
  characters, ending in a question mark), then 220 to 400 words in short paragraphs, in this order:
  1. the everyday version of the question, which the reader recognises before any study or deal is named;
  2. the claim, saying how many sources back it;
  3. the evidence: what was done or agreed, what happened, then the name for it, each with its date ("on Tuesday") and
     its numbers, each number with who produced it;
  4. where it runs through his pieces, by day ("Monday's piece shows...");
  5. the complication or counterweight: a caveat stated as a fact ("the tests used a small model"), or a news item that
     contradicts one of his pieces, placed next to it;
  6. what is still unknown, ending on an open question. Never advice, a lesson or what the reader should conclude:
     the no-preaching veto blocks it.
  `pieces` names the day of every piece it runs through (at least one). `evidence` holds each news item it uses, with
  its source fields (the skill's step 4). `figure` is one picture that makes the question's one point, or null.
- **`piece`**, one per live piece, in day order (`label`, `title`, `summary`, `url`, `video_url`, `cover`, `figure`): as
  before, with a summary of 60 to 110 words that opens on a scenario the reader has lived, says what the piece finds
  without giving away its landing, and leaves the landing for the piece. `figure` is the piece's own best figure from
  its live page (its diagram or chart, never a picture from anywhere else), or null; the cover is still required.
- **`numbers`** (`items`, `counts`, `card`): up to four numbers from the week's checked stories, chosen for who got paid
  or what it cost (a deal size, a payout, a price), each an item with `figure` (the number as it reads, "£40", "9 of
  31") and its source fields; the figure's digits must be in the quote. At most 130 words. `counts` is copied from
  `gathered.json` `week_counts`, never counted by hand. `card` is a v5 Library render of the numbers, or null; every
  figure is also in the words. A share price goes in only when a company moved sharply on an AI story that is already in the
  edition, with its producer named (a creative company before the 4 Dec ruling widened the reader to business leaders
  broadly).
- **`news`** (`groups`): optional. One to four groups, each headed by a question that two or three related stories
  answer, at most three items a group, every item one to three sentences with its source fields, and a caveat where the
  source is thin. The good-news group, "Good news", comes last, at most two items. Leave the section out in a week with
  no story that survives the source check.
- **`save_url`**, on every piece section and every news item: copied exactly from its row in `gathered.json`. It opens
  makeyourmindup.ai with that story saved. A good-news story has none, so leave it out there; the check refuses any other
  gap.
- **`pass_it_on`** and **`close`**: as before.

## Pictures

A picture makes one point. It is a piece's own figure from its live page, or a v5 Library render
(`newsletter-figure-chart`, `newsletter-figure-document`), never a news photo. Every picture is an https address with
alt text that states its point, and the point is also in the words, so the edition reads whole with pictures off. Where
no render route is wired yet, a section's picture is null and the words carry it.

## When the week goes wrong

| What happens | What the edition does |
|---|---|
| No piece went live | Holds and asks Krish (the skill's step 1), while `no_piece_week` is `hold`. |
| One piece live, or Friday's late | The question runs through the live piece; the late piece waits for next week. |
| No question links a piece to the news | The strongest piece's own question, with one news item or none. |
| Few stories survive the source check | The clusters shrink or the news section is left out; the edition sends. |
| No checked number | `numbers.items` is empty; the counts still go. |
| The hub missed days | Said in the done report; the counts are what the hub carried, never filled in. |
| A piece has no figure | `figure` is null and the cover carries it. |
| A primary source is paywalled | Only if the primary source itself can be read; otherwise the item is dropped. |
| An item repeats one of his pieces | Left out of the news, folded into the piece's section if it adds something. |
| A big story breaks after Friday noon | It waits for next week, or Krish adds it by hand. |
| An ending reads as a lesson | Rewrite it as an open question. |

Every hold, drop and fallback is named in the done report with its reason. A new kind of failure goes into
`config/failures.json` and the edition tests, so it is caught next time.

## A week with no piece (`no_piece_week`: `news_only`)

`config/weekly-edition.json` `no_piece_week` is `hold` until Krish chooses `news_only`. When it is `news_only` and
`gathered.json` says `news_only` is true:

- Use only the stories in `gathered.json` `approved`: Saturday good-news stories Krish approved, and news he chose to keep.
  Check each against its primary source as always. With none left after that check, the edition holds.
- Write the package with no `piece` section, `thread.pieces` as an empty list, and a top-level
  `no_piece`: `{"piece_ran": false, "drawn_from": [the ids you used]}`. The question needs at least one story as evidence.
- Give every evidence, number and news item an `approved_id`, the id of the approved story it comes from, and cite the
  address that story carries (`href` in `approved`). The check refuses an item with no id, an id that is not approved or
  another address, so a kept story whose own address is not its primary source is left out.
- Never imply a piece ran: no "this week's piece", "our article", "I wrote about this", "we published" or a link to one.
  The check looks for common wordings only, so ask the separate reader too: "Does any line suggest that we published
  an article or a video this week?" Rewrite every line the reader names.
- If `gathered.json` lists anything under `unread`, the week could not be read: write no email and say so.
- Growth, which sends the email, refuses one with no piece until its own `jobs/edition.md` changes. Say so in your report.
- Add `--gathered docs/plans/<Monday>-week/edition/gathered.json` to `check` and `package`.

## The repeat gate

Read with the skill's step 6 (Check).

From the edition of 12 Dec 2026 the check also runs the repeat gate on the words for his repeated copy corrections (`tone.*`), writing `repeat-gate.json` beside the draft: a kill-list fail for one traced to his words is a problem, anything else a warning. Ruling (Krish, 2026-12-07): the repeat gate stops an asset only when a deterministic check fails for a correction traced to his own words; everything else is flagged, never stopped.
