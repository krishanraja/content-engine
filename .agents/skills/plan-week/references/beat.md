# The reader and the curation mix

Read from the plan-week skill (`SKILL.md`, "The channel, the idea tests and his asks").

**Sliders replace the bans** (Ruling, Krish, 2026-12-04: sliders replace the bans; the reader is business leaders
broadly, and one curation mix of bucket shares, set by him and versioned, steers every stage). His words: "I want one
robust pipeline where I get a) the right trends and stories everyone actually cares about in AI in terms of
macroeconomics and business, and what that actually means practically for a business leader, and then key AI news from
within the right categories and sectors." and "business leaders broadly, sliders replace the bans, go."

- **The reader** is business leaders broadly, in any sector: the `reader` row of `config/beat.json` (`audience_short`,
  `about`, `intro`), read there, never copied. The tone and the model piece ("a Reiki master wrote a UK number two": a
  hit traced back to the people and tools behind it, money included) are rows there too.
- **The buckets.** Every idea belongs to one of eight buckets, and may sit in any number of sectors: the rows of
  `config/curation-mix.json` (`buckets`, `sectors`), read there, never copied. In order: economics and macro, investors
  and monetisation, what it means for leaders, practical advice and tips, capabilities, models and tools, technical
  trends and movements, creativity and the creative industries, and policy, regulation and safety. The words the old
  bans refused are cues of a bucket now: governance, regulation, security, privacy, safety and breaches are the policy
  bucket; launches, releases and benchmarks are capabilities; the old focus sectors (music, film and TV, media, games,
  sport, creators) are the creativity bucket and its sectors.
- **The tag.** One classifier tags every idea once, by fixed rules, never a model: `scripts/post-pack/curation.py`
  (`classify`, `option_tag`) and its twin `apps/control-plane/api/_curationMix.ts`. A decisive cue in the title settles
  the bucket outright (the policy bucket's `decisive` list in `config/curation-mix.json`), so a breach or safety story
  is policy even when model or money words ride along; in the body those words count as ordinary cues. An idea in the
  pool carries its tag as `meta.curation` (`{bucket, sectors, rev}`); an option you write is tagged from its own words.
  Never set or argue a bucket by hand: if an option reads as the wrong bucket, its words say something else, so fix the
  words or the story.
- **The mix.** Krish sets each bucket's share of the board with the sliders in Control Centre (Content, Settings). Each
  save is a dated version in content-engine's `curation_mix_versions`, never an edit; going back is a new save of an old
  version. The gather reads the mix in force once (`curation.read_mix`: `GET /api/board/mix` on the production engine
  with `ENGINE_OPERATOR_TOKEN`, or the defaults in `config/curation-mix.json` when the engine cannot be read, marked
  `source: unread` and said in the run's summary) and writes it into `sources.json` as `curation_mix`.
  `POST /api/week/options` stamps the version on every option it writes, and the board says which version the week was
  made under.
- **Intake stays broad.** Nothing is left out of the pool for its topic. The shares bite only at selection: the hero
  options of each publishing day, the off-day options' fit and the weekly edition's news.
- **A bucket at 0 is what a ban used to be.** It never fills a slot, an option in it fails the fit floor, and
  `board_feed.py gate` refuses it (code `off_beat`, now meaning off the mix, `idea_checks.offbeat_findings`), and the
  story floor refuses it too (`story_floor.offbeat_reasons`, reason `off_mix`). With the
  defaults the policy bucket is at 0, as the old ban was; moving its slider up is how he lets it back in, and the next
  Sunday offers it with no change to any file.
- **The shares fill the board.** Across Monday, Wednesday and Friday the open hero options follow the shares: each
  bucket gets its share of the slots by largest remainder, the best by the story score fills first inside a bucket, a
  bucket with too few strong candidates gives its slots to the next by share, and a sector he emphasised adds a small
  lift (`selection.sector_bonus`, 0.5) to a candidate's rank inside its bucket, never across buckets (`curation.fill`,
  `config/curation-mix.json` `selection`). The gate holds the board to the shares within `selection.tolerance_slots`
  (code `mix`). A week short in any bucket is re-gathered for those buckets (`regather.py buckets`, in
  `.github/workflows/sunday-ideas.yml`). An option he recorded (`kind` `recorded`) is his own words and is never
  refused for its bucket.
- **Outside the sliders.** The fact gate, primary sources, his rejections (his presses, the kill list, the rejected
  lines and the rejection-floor standards) and the blind judges never move with the mix. The judges never read it
  (`apps/control-plane/scripts/check-judges.ts`): the mix says how many of each kind reach the board, the judges say
  which are good. The story floor (`story_floor.py`) does read the mix for one check: from the 7 Dec board it refuses
  a candidate whose bucket is at 0 (`offbeat_reasons`, reason `off_mix`).
- **Dated.** The mix steers from the board of 7 Dec 2026 (`config/curation-mix.json` `from`); a week before it is never
  judged again by a rule that compares it with a mix it was not made under. The story gate (codes `story` and
  `story_floor`) still starts on the board of 30 Nov (`config/story-score.json` `from`); rubric `story-score/2`
  changes how fit is scored, not when that gate starts.

**The off days are the reader's world too** (Krish, 2026-11-26: "Make sure all the good news suggestions and meme
suggestions are also aligned to the new positioning, as well as the carousels."). The good news, the memes and meme
templates, and every off-day carousel, tip, how-to and short are written for the reader in `config/beat.json` `reader`,
by the lines in `config/beat.json` `offdays` (`references/offdays.md`, "Every off day is the reader's world"). Office
and working life is the reader's world now, not a refusal. From the mix's first board `board_feed.py gate` refuses an
off-day option, or a good-news story, only when it sits in a bucket at 0 (`off_beat`, `idea_checks.offday_beat_findings`).

**A mix of businesses and creators, layered where it can be** (Krish, 2026-11-27: "My ideas board has become a little
bit too focused on individual creators and not enough on what it was before, which is businesses and, under the hood,
how AI is changing things."; then, 2026-11-28: "I want a mix, not a lean." and "a mix, or a multilayered combo is better
than one or the other. therein lies the ability to tell better stories."). The reader and the curation mix stay as they
are; this sets which way a Monday, Wednesday or Friday story faces inside them, and each off day's explainers. The line,
the three subjects and the words are `config/lens.json`; read it, never copy it.

- Research both sides: the companies, platforms, funds and markets of any sector and the AI firms, prices and markets
  they run on (asking what AI is changing in how each works: how the work is made, sold, priced, licensed or paid for;
  the weeks of 16 and 23 Nov are that register, "Anthropic made $17 billion in three months and still lost money"), and
  the people, teams, creators and performers and the tools they use.
- Prefer the layered story that carries both: what a label's AI deal does to its artists, how a bank's new model
  changes an analyst's job. It is labelled `both` and counts on each side.
- Each open hero day has at least two options with a business side and two with a creator side (`min_each_per_day`; a
  `both` counts on each), and each off day's explainers at least one of each (`min_each_offday`). Neither side takes over.
- Every hero, and every off-day explainer, carries `"lens": {"subject": "business" | "creator" | "both", "who": "<the
  business or person, by name>", "under_the_hood": "<one plain line: what AI changes in how it works>"}` (an explainer
  needs no `under_the_hood`). Label it honestly: `board_feed.py gate` (`lens`, `scripts/post-pack/lens.py`, from the 7 Dec
  board) refuses a lens missing or unknown, a `who` the option's words never name, a weak `under_the_hood`, a `business`
  or `both` subject whose question, headline, hook and first sentence name no company, label, studio, platform, club,
  league or market, a `business` one led by a creator when its `who` is not a business, a `both` one that names no
  creator, and a day short of either side. A day he has already answered is never checked, and an idea from his own
  words or his Inspiration tick is his: write its lens, but the gate never checks or counts it.

**What is actually happening in the world** (Ruling, Krish, 2026-11-28: "Ultimately that week's ideas, memes, and
carousels should be aligned to what is actually happening in the world."). The news hub carries three trend lanes above
its sectors, money, behaviour and technology (`config/hub-sources.json` `trends`), each with its checked stories and a
line of what is moving and why; the gather reads them into `sources.json` as `hub.trends` and the lanes' stories into
`hub.items` with their `trend`. Start the week's research there, then from the big trends of the fortnight.
Check current research_questions and format_routes against independent originals before choosing the beat. Read any changes first. The discovery counts describe the idea pool only.
The gather also reads the AI observatory's weekly reading into `sources.json` as `ai_trends` (`trend_tie.read_ai_trends`):
momentum and counts only, by domain, mover and series, `not_read` with its reason when Control Center cannot be read. It
says which way things are moving; it is never a trend's source, and no call, claim or score from the observatory ever
reaches an idea (Ruling, Krish, 2026-12-03: calls are internal only).

- Every open Monday, Wednesday and Friday option, and every open off-day option but the Saturday good news (memes and
  shorts included), carries `"trend": {"lane": "money" | "behaviour" | "technology", "line": "<the trend it follows, one
  plain line>", "source_url": "<an https page that shows it>", "date": "<YYYY-MM-DD>"}`. `board_feed.py gate` (`trend`,
  `scripts/post-pack/trend_tie.py`, from the 14 Dec board; the words are `config/trend-tie.json`) refuses an option with
  no trend, a lane that is not one of those three, a line under eight words, longer than a line or its so-what again, a
  source that is not https, or a date more than 21 days before the week starts or after it. A meme's trend is the AI
  moment its caption is about. An idea from his own words or his Inspiration tick is his and is never checked.

**How to add a bucket or a sector.** A pull request carrying his ruling adds the row to `config/curation-mix.json`
(its label, what it holds, its cues, its share in `defaults`) and bumps `rev`; the daily sweep
(`/api/curation/sweep`) and the next gather tag every idea again under the new rev, and his next save gives it a slider.
Never a keyword list of a skill's own, and never a bucket chosen by a model at run time
(`docs/CONTENT_ENGINE.md`, "The curation mix").
