I've posted the week's options, but the gate still refuses. I fixed every finding I could fix honestly. The 25 lines left are story floors, and clearing them would mean relaxing a floor or inventing evidence.

## Why the gate still refuses

- **Hero days.** Monday, Wednesday and Friday each have only one option that passes every floor, and in each case it's the wildcard. The gate wants 3 per day, or 2 in a thin week after a re-gather.
  - The other eight heroes all fall short of five whys (documented plus labelled inferred). Six of them also have fewer than 3 documented whys.
  - Apple also has no sourced money figure, which Monday needs.
  - A second probe round on 2 Dec found no more evidence.
  - I can't honestly claim a thin week, because there was no re-gather and no day has 2 passing options.
- **Shorts and memes.** All 10 fail their humour floors because the humour was never read. Control Center refused every reading with `controlcenter_daily_humour_cap_reached`. One retry this turn got the same answer. I wrote no caption ideas from memory.
- **Monday has 3 options, not 4.** `cover` flags this; the gate itself does not list it.

## Fixed this turn

- **Lens:**
  - Every hero's `lens.who` is now a name that appears in its own words.
  - The "both" options now carry a creator word.
  - The microdrama and Sanxingdui hooks name the business ("industry report", "the studio Bona Film Group").
  - Four off-day explainer hooks now name the company: Loudly, Audiotool, ByteDance and Mozart AI.
- **Saturday:**
  - `makers` is renamed `dreammade`, since that id was on last week's board.
  - Its model post is now a carousel the inspo sheet actually holds (evolving.ai DfXlI-1AEUh).
  - `paid` is led by business instead of music, which led last week.
- **Repeat review:** a fresh reader judged all 32 options "new". I keyed its verdicts by option id because the reorder had moved the board refs. It typed the GTA option's id wrong, and I corrected it to `bf3f60f0`.
- **Good-news read-back:** two fresh readers each said in one line what the carousel is. Both flagged that its Korean AI films story sits close to the recent Saturday card on seven Korean directors' shorts. I recorded that flag on the option.
- **Good-news breadth:** I added two candidates from the inspo sheet (MIT's free courses and the lost earbud), giving three kinds of place. The sheet's newest post is 10 Nov.
- **Formats:** I set two script formats per hero day and four production formats for the week, with none above 50%. I chose them myself, following the judge's notes on which formats fit.
- **Other:**
  - China's pitch question no longer names China.
  - Three held-ask reasons now say where the earlier piece's record sits instead of citing ids the check doesn't count.

After these fixes I reran the floor (which writes `floor.json`), `score`, `order --fresh` and `distance` (pass). The order didn't change.

## Written

- **Options:** all three hero days went through `/api/week/options`, wildcard recommended. Each day cleared one older option. The first try failed because the series slugs need underscores (`follow_the_money`). I couldn't read the posted options back on the board view, because `engine.py` cuts the response off at 1.5 KB.
- **Board reports:** `start`, a filed research doc (now in the research library) and `done` for each of the six days.
- **Workbench:** item `week-publish-board-2026-12-14` is written, linked to https://controlcenter.krishraja.com/#/content?week=2026-12-14. I did not edit `WORKBENCH.md`, because this run may only write under `docs/plans/`.

## Wildcards (all accepted, none from a divergence spark)

| Day | Option | Kind |
|---|---|---|
| Monday | China comic-drama payouts | obscure |
| Wednesday | Artificial's hand-painted poster | unexpected |
| Friday | Beatline Sports | strange |

## Touches and spend

- **Stage 0:** 1 done, 5 skipped. The Control Center instruction, ack and brief aren't on this key's surface, the strategist memo couldn't be read, and there's no auditor read tool.
- **Stage 1:** 33 done, 11 skipped. Each of the 11 topics skipped find_research, which isn't exposed to this key.
- **Stage 2:** 4 done, 2 skipped. The kill-list lines were already covered by the story floor, and there's no council file for the close calls.
- **Sources:** 22 from the engine, 2 inspo cards, none of Krish's own.
- **Spend:** $2.47 of the $3 budget.

The steps that exited with code 2 were the angles provoke cap (4 provokes not served), the humour daily cap, and the earlier run of web searches running out.

## Notes

- **Close call:** Thursday's claudiaopen (63.3) and seedaudio (61.3) are within 5 points of each other, so it's Krish's pick. The council wasn't run.
- **Judge's reply:** I changed one word in `story/judge.md` ("policy" became "rule" on the off-putting line). This turn I also renamed its `sat/makers` heading to `sat/dreammade` so the reading follows the renamed option.
- **Stray file:** `.hb-offday.txt` in the week folder is left over from a shell redirect.
- **Not connected:** Drive and Firecrawl were not connected; the mindmake-studio MCP server also failed to connect.
- **Working files:** these are new this turn: the `options-*.json` files, `workbench-item.json`, `story/repeat-review.json` and the `research/` docs.

The week's folder is left on disk; nothing is committed or pushed.
