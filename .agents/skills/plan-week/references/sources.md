# The Sunday sources: cues and audience

Read with `.agents/skills/plan-week/SKILL.md`, step 1 (the gather). Both blocks are in
`docs/plans/<Monday>-week/sources.json`.

## His feedback cues (`cues`)

Moved here from the skill's core, word for word (`scripts/check_skill_core.py`, the core's byte cap):

`future_pieces`, ideas he wants made later, offered
where they fit a day; `wider_pieces`, context kept for a bigger piece,
grouped by `theme` (when a theme has gathered enough, propose the bigger
piece and cite each cue); `tracked`, topics to check for news this week;
`briefs`, his angle on how a piece should be told, carried into that
idea's pitch; `not_for_us`, subjects never offered again. `said` is his
words verbatim; `use_origin` says whether his words, a rule or a model
guess named the use, and a `model_guess` is never quoted as his reading.

## What his audience did (`audience`)

Until 29 Nov 2026 the run learnt only from his presses (F2). `audience` is what his audience did with each piece
published in the eight weeks before the week: the GA4 sign-ups and visits on its posts' own utm_content
(`<piece id>-<cut>-<channel>`) over its first seven days, read from Control Center's `web_analytics_daily` and counted
as growth-makeyourmindup judges a post by subscribers (`apps/control-plane/api/week/options.ts`, `readAudience`).
Counts only: never a name, an address or a message.

- When you rank options, cite it where a past piece's series, angle or hook bears on one, by piece id and its numbers.
- A piece with `sign_ups: null` is unknown, with its `reason` (days not read yet, or no visit on its links): never read
  it as a zero, and never as a failure of the piece.
- It is evidence beside his presses, never above them: his own words and answers still lead, and nothing here is passed
  to a judge.
- Say the count of measured pieces in your reply, and its line in `empty` when there is one.

## The curation mix in force (`curation_mix`)

The gather reads the mix in force once and writes it here: its `version`, `shares` per bucket, the `sectors` he
emphasised, `rev`, and `source` (`engine`, or `default` when the engine could not be read, which the run summary says).
Fill the week's hero slots from it and say its version in your reply (`references/beat.md`, "The shares fill the board").
Never read the sliders again mid-run: a save he makes after the gather steers next week.
