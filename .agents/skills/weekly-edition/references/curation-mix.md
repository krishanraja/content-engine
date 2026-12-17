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

## Big tech moves and his steer

The big tech moves are one more head, Big tech moves (`topic_heads.also: radar_lane`; Ruling, Krish, 2026-12-17: Brain
Food carries the big tech moves, steered by the same curation mix). The news route serves every move of the week
(`radar`, read by `apps/control-plane/lib/radar.ts`), not only the three a day the hub's lane prints. A move is tagged
by `curation.move_tag`: its words first, like any story, and only with no cue at all the bucket its radar kind names
(`config/curation-mix.json` `radar_kinds`). So his sliders steer moves exactly as they steer every story: a move in a
bucket at 0 is `off_mix` too. Inside its bucket a move ranks by the hub's score plus `news.radar.tier_boost`, so a tier
1 move fills before a quieter story of its bucket. Brain Food takes a move only in English, from no status page, and
confirmed by the radar's judge (`news.radar` `english_only`, `leave_out_kinds`, `judged_only`; read live on 17 Dec 2026).
`moves` says whether the radar was read and names the tier 1 ids.

His steer for the week (`news.steer`, picks/edition-steer, set in Control Centre's Brain Food drawer) comes on the same
route. A candidate he leaves out is never a candidate, under any id that carries its story (`left_out.krish`). A
candidate he keeps is a candidate whatever its bucket's share and takes a slot before the shares fill the rest
(`news_fill.kept`). The drawer shows him exactly this fill before Friday: `_editionPreview.ts` is `fill_of`'s twin,
held to the same ids by `tests/fixtures/edition/preview-twin.json`.

## Drafting the news

Draft the news from `gathered.json` `news_fill`: its `ids`, in that order (his kept ids first), with `want`, `got` and `short` per bucket.
Inside each bucket the best comes first by the hub's own reading (coverage, then the days that ran it). An item whose
primary source fails (step 4 of the skill) is dropped and the next in its bucket taken. Say the mix's version
(`curation_mix`) in the report.

The big tech moves are curated, never dumped. Read every tier 1 move (`moves.tier_1`) and use each that passes the five
tests, as the question's evidence, a number or a cluster item; a move answers the week's question better than a quieter
story when it changes what a leader pays, buys or is allowed to do. The radar's `why` is a lead to the primary source,
never a sentence to copy. A move whose link is the company's own page, a regulator or a filing (`move.primary`) is
already its primary source; one from the trade press still needs the company's own page. Every id in `news_fill.kept`
(his Keep) goes in unless its primary source fails, and then it is named in the done report with why; nothing he left
out goes in. The done report names every tier 1 move left out and why (the five tests, the mix, a failed source), and
whether the radar was read: `moves.read` false is unknown, never a quiet week.
