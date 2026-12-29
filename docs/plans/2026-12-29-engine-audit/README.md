# Can a new story get from the ideas board to Growth?

**29 December 2026 · Local audit of content-engine at 981b144a and the fixes on this branch**

A test video reached the Growth reader with the right words and frame. **A real week's release remains unverified.** The engine returned the private workbook and both live boards. The source feed is stale and the January week is short of three fresh meme templates. The cloud machine draws both signed video endings differently, which initially stopped even still exports. Krish approved a separate still source check on 29 December. News Bill now uses the actual cover measurement to fit inside headlines. The live inspiration pool also gained 10 weekly stories and two private pitches. No live approval, upload, booking or publication took place.

## The shortest useful production trial

The last reading in `NOW.md` was zero of four assets for the week of 4 January, as of 28 December. Strategist's 2026-W52 memo reports 14 days without movement and recommends trying a new route. The most useful next measurement is how many finished assets one approved idea yields, alongside minutes Krish spends deciding and where work waits. A local render contributes zero to the published count.

1. Refresh the source sheet or disclose its age in the next run. Replace the three missing January templates with fresh candidates that pass the humour check and rerun the gate. Finish scoring the later Monday addition before choosing a winner.
2. Give Krish one decision on the board with the best two ideas and the evidence that separates them. For 4 January the two highest saved Monday scores are **74.8 and 74.7**. The first asks why cash-rich technology companies are raising money for AI. A useful test for the editor is whether the primary filings establish what the new money funded. Comparing buybacks in a whole year with issuance in nine months cannot establish that. If the evidence only supports a change in financing, narrow the claim. No fresh fact check or editorial approval is implied.
3. After the pick, reuse a single checked source record for the essay, a Short and a carousel. Give each a separate job. Explain the decision in the essay, show one surprising comparison in the Short, and let someone check the figures on the carousel. Start each in the same piece folder. Use the board's production prompt and the [Library guide](../../ve/cards/library/NEWS-BILL.md). Compare the first Substack cover with the 28 December set before release.
4. Check signed sources before a still carousel and exact signed frames before video. For the Short, embed and inspect the designed cover before sealing the manifest. Keep the named reader's answers, independent judges, real approval and Growth's readback separate. Capture the live URL and measured response for each asset. If a stage stalls, record that stage and elapsed time before generating another batch.

## What the two weeks actually contain

| Week | Saved options | Scores present | Scores with unread axes | Comparisons restored | Other issue |
|---|---:|---:|---:|---:|---|
| 28 Dec | 43 | 43 | 14 | 34 | 9 mechanism, 5 wonder and 1 humour readings absent across those 14 |
| 4 Jan | 36 | 35 | 15 | 26 | 9 mechanism and 6 unique-angle readings absent. 3 meme templates against a minimum of 6 |

Counts join `ideas.json` to `scores.json` by day and option ID. A score with an unread criterion is partial. The later January Monday option beginning `67f24fed` has no saved score. The story score ranks options. A high rank says nothing about the finished asset's 10/10 judgements.

### What the live reads changed

- Authenticated, read-only engine requests returned both weeks' views and outcomes (contract 1.42.0). The December board had **44 open ideas** and January had **42**. Both showed six days with no approved production items. These are snapshots of the boards, not an account of everything published elsewhere.
- The December board included 37 of 43 saved options. The six no longer shown were all for Monday, which had passed. Seven unanswered meme templates carried over. January showed all 36 saved ideas and six more carried templates. This follows `_weekModel.ts` and `_carryTemplates.ts`. The board can show nine memes while the January generator still owes three new ones.
- The private workbook contained 5,296 posts and 81 themes. Each replay used 130 posts. The newest published post was 21 December, eight days old on the audit date. All 60 missing comparisons resolved. The remaining freshness refusal is specific. The gate asks for the exact warning including today's date. January records earlier warnings from 26 and 27 December.
- In disposable copies only, including the warning generated on 29 December took December from one refusal to zero, and January from two refusals to one. That last refusal requires six to ten new templates. The January saved gate names three ideas removed in a7e66bee. Keep those removed. No template was reintroduced and no saved plan or live board was changed. The warning acknowledges old evidence. A new feed is still needed for a timely angle.

For each Monday, run the following from the checkout. Leave off `--file` when the authorised engine connection supplies the workbook. Confirm the sheet supplied the comparison URLs before relying on the result. Keep its contents private.

```sh
week=2027-01-04
python3 scripts/post-pack/lookalike.py prepare "$week" --file "/private/Instagram inspo.xlsx"
python3 scripts/post-pack/board_feed.py gate "$week"
```

## Faults fixed here

| Fault | Change and evidence |
|---|---|
| A Saturday post with all four stories still asked for a fifth. A manual retry could also ignore a two-day head start. | Current approved posts show four and keep a fifth in the source idea. The refill stops at four. The old November board still expects five. Regression cases cover three, four and five stories, the date boundary and a scheduled post. |
| The board and Python accepted an explicit null cover that Growth rejected. | Both now require a valid object whenever the field is present. A post without a cover omits it. A missing video offset still stops the applicable Growth release. |
| An explicit News Bill declaration could pass with only v5 receipts or rely on an old check date. | The named look now wins over the date fallback, and conflicting receipts stop the draft. The recorded face-cover exception remains limited to its permitted channels. |
| Live prompts and operator guides sent new work to v5 or gave one image the instructions for a full deck. | Updated production prompts, route guidance and the generated week fixture. The video handoff now names the cover-in-cut receipt. A missing comparison feed gets its own recovery message. |
| The publication's copy rules had moved upstream. | Updated the pinned kill list and provenance. The site's specific disclosure is allowed. The editorial restrictions still apply. |
| Seven test files started discovery before their final class. | Moved the runner below all classes. All 32 previously missed tests passed, including preview parity, video typography, face placement and artwork routes. Added a regression to the test-discovery guard. |

## Brand and handoff evidence

- The public kit at makeyourmindup e052a52d passed archive integrity. The eight mapped marks and twelve font and licence files matched byte for byte. All six cover colours matched the kit tokens. Anton headlines and Epunda Slab text are the new default. The email embeds different Latin subsets from the website. Their font versions and advance widths agree on every shared character. All 23 edition look tests passed, including the supported alphabet and phone measure.
- Use v5 for older or explicitly selected pieces, standalone cards requiring it, and the recorded face-cover exception. The approved video endings remain locked. A Friday unattended edition uses the plain preview because nobody is present to answer the branded page's card. These exceptions are intentional. The public site's 51-cover change is recorded in its Substack kit. This audit did not inspect a live account or private photo library.
- Five News Bill outputs from a synthetic story passed the 160-pixel and safe-area checks. Its placeholder logos exercise the layout. They provide no editorial evidence. A named reader must compare the real claims with the originals.
- The archived Meta example also ran through the marks-only route. Three longer thumbnail trials failed different checks on the first carousel slide. They filled 84% against an 85% minimum, needed 119 px type against a 120 px floor, or scored 0.424 for crowding against a limit below 0.42. The example's existing short thumbnail copy passed all five layouts. It also alleges more than the Substack headline. Verify the behaviour described in the underlying report before using that wording. Nothing was approved.
- An isolated two-second test cut plus the cover was decoded at **2,500 ms**. The engine draft, TypeScript board reader, simulated approval and Growth parser agreed. Unanswered cards, null cover, changed approval bytes, changed caption and wrong offset were refused. The offline repeat check flagged unavailable history. A second drill used ten rules read from the live repeat endpoint with logging disabled. No deterministic block fired. Four flags remained on the cover and ten on the Short. A person still needs to review them.
- All ten PGlite scripts and a private PostgreSQL run passed. Four sessions shared one piece and all 24 racing notes survived. The copied prompt, reports, screenshots and shared corpus appeared on the board. Growth's manifest, cover, handoff and maker suites passed 143 tests. Its mix and subscription contract matched the vendored copies.

## Remaining limitations

1. **Exact video verification remains blocked on this Linux host.** Both vertical and wide endings differ in source, first, settled and decoded frames. The Library static check stops there. Use the Windows host recorded as matching on 28 December and rerun `python3 docs/ve/cards/library/render.py --check-locks` there. Never replace signed hashes to make this pass.
2. **Growth documentation is stale.** At 3685a3d9, `docs/ENGINE-BOUNDARY.md` still says no cover-in-cut route exists. This engine provides `scripts/covers/cover_in_cut.py`. Growth correctly holds a video without the required binding. Growth understands channel and format keys that this board does not yet accept together for one channel. Test a coordinated contract change before attempting that combination.
3. **Route coverage is uneven.** Of 36 asset kinds, 27 have commands, one has fixed art, seven are retired and the fixed-window Library template for `tall-meme-with-clip` is unapproved. An existing clip can still be reskinned through ve under `docs/MEME-STANDARD.md`. A frame-based post of the 4:5 version needs a matching cover. The 9:16 cover cannot be stretched onto it. Eleven entries carry `not_yet_made`. A synthetic run cannot clear a production evidence flag.
4. **Software QA still reports two findings.** The software-qa db53f22f static scan covered 423 files in the News Bill templates, covers, post-pack, board API and renderer. There were 37 warnings. The two failures are the metallic caption sweep in `engine/captions/themes.tsx` and the footage blur in `engine/devices/wall_screen/index.tsx` under `apps/renderer/src`. Both are video effects. Retain the News Bill quiet caption for new work and visually review these effects if selected. No scan rule was suppressed.
5. **No live conversion or release claim.** The first audit read board state, outcomes, the workbook and repeat rules. The follow-up imported the three pending Markdown files. Direct Drive filing, subscriber sends, Buffer scheduling, a real voice recording, paid generation and real reader sign-off remain untested. Repositories used for comparison were read-only. Strategist c7ef29f0 supplied the strategic benchmark and ai-harness 063be394 the operating boundaries.

## Verification record

The first full verification run stopped during the connection change. It caught the cover mismatch and two timeouts. The following results are from separate checks and reruns. They do not establish a clean full CI run.

- The final related TypeScript run passed 1,654 tests in 94 files with three skips, using two workers and a 30-second test timeout. The four suites covering the last video prompt change passed all 58 cases. Both type checks and all 27 repository checks passed, including 907 public copy fields and bodies.
- Across 170 Python test scripts run in batches, 169 returned success, including all 51 selected for this change. The outstanding failure was `tests/library_static_test.py` on the signed endings. Some scripts skip optional tests. Separate runs with the humour engine, Growth, font tools and the video browser exercised those integrations. Nine retired screen tests remain skipped.
- Growth's weekly planner accepted all three sample posts and rejected the invalid packages. Browser checks passed for the review controls, Library data and gate, News Bill covers, face layout and sheets. The wider carousel, picture and layout browser sweep was incomplete at the time of this record. The optional HyperFrames browser probe stalled before a frame could be verified. Its ten real rendering checks remain unverified.

## Follow-up on 29 December

Sunday's source check returned 10 weekly links, two pitches and zero pending deliveries. The News Bill example with stand-in pictures passed the full six-slide maker in Cloud after measuring the cover first. One colour in the stand-in artwork triggered a palette flag. Two tone judgements and eight source comparisons still require a reader. This was a mechanical trial. Both signed video endings still failed the exact check on this host. The static check without video reported exactly the four existing sample issues in `verify-static-known.json`.
