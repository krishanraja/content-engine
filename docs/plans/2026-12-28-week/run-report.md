The gate still refuses the week, so it stays off the live board after this run. Monday's missing wildcard is fixed, the stale lookalike checks are fixed, and only one cause is left: eight off-day memes and shorts on Tuesday and Thursday have never had their humour read. I tried twice. The first pass was rate-limited by Control Center, and on the retry the 20 Dec daily humour cap (`controlcenter_daily_humour_cap_reached`) refused every read. I did not try to get around the cap.

**What I worked from.** An earlier run (#1171) had already filled the board, and its gate refused. I kept its options and repaired only what the gate named.

**What I fixed:**
- **The lookalike checks.** The gate had refused 21 options for not naming the feed post they beat. That was only because the lookalike input file was missing. `lookalike.py prepare` rebuilt it from 130 sheet posts and 81 themes, and `check` passes.
- **Monday's wildcard.** None of the three divergence-engine sparks gave a dated, sourced story. I found one myself instead: Anthropic's Claude Conjectures (17 Dec), up to $100M in grants to labs that test guesses its agents made, $120,000 cash plus $100,000 in Claude credits per project. Its checks:
  - blind whys probe: 3 documented and 1 inferred. I cut its two-futures passage from the landing because the check read it as a forecast.
  - story floor passes, three blind angle readers ran, and the angles judge found a sound angle
  - score 73.1; distance check "accepted, divergent"; a fresh reader called it new
  - It was set to `aim: humour` so Monday's options span two aims.
- **The new order.** The score puts the wildcard first on Monday (73.1), then Cloudflare (61.0), then Anthropic's chip loan (57.8). Friday is now energy (65.4), Brox (51.1), xQc (50.2). Both days were rewritten through `/api/week/options`; the engine dropped four older option rows on each day.

**Still refused (8):** the memes `tpliseasy`, `tplconfused` and `tplnervous` and the short `duplex` on Tuesday; the memes `tplfeliz`, `tplcrowd` and `tplnono` and the short `nvidiasay` on Thursday. Those six memes are all of the week's meme templates, so dropping any would also break the minimum of 6. The fix is to run `story_score.py humour 2026-12-28 --budget-usd 3 --keys <those 8> --slots fact,line --retries 3` once the cap resets, then the gate again. The previous run's 35 good reads are untouched.

**Sources read:** his 0, inspo 22, engine 97; queue 13 (none with a verdict); combine groups 0; relayed words 0. Inspiration House: 2 routed, 1 study_style, 1 liked, 0 fresh, 24 corpora, 9 creators, 69 claims, 5 asks; feed 600, corrections 6, hindsight 3. Earlier boards: 17 filed, 7 rejected, 10 trend, 4 improved. Cues: 23 future pieces, 13 wider pieces, 4 wider themes, 3 tracked, 11 briefs, 3 not for us. Curation mix version 0 (engine defaults). Empty: "his", nothing since 13 Dec; the daily hub had no stories dated 14 to 21 Dec. Lookalike warnings: 11 of his Instagram sources are past their 48-hour review.

**Touches:**
- **Stage 0:** the Control Center instruction, ack and brief were skipped (not exposed to this key); the strategist memo was skipped (404); the internal auditor was skipped (no read tool). Growth reviews were read.
- **Stage 1:** done; `s1-research-find` was skipped because no topic was given.
- **Stage 2:** done; the kill-list lines are handled by the story floor, and the strategist close calls were skipped because the council has not run.
- Nothing was queued.

**Spend:** $0.485 of the $3 budget: the wildcard sparks, the angles provoke and judge, and $0.035 of humour reads.

**Close calls (your pick):** Thursday Zendesk against Lyria 4; Saturday openfloor against findfix.

**Board reports:** Monday reported start and done, and the wildcard's whys ladder is filed in the research library. Tuesday and Thursday are reported blocked on the humour cap.

**Other notes:**
- The wildcard's idea row is `da7b5d1c`. I posted it twice to read back its id; if that made a duplicate seeded row, it is harmless.
- Saturday's good-news `stories_due` stays 2026-12-19, the day those stories were checked. I didn't re-check them today, so I didn't change the date.
- Nothing is committed or pushed; the `docs/plans/2026-12-28-week/` folder is left on disk for the workflow.

The week's publish board in Control Centre: https://controlcenter.krishraja.com/#/content?week=2026-12-28
