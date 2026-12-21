# Re-gather, Monday and Wednesday, week of 28 December 2026 (run 19 December)

The gate refused because Monday and Wednesday each had 2 options that pass every floor. This turn gathered again from
sources the first gather did not use: the series pools again (board_feed.py gather, written to work/regather/sources.json;
the hub was empty for 13 to 20 December), the trade press and the primary records behind the week's stories (SEC filings,
company announcements), and one divergent wildcard run for Monday (run 1806808552).

## Candidates probed (blind whys-prober each, then whys-probe-check)

| Day | Story | Documented / inferred | Result |
|---|---|---|---|
| mon | Goodfire raises $200M, reported at a $2.1B valuation (goodfire.com, 15 Dec) | 2 / 1 | under the whys floor |
| mon | TeraWulf's $5.25B 10.25% notes, with Anthropic, the tenant, bearing 1.6875 points of the interest (SEC 8-K, 16 Dec); the wildcard candidate | 2 / 1 | under the whys floor |
| mon | Amazon gives away Ergo, sells it on Bedrock at $1 / $3 per million tokens (aboutamazon.com, 1 Dec) | 4 / 1 (second probe, after 2 sources were unreadable in the first) | passed the whys, story floor and judge (80.3); held, see below |
| wed | Deutsche Telekom puts live call translation in its network on OpenAI models (telekom.com, 15 Dec) | 3 / 1 (second probe) | under the whys floor; Saturday's findfix carousel also carries it |
| wed | NVIDIA and Kumo-Labs TLP, tables as a few tokens (Hugging Face, 15 Dec) | 3 / 1, landing read as a forecast | under the whys floor |

Unreadable pages, said apart from the stories: fourweekmba, deeplearning.ai, marktechpost, constellationr, ppc.land,
unite.ai, startuphub.ai, mobileworldlive (403 or 520).

## Held: Amazon Ergo (Monday)

It cleared the whys (4 documented, 1 inferred), the story floor and the blind judge, but the hero floor "a hero has at
least one sound angle" was not read. Its three lens angles and its funny line are pooled in story/angles.json, and
`story_score.py angles --provoke --judge --budget-usd 3` refused the judged read: the day's ledger stood at $2.975 of the
$3 budget. The budget was not raised. The option is kept whole in work/regather/held-mon-ergo.json, with the steps to
place it, and is not on the board.

## Board now

- Monday: 2 passing (Cloudflare CPUs, recommended; Anthropic chip loan). Thin week marked; order wrote the line on each card.
- Wednesday: 2 passing (Skydive hours, recommended; the agent-earned degree, wildcard). Thin week marked; close call, his pick.
- Nothing was written through /api/week/options: no new option reached the board and the order moved nothing.

## The gate after this turn

Still refuses on Monday's wildcard (no strange story held three documented whys: Goodfire 2, TeraWulf 2), and on the 8
off-day memes and shorts whose humour was not read, which this turn does not touch.
