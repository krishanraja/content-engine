The gate still refuses, so the week is not ready. I fixed every refusal I could fix without spending. The 41 refusals left come from two budgets this run used up: the $3 paid-read budget (spent at the cap) and the web search budget (200 searches, all used). The ideas, combine and options files are on disk, uncommitted and unpushed.

**Written to the board**
- **Options:** posted through `/api/week/options`, four a day, each day with one wildcard. My first Monday and Friday posts had five each and the API refused them ("at most 4 options a day"), so I dropped the lowest-scored non-wildcard from each, in the posts and in ideas.json: Gemini price doubling (66.6) on Monday and Adobe (62.7) on Friday.
  - **Mon (follow_the_money):** Samsung $14.5bn Modexus (recommended), Challenger AI job cuts, Cognition $78bn, Hut 8 (wildcard).
  - **Wed (under_the_hood):** the AI usage quota study (recommended), Amazon Chronos-3, Slack's Speck, search smuggling (wildcard).
  - **Fri (mind_the_gap):** OECD AI jobs surveys (recommended), Coca-Cola's Christmas ad, the EY survey, Andon Labs (wildcard).
- **Off days:** written into ideas.json.
  - Tue: 7 meme templates in total across Tue and Thu, from TikTok and pop culture, 2 to 4 captions each, plus the `aaprompt` short.
  - Thu: `sfchat`, `canvacora` and the `anythingshut` short.
  - Sat: five good-news carousels.
- **Board reports:** every day got start, progress and done. Each day's research file went to the research library, and the probe results went to Mon, Wed and Fri.
- **Workbench:** item `week-publish-board-2026-12-21` is written with the live board link and the line about researching with web search only. I did not edit WORKBENCH.md, because this run allows writes only under docs/plans.

**Fixed at the gate**
- Two Saturday carousels repeated a recent lead: `creatorsdoors` read as music (led the Saturday of 7 Dec) and `shopfloor` as retail (led 14 Dec).
  - `creatorsdoors` now carries `topic_kind: creative`, which is what its own topic already reads as.
  - I swapped the dental-receptionist story into `shopfloor` and the SharkNinja story into `deskwork`, with their cards, copy, pictures and funny line. `shopfloor` is now a mixed carousel with no lead; `deskwork` stays led by professional work.
  - Two fresh readers re-read both changed carousels and understood them as intended.

**What still refuses**
- **Too few documented whys (7 lines):** a hero needs at least three. The new searches needed to fix these can't run, because the search budget is used up.
  - Mon: Challenger 1, Cognition 2, Hut 8 2.
  - Wed: Speck 0, smuggling 2. Speck also lacks a documented mechanism step, which a Wednesday needs.
  - Fri: EY 1, Andon 1.
- **Reads never run (30 lines):** every hero lacks its "sound angle" read and every meme and short its humour reads. The angle-judging and humour runs were refused once the $3 budget was spent; 14 calls in total, including the ones lost when the first angles run was killed at 590 seconds.
  - The same gap leaves 10 options with no score total: the three wildcards and the seven templates.
- **No hero passes every floor (3 lines):** so Mon, Wed and Fri each show 0 passing options. Only the quota and Chronos stories pass the whys floors; they still miss the unread angle check. The workflow's regather turn is the route for this, as it was last week.

**Run record**
- **Sources:** his 0, inspiration 32, engine 81 (67 at the first gather).
  - Meme templates: sheet 7, cards 0, Reddit 0 (HTTP 403 blocked), TikTok via Apify 30. Apify comes from the gather's own route; I never ran it with `--apify`.
  - Lookalike: 130 of 4,005 posts, with the stale-sheet warning.
  - Saturday candidates: 32 news, 2 sheet, 1 card.
- **Mix:** version 0, with slots economics 3, investors 2, leaders 3, practical 2, capabilities 2, trends 1, creativity 1.
- **Touches:**
  - Stage 0 ran s0-growth-reviews; it skipped s0-cc-instruction, s0-cc-brief, s0-cc-ack, s0-strategist-memo (404) and s0-auditor-open.
  - Stage 1 ran s1-killlist-drift and s1-divergent-record; it skipped s1-research-find and s1-taste-floor.
  - Stage 2 ran the angles, wildcard, humour-reads and story-score touches; it skipped s2-killlist-lines (done by story_floor.py) and s2-strategist-closecalls (no council file this week).
- **Floor:** 36 candidates, none floored.
- **Probes (documented / inferred whys):** quota 3/2 and Chronos 3/2 pass. OECD 3/1, Samsung 3/1 and Coca-Cola 3/1 have enough documented whys but fall short of five in total. Several pages could not be read: GlobeNewswire and Business Wire refused or timed out.
- **Order:** the one close call was Thursday, `sfchat` 70.7 against `canvacora` 68.0.
- **Wildcards:** Hut 8, smuggling and Andon were accepted as divergent. The tool printed no distance number.
- **Kill pass:** killed the McMahon, Kudus and Meatloaf templates for rights or repeats. `fieldwork` was fixed rather than killed, because Saturday needs five options. Everything else was fixed.
- **Blocked by the auto-mode check:** it refused the Adobe prober's fetches with browser headers and the Cognition prober's Crunchbase retry. I did not work around either.
- **Not done:** I published nothing, set no day, wrote no pick or press, and built no board page.

Live board: https://controlcenter.krishraja.com/#/content?week=2026-12-21
