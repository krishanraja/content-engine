# The curation mix in Brain Food

Ruling (Krish, 2026-12-04): sliders replace the bans; the reader is business leaders broadly, and one curation mix of
bucket shares, set by him and versioned, steers every stage. The mix is set in Control Centre, Content, Settings and
read from the engine (`GET /api/board/mix`); its buckets and cues are `config/curation-mix.json`, and the procedure for
every stage is `.agents/skills/plan-week/references/beat.md`.

## Gather

Each news candidate sits under its head: one of the hub's six rooms, or one of its three trend lanes, money, behaviour
and technology (`config/weekly-edition.json` `topic_heads.also`, read by `_edition.ts` `readHubWeek` from each day's
`trends[].items`). Each candidate is tagged with its curation bucket and sectors (`scripts/post-pack/curation.py`). One
in a bucket at 0 is left out (`off_mix`), and the rest are filled by the mix's shares into `news_fill`
(`edition.py` `fill_of`, `curation.fill`), with the mix itself in `curation_mix`: its version, who set it, its shares
and `source` (`engine`, `default`, or `unread` when the engine did not answer).

## Drafting the news

Draft the news from `gathered.json` `news_fill`: its `ids`, in that order, with `want`, `got` and `short` per bucket.
Inside each bucket the best comes first by the hub's own reading (coverage, then the days that ran it). An item whose
primary source fails (step 4 of the skill) is dropped and the next in its bucket taken. Say the mix's version
(`curation_mix`) in the report.
