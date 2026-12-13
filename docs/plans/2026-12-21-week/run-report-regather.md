The gate still refuses after this re-gather. No hero day has two passing options, so I didn't mark a thin week on any of them. One passing option is never a day: Monday and Friday each have only one, and Wednesday has none.

I probed nine new candidates from sources the first gather didn't use, each with its own blind whys-prober. Every hero candidate ran out at three or four whys, because the sources stop explaining before the fifth. I didn't relax a floor or invent a why.

- **Monday: 1 passes** (the a16z wildcard, unchanged). I probed three new stories; none passed, so I added nothing:
  - Hut 8's $7.2bn lease: 2 documented whys and 1 inferred.
  - Samsung buying Modexus for $14.5bn: 2 documented and 2 inferred.
  - Cognition at $78bn: none documented, because three of its four sources returned 403 and the fourth was its own blog.
- **Wednesday: 0 pass.**
  - **Added:** Ai2's DR Tulu 2. Its practice internet cost $17.52 to build; live search for the same queries would have cost about $4,548. It replaces the failing search-smuggling wildcard and holds the three documented whys a wildcard needs. It passed the floor and the wildcard distance check, the blind judge scored it, and it is written through `/api/week/options` at rank 4.
  - **Still refusing:** its angles haven't been read, so it has no total score and the truth floor can't be checked. That read is a paid call of about $0.30. The week has spent $2.835 of its $3 cap, so the ledger would refuse it, and I didn't raise the cap. If you name a higher figure, one run of `story_score.py angles 2026-12-21 --judge` should clear it.
  - The interoperable-context letter (2 documented, 1 inferred) and Instinct with DoorDash (none documented) fell short.
- **Friday: 1 passes** (the Andon Labs wildcard, unchanged). Nothing new passed:
  - OECD came closest, with 3 documented whys and 1 inferred. Its fifth why stays open: no source I could reach explains it, and the OECD's own pages returned 403.
  - EY: 1 documented whys and 3 inferred.
  - UKG: 2 documented and 1 inferred.

I left out Gemini Transcribe 1 and the Gemini 4 Carbon price rise because they are already off-day options this week, and Slack's Speck because its only source is one LinkedIn post. I didn't touch the off-day memes and shorts.

Each day's start and done are reported on the board, with the report filed to the research library. Everything is written under `docs/plans/2026-12-21-week/`, and the full detail is in `run-report-regather.md`. Nothing is committed or pushed.
