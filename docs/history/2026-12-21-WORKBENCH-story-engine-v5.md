> **Historical.** Moved from `WORKBENCH.md` on 21 Dec 2026, body verbatim. The branch it names landed on `main` in pull
> request #1005 (26 Nov 2026) and no longer exists. Current state: `WORKBENCH.md` and `docs/STATE.md`.

## Start here if you are picking up the story engine v5 (26 Nov 2026, branch `story/engine-v5`, not pushed)

Worktree `ce-cards/story-engine`, branch `story/engine-v5` (built on draft PR 978, sports). The plan Krish approved:
the story engine v5 plan (the floor, the blind score, the whys probe, close calls, the blind proof). Everything is
committed and nothing is pushed, posted, sent or spent. What it holds, commit by commit: `docs/STATE.md`, "On branch
`story/engine-v5`". How it fits: `docs/SYSTEM_MAP.md`, "The story engine" and "The production cycle". The split of
26 Nov (content-engine makes every asset, Growth posts): `docs/GROWTH-HANDOFF.md`.

Where it stopped:

- **origin/main is merged in** (`64c69d43`), so the v5 Library (`scripts/library/make_piece.py`,
  `scripts/covers/make_covers.py`, `docs/ve/cards/library/library.json`) is on this branch and every Library route runs
  against it. The view contract is 1.35.1; control-center's pin (`tests/fixtures/board-view/PIN.json`) is to be moved to
  the engine commit on main once this branch lands, as `check:view-contract` says.
- **The locked Library lets some slots shrink below the format floor** (96 px glance, 34 px text):
  `config/carousel-format.json` `library_shrink_known` lists them; raising their `min_size_px` is the Library's change
  and waits on Krish. Any new disagreement fails `tests/carousel_format_test.py`.
- **Impact zoom is committed on this branch** with its tests (`34a1f886` and the quick-edit fix after it):
  `config/ve/impact-zoom.json`, `scripts/velib/impact.py`, the renderer's `kit/impact.ts`, ve qc's `camera.impact`, and
  quick-edit's pivotal push held to the same rows (hold cap, edges, per minute, stop words) with its own camera.impact
  gate that fails the run.
- **The blind proof has not run.** Its frozen SHA in `docs/plans/proofs/2026-11-26-story-engine-v5/PROTOCOL.md` is the
  engine head after the review fixes and the merge, moved before any paid call; a change to an engine file
  (`config/story-proof.json` `engine_files`) moves it again. Then the paid run (at most $10, his yes), the tells check,
  the sheet to his notes folder, his answers, the reveal.
- **Waiting on Krish:** the `CC_HARNESS_KEY` Actions secret (until then the cycle's connector touches queue in
  `.cache/touch/outbox.jsonl` and on the week's `touches.jsonl`; `touch.py drain` sends them, and a refusal is logged
  failed, never re-sent); the buyer judge, rewritten for the v5 reader or retired (`config/beat.json`
  `reader.judges.buyer.flag`); merging this branch and Growth's pull request (`northstar/v5-reader`), whose videos hold
  as `video_cover_in_cut_gap` until content-engine has a cover-in-cut route (`config/asset-routes.json`
  `video-cover-in-cut`).
- **Commit SHAs moved:** two commit bodies were reworded to name their learnings, so every commit from `026ea38b`
  (captions) on has a new SHA; docs name the new ones.
