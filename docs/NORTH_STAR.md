# North star

Status: Current
Owner: Krish Raja
Last verified: 2026-12-21

Serves: the goal "Leaders name Mindmake first when asked who helps with AI", which is one of Krish's goals (they are kept in ai-harness `state/goals.yaml`). It makes the articles, posts and videos for Krish's publication, Make Your Mind Up. The goal comes from this line of his Ikigai, which is his written purpose, in his own words: "I see what is coming before it is obvious and make it legible to people while it still counts."

Job: turn one sitting with Krish each week into finished articles, posts and videos, while he spends less than an hour deciding what goes out.

Read this before changing anything in this repository. Every other document
here describes a part of the system; this one says what the whole system is
for, so that a part is never optimised against the whole.

## Horizon

> By 1 March 2027, the engine runs as a full creator studio: every piece becomes an essay, a Short and a carousel at 10/10, and Krish spends under an hour a week deciding.

Set by Krish on 18 October 2026, and not reached yet. Everything below serves it, every session in this repository works toward it, and only Krish changes it.

## The number

**Finished assets published through the engine per week (essays, Shorts, carousels), each passing the 10/10 judges**: 30 by 1 March 2027, on a front-loaded weekly ladder. Checkpoints: 1 Feb 2027: 15; 1 Mar 2027: 30.

Ruling (Krish, 2026-12-21): "Sort out absolutely everything per your recommendation." Under it, the session that asked for a new date set this one: 1 March 2027, replacing 30 November 2026, which was missed. It restarts from four a week, the old ladder's second rung, because nothing has been published since 13 November. The target is unchanged.

```yaml north-star-metric
metric: "Finished assets published through the engine per week (essays, Shorts, carousels), each passing the 10/10 judges"
unit: count
direction: up
target: 30
deadline: 2027-03-01
ladder_shape: front-loaded
source: "Control Center content_ideas.published_at, last 7 days"
status: active
ladder:
  - [2027-01-04, 4]
  - [2027-01-11, 7]
  - [2027-01-18, 10]
  - [2027-01-25, 12]
  - [2027-02-01, 15]
  - [2027-02-08, 18]
  - [2027-02-15, 22]
  - [2027-02-22, 26]
  - [2027-03-01, 30]
```

Urgency (U1 to U5) is worked out every week from where the number stands against that week's target, by [the harness contract](https://github.com/krishanraja/ai-harness/blob/main/contract/north-star-metric.md). Set by Krish on 23 October 2026.

## The objective, in Krish's words

Stated on 2026-09-24, at the start of the first live walk of the engine
(`docs/walks/2026-09-three-piece-walk.md`, section 5):

> "the objective is to train each part of the content ideation, curation,
> iteration, channel selection & copywriting > postproduction so the engine
> can know how to assist me 10/10 at every step, and also learn from every
> live run too. A good example of this is how and when we should make
> interactive artifacts, what they should look like, what the signature tone
> and voice of a carousel format should look like, what the humour and
> delivery of a video short should feel like, etc etc, how a video should be
> post produced in different circumstances (speed vs effort) and so on. Your
> job is to act like a world class creator production team for me and build
> the engine that will build the media business with me"

And on what the machine should do before a piece reaches him, recorded in
`apps/control-plane/api/judge/ladder.ts`:

> "the judges should literally judge, in the machine, before it's presented
> to me for triage with the judges scores. I should always be able to review
> and override on things that score between a 7>9 out of 10 if the machine
> could not find a way to improve the story to get it to a 10/10 itself first
> by going deeper, finding contrarian evidence, asking why."

## Mindmake's canon, for reference only

Mindmake is Krish's AI advisory, education and products business. Its mission
and the reader everything is aimed at are held as code in
`apps/control-plane/api/_mission.ts` (a copy of Control Center's; the upstream
canon is `krishanraja/mindmake`, `project-documentation/00_NORTH_STAR.md`):

- Mission: "Build the company that gives leaders their edge back before what
  is coming takes it, and sell it at scale with my name on it."
- Purpose: "I see what is coming before it is obvious and make it legible to
  people while it still counts."
- The face, the one reader the work is pictured on: "A senior leader who will
  not admit to anyone that they are not ready for what is happening.
  Concretely: leaders of PE and VC backed media, adtech and data businesses
  Krish already knows."
- The engine's job in that plan, job 4 of 5 ("Feed the demand engine"): "Turn
  every room, keynote and podcast into one published piece a week aimed at the
  face, with sources."

The engine exists to make that publication, and the video and carousel work
cut from it, run at the standard Krish would set himself.

## What that means, plainly

This repository is the engine behind makeyourmindup, the publication (Substack,
with its site at makeyourmindup.ai), a makeyourmindup product, not a Mindmake one
(Ruling, Krish, 2026-10-28), and the video and carousel work made from it. It should behave
like a world-class production team working for one person. It finds what is
worth saying, argues for the best version of it, writes it in his voice to
the mandate of the right subchannel, turns it into the right formats, and
hands him finished work to decide on. Every decision he makes teaches it to
do the next piece better.

Two measures tell you whether the engine is doing its job:

1. **Pieces reach the public.** A piece that meets its subchannel's mandate,
   in his voice, with its evidence dated and attributed, gets published by
   Krish. As of 2026-09-25 no piece has ever been published through the engine
   (`content_ideas.state = 'published'` count: 0). The machinery that chooses
   what to write is mature; the path from a chosen idea to a finished piece
   was walked for the first time on 2026-09-24.
2. **The engine agrees with Krish more often over time.** Each judge's
   prediction is scored against what he actually decided
   (`judge_calibration`), and each correction he makes becomes, with his
   approval, a rule the engine follows next time.

When a choice of work is open, prefer the work that moves a real piece
closer to published, or that makes the engine learn from a decision Krish
actually made. New machinery that serves neither can wait.

## The chain the engine is trained on

Each link is a stage Krish named. "10/10" means the engine does the work of
that stage to the standard he would set, shows its reasoning, and leaves him
only the decision.

| Stage | What the engine does | Where it lives |
|---|---|---|
| Ideation | Collects signals, stories and research; turns them into seeded ideas | `apps/control-plane` (collectors, feeds, research routes) |
| Curation | Judges each idea blind with a panel, repairs what it can, routes it to a subchannel, ranks what is ready | `apps/control-plane` (judge ladder, router); Control Center shows the ranked list |
| Drafting and iteration | Drafts to the subchannel's mandate from everything curation found; rewrites on direction; final pass and draft judges check it | `apps/control-plane` (`draft`, `revise`, `final-pass`, `judge`) |
| Channel selection and copy | Chooses the formats a piece should take and writes each one natively | `apps/control-plane` (channel cuts, production brief) |
| Production | Turns an approved brief into a Short or a carousel through gated stations | the Studio: `packages/`, `apps/runner`, `apps/renderer` |
| Post-production | Treatment, styleframes, animatic, render, QA, platform packages | the Studio |
| Publishing | Nothing publishes itself. Krish posts, or approves a private upload | Krish |
| Learning | Records what he decided, scores the judges against it, proposes rules for his approval | the edit ledger and `judge_calibration` (content); the Studio learning spine (media) |

`docs/SYSTEM_MAP.md` has the full map, with every route and table.

## The rules that make the learning honest

These rules exist so that the engine learns Krish's taste and never an
imitation of it. They are hard rules and outrank convenience.

1. **Only Krish's decisions are taste.** Anything an agent or the engine does
   by itself is an observation. In the content ledger that means
   `actor = <agent client>` and `confirmation_state = 'observation_only'`,
   and the weekly compiler never learns from such rows
   (`apps/control-plane/api/_editEvents.ts`, `operatorAttribution`).
2. **Every durable taste rule needs his explicit approval** (`AGENTS.md`).
   A rule starts as a proposal, may be trialled, and becomes active only when
   he approves it and it lands in code or configuration.
3. **Silence is not feedback** (`docs/ENGINE_SESSION.md`). No answer is never
   recorded as a preference, and an agent never writes that he expressed a
   preference he did not state.
4. **Approve, drop and publish are his.** An agent may relay a decision he
   made in words (`decided_by: 'Krish'`); it may never take one.
5. **The mandate is the test.** Each subchannel's mandate lives in the
   database (`venture_formats.mandate`) and is read live by every drafting and
   checking stage. No document or prompt keeps a copy that could drift.

## The publication it serves

The publication is **makeyourmindup** (Krish, 2026-09-25): hosted on Substack,
with its cover page at makeyourmindup.ai. How it looks, sounds and moves on every
surface is in `docs/CREATIVE_IDENTITY_UPGRADE.md`.

Its North Star, and the reader it is written for (Ruling, Krish, 2026-12-04: "business leaders broadly, sliders
replace the bans, go"; written into this file on his word that day, "Do both"):

> By December 2027, makeyourmindup is the publication business leaders pay to read on what AI is doing to how their businesses make money. 50,000 people who make the calls read it, and the publication is worth owning on its own.

That line is worded from his ruling, not approved word for word; his own words are quoted above. Only the reader
widens. The engine's horizon, its number, the subchannels and their cadence above and below do not change. The face in
Mindmake's own canon (the senior leader quoted above) stays Mindmake's; for this publication and everything the engine
chooses, the reader is business leaders broadly, in every sector. The line is held as data in `config/beat.json` (its
`reader` row), which the relevance filter (`apps/control-plane/api/_relevance.ts`), the reader and paying-reader (key
buyer) judges (`apps/control-plane/api/_judges/roster.ts`, `panel-v4`) and the humour check
(`scripts/post-pack/humour_check.py`) all read, so no prompt keeps its own copy.

What the reader sees is set by the curation mix, not by any ban: eight buckets (economics, investors, what it means for
leaders, practical advice, capabilities, technical trends, creativity, policy) whose shares Krish sets with sliders in
Control Centre, Content, Settings, each save a dated version (`config/curation-mix.json`;
`.agents/skills/plan-week/references/beat.md`). The mix decides how many of each kind of story reach the board; the
judges decide which are good and never read it.

The 26 Nov 2026 line it replaces (approved by Krish that day, "I approve the lines"), kept as history:

> By December 2027, makeyourmindup is the publication the creative, arts, music, entertainment, media and sports industries pay to read on what AI is doing to how their work makes money. 50,000 people who make the calls or make the work read it, and the publication is worth owning on its own.

### Why it exists, and what makes it different

(approved by Krish, 27 Nov 2026; the second line is history since his 4 Dec ruling widened the reader)

- **Why it exists:** "makeyourmindup exists so the people who make the work, and the businesses around them, use AI rather than get used by it: what it lets them make, earn and express, and who gets paid."
- **Why the creative industries** (history, 27 Nov to 4 Dec 2026): "These industries run on creativity, and AI is changing how creative work makes money: who gets paid, what it costs, who wins the market. Our AI Music breakdown showed how much these readers want that explained." Creativity and the creative industries are now one bucket of the mix, at the share he sets.
- **What makes it different:** "We don't hand you a verdict. Every piece climbs five whys from one story to how the money moves, so you make your own mind up. Positive about what AI lets makers do, honest about who gets paid."

Three subchannels, each with a standing question and a mandate that decides
the structure and the close of every piece. The mandates are authoritative
only in `venture_formats`; the lines below are orientation.

| Subchannel | The question it asks | The reader changes... | Cadence (live table, 2026-10-05) |
|---|---|---|---|
| mind.the.gap | What is the pattern, and what does it mean is coming? | how they think or what they expect | Fridays, 1 a week; the hero subchannel |
| follow.the.money | Where does the money move, and who ends up better or worse off? | a price, a budget or a contract | Mondays, 1 a week |
| under.the.hood | What actually goes together in a shipped thing, and why did this one work? | what they build or buy | Wednesdays, 1 a week |

The days swapped on 2026-10-05. Krish: "Let's just make follow the money
permanently a monday thing, and swap it out." Until then under.the.hood ran on
Mondays (since 2026-09-26) and follow.the.money on Wednesdays. Each subchannel
kept its colour, sticker, promise and question.

From 25 Nov 2026 (v5) the day colours, pills and series names are retired on
every public surface; the subchannels stay as internal routing.

Krish's own one-line version (2026-09-24, recorded in Control Center's
`NOW.md`): "follow.the.money is how to make money with AI, under.the.hood is how to
build with it, mind.the.gap is the patterns and where they lead".

The right-hand column is the boundary rule, and it settles every contested
subject: the question decides, never the surface. `general` and `either` are
holding rows, never destinations. Retired names and their live equivalents
are in `docs/GLOSSARY.md`.

## What the engine is not

Each line is a rule already written elsewhere in this repository; the source
is named so it can be checked.

- An autopublisher. Public publishing is never automatic (`AGENTS.md`).
- A source of taste. It proposes; Krish decides; the record shows why
  (`AGENTS.md`, `docs/ENGINE_SESSION.md`).
- A second dashboard. Control Center (`krishanraja/control-center`) is where
  Krish works, and this repository serves it (`AGENTS.md`).
- A memory of chats. It keeps structured decisions and exact feedback
  excerpts, never a transcript (`docs/ENGINE_SESSION.md`).
