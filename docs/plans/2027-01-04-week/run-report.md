The head-start gate still refuses the week of 4 January, for one reason: four Thursday items have no humour reading yet. Until that clears, the week stays off the live board. Everything else the gate checks now passes. The workflow's own humour-finishing step (`humour_resume.py`) is built for exactly this state, but it hasn't run yet.

**Why the four are unread.** The $3 cap is one ledger per day, not $3 per step. The angles pass spent $2.85 of it, so the humour pass had about $0.15 and made 38 reads before stopping. The four unread items are the googly-eyes short and three meme templates (falling house, Gromit's track, Basil Fawlty's branch). I didn't raise the budget. That reading resets at midnight UTC.

**Second problem: the engine has no options for the week.** Posting Monday through `/api/week/options` was refused because 3 of its 4 ids are not idea rows. Only 8287846b, from Krish's own press, exists; the engine wrote nothing. I didn't create rows: that would give those options new ids, and the head-start rule keeps every id. Wednesday and Friday would almost certainly hit the same refusal, so I didn't post them. Someone has to decide how head-start ids become rows.

**Saturday good news (the main new work).**
- Five carousels, each modelled on a different sheet carousel, with 14 stories checked against their first-hand pages. No medicine lead, at most one medical story per carousel, and no story on more than one carousel.
- The weekly carousel has four stories: Uber's 30,000 internal apps built mostly by people who aren't engineers, Suno's Spark artists, Lovable's phone apps, and six AI agents drafting an office's building services. It has `stories_due` 2026-12-26 and 19 candidates from news sites, the sheet and one saved card.
- The other four carousels have two or three stories each, marked `stories_to_find`. The week before Christmas was thin.
- The research document is filed on Saturday's day (f3627b00), with start, progress and done reported. The copy check is clean.

**Head start.** Of the 35 options it carried, 33 are kept with no corrections. Nothing published since 23 December changes their facts, and 28 of their 35 lead sources still load; the other 7 refused automated requests on paywalled sites. Two were dropped as "fails its floor": the fish-slap and snow-cat memes, which the humour engine read as unsupported. I briefly dropped the four unread items too, then put them back: head-start.md says the workflow finishes unread humour itself, and the week needs at least 6 meme templates. `finished_on` is set to 2026-12-26.

**Readings.**
- **Floor:** all 40 options pass. One Saturday line repeated a phrase Krish had rejected ("the company"); I rewrote it.
- **Probes:** all 15 hero ideas and 3 shorts hold.
- **Fresh readers:** two readers understood all 25 off-day options and found no repeats against the 73 past items. The repeat reader called all five Saturday options new.
- **Judge:** I gave it a one-line prompt pointing at `judge-brief.md` instead of pasting the file in, to save tokens. It still read only that file.
- **Order now leads with:** Google's share sales (Monday), Halter's virtual fences (Wednesday, a wildcard), Steam's 98 games a day (Friday, also a wildcard), asking a person instead of asking AI again (Tuesday), the trap in the approve button (Thursday). Saturday shows both the weekly and "AI on your side" as recommended; that's the scorer's output and I left it.
- **Close calls** for Krish to pick: Tuesday's first two, Thursday's first two, and two Saturday carousels (on your side and things AI found).

**Spend:** $3.00 today, all on the ledger.

**Counts and checks.**
- **Sources:** his 0, inspiration 17, engine 55, feed 600, sheet 130 of 5,296 posts. The sheet is stale (newest 21 December), and that warning is carried word for word.
- **Empty:** nothing from Krish since 20 December; daily hub 0.
- **Filed research:** 3 dossiers, all read, none used. They cover ideas this board doesn't carry (build or buy, the labs still buying software, fortune tellers).
- **Touches:** stage 0 skipped five (no read tool or not exposed); stage 1 skipped research-find (no topic). Stage 2: done for angles, wildcard, humour reads and story score; skipped for kill-list (done elsewhere) and strategist close calls (no council file).
- **Mix:** version 0; the gate doesn't object to it.
- Research used web search and page fetches only. Nothing is committed or pushed.

Live board: https://controlcenter.krishraja.com/#/content?week=2027-01-04

Files are in `docs/plans/2027-01-04-week/`:
- ideas.json
- combine.json (0 groups)
- research-sat-good-news.md
- options-mon.json (the refused post)
- sat-cards.txt
