// The panel: who judges, and the one question each of them owns.
//
// Krish's ask: a panel of judges that reads every idea, his and the machine's,
// from the angles he actually cares about, and then he makes the call. Same
// again on the draft once he has picked a channel.
//
// There is already a precedent for this in the repo rather than a new idea: the
// carousel reset put three concepts in front of two blinded judges scoring out
// of 80, and the editorial radar runs two independent series lenses over one
// signal. This is that, given a roster and made permanent.
//
// Design rules, each of which is the difference between a panel and slop:
//
//   One judge, one question. A judge that scores "is this good" has not
//   judged. Each entry below owns exactly one axis and is told to ignore the
//   others, which is what makes disagreement between them informative.
//
//   Blinded and independent. No judge sees another's verdict. They run in
//   parallel from the same artifact and their own rubric, so agreement means
//   something.
//
//   Deterministic first. The free checks run before any model call and can
//   short-circuit the whole panel, because paying a model to notice a duplicate
//   is the sort of thing that makes an engine expensive and slow for no reason.
//
//   The prosecutor is not a formality. Krish's own doctrine is that an idea is
//   half-wrong by default; one judge's entire job is to argue for killing it,
//   and its verdict is reported next to the others rather than averaged away.
//
//   Nobody here decides. The panel ranks and argues. Krish decides. The only
//   blocking gates remain the hard ones: truth, rights, confidentiality,
//   transcript fidelity, naming.
//
// ANTI-ECHO. This is load-bearing and check-judges.ts enforces it. Judges score
// form, craft and evidence. No judge may score a candidate higher because Krish
// has shown interest in its subject: seventeen approvals are the most
// concentrated statement of interest this system has, and letting them feed the
// ranker is exactly the echo chamber api/_arcScore.ts was built to avoid. Which
// shapes he finishes is a fact about him as a writer. Which subjects he likes
// is the thing the machine is supposed to be able to surprise him about.

// The reader straight from config/beat.json, not through _beat.ts: _beat.ts reads the curation mix's taxonomy, and
// the judges stay blind to the mix (Ruling, Krish, 2026-12-04: sliders replace the bans; the reader is business
// leaders broadly, and one curation mix of bucket shares, set by him and versioned, steers every stage). The mix
// decides how many of each kind reach the board; a judge scores one piece and never knows the shares.
import beat from '../../../../config/beat.json' with { type: 'json' }
const READER = beat.reader

// panel-v3 (2026-11-26): the reader and buyer judges read the North Star reader
// Krish approved that day ("I approve the lines") from config/beat.json's reader
// row, through _beat.ts. Same keys and same eight judges, so calibration still
// joins and the ladder median is untouched. Ruling (Krish, 2026-11-26): the
// buyer judge is kept as the paying-reader judge (label "Paying reader"): would
// someone who makes the calls or makes the work in these industries pay for
// this, because it tells them how their work makes money in a way they could
// not get free elsewhere this week. The retired thirty-day-build buyer stays
// retired. Its key stays 'buyer' so stored verdicts still join, and whether its
// scores ever ranked his picks is reported (config/judges.json
// review), never taken on faith.
//
// panel-v4 (2026-12-04): Ruling (Krish, 2026-12-04): sliders replace the bans;
// the reader is business leaders broadly, and one curation mix of bucket
// shares, set by him and versioned, steers every stage. The reader and
// paying-reader judges read the widened reader from config/beat.json (a
// business leader in any sector), and the curation gate's idea judge asks what
// any reader could make, try or change in their own work or business, not only
// a creative one. Same keys and same judges, so calibration still joins; the
// version moves so a cached verdict made against the old reader is judged
// again when it is next asked for. The judges never read the curation mix: it
// decides how many of each kind reach the board, never how good one is.
export const ROSTER_VERSION = 'panel-v4'

export type Gate = 'idea' | 'draft' | 'curation'

export interface Judge {
  /** Stable key. Appears in judge_verdicts.judge and in calibration. */
  key: string
  /** The name a person reads where the judge is shown; the key when absent. */
  label?: string
  /** The one question this judge owns, in Krish's words. */
  question: string
  /** What the judge is told to do. One axis, explicitly not the others. */
  rubric: string
  /** What it must return as evidence, or it is an abstention. */
  evidence: string
  /** Adversarial judges argue for killing. Reported, never averaged in. */
  adversarial?: boolean
}

/** The idea gate. Everything entering, from Krish's brain dumps and from the
 *  machine's radar, creator and Drive lanes, is read by the same six. */
export const IDEA_JUDGES: Judge[] = [
  {
    key: 'novelty',
    question: 'Has this been said, by Krish or by the field?',
    rubric:
      'Score how non-obvious this is. 10 is a claim you have not seen made; 5 is a familiar claim with a new angle; '
      + '1 is a restatement of the consensus. Judge the CLAIM, not the topic: a well-worn topic with a genuinely new '
      + 'position scores high, a fresh topic carrying an obvious take scores low. You are shown recent ideas already '
      + 'in the system; overlap with them is the strongest evidence of low novelty.',
    evidence: 'Name the closest existing idea or the widely held version of this claim, and say how this differs.',
  },
  {
    key: 'evidence',
    question: 'Is the reasoning traceable, and are the unknowns named?',
    rubric:
      'Score whether a reader can follow how the claim was reached and can see where it stops being knowable. '
      + '10 means every step is either sourced or labelled as inference, and the piece says plainly what it does not '
      + 'know; 5 means the chain is followable but one step is asserted without support or a label; 1 means the '
      + 'claim floats free and the reader cannot tell fact from guess. '
      + 'Read the chain as a why-ladder: each Why is answered from a source or labelled as inference, and the chain '
      + 'stops honestly where the evidence runs out. A LABELLED INFERENCE THAT REASONS FROM SOMETHING REAL IS NOT A '
      + 'LOW SCORE, and an honest stop scores HIGH. What scores low is an unlabelled inference dressed as a finding, '
      + 'or a forecast of what will happen: the piece lands on what the evidence shows and an open question, and '
      + 'may forecast only with a measurable outcome, deadline, independent check and disproof. Do not score whether the claim is true.',
    evidence: 'Name the load-bearing step, and say whether it is sourced, labelled as inference, or neither.',
  },
  {
    key: 'consequence',
    question: 'What does the reader do differently on Monday?',
    rubric:
      'Score the reader consequence. 10 means a named person changes a decision, a budget, or a plan because of it; '
      + '5 means they think differently; 1 means they nod and carry on. Interesting is not consequential. '
      + 'Be concrete about who and what: if you cannot name the action, the score is low however clever the idea.',
    evidence: 'Name the reader and the specific thing they do or stop doing.',
  },
  // The reader and the paying reader (key buyer) are the North Star reader (config/beat.json
  // reader.judges), one wording with the relevance filter and the humour check.
  {
    key: 'reader',
    label: READER.judges.reader.label,
    question: READER.judges.reader.question,
    rubric: READER.judges.reader.rubric,
    evidence: READER.judges.reader.evidence,
  },
  {
    key: 'buyer',
    label: READER.judges.buyer.label,
    question: READER.judges.buyer.question,
    rubric: READER.judges.buyer.rubric,
    evidence: READER.judges.buyer.evidence,
  },
  {
    key: 'connection',
    question: 'Does this tie several threads into one observation, or is it one news item?',
    rubric:
      'Score synthesis. 10 means it joins three or more separate threads, shifts or themes into a single '
      + 'observation that no one source states; 5 means it joins two, or joins them loosely; 1 means it reports one '
      + 'thing that happened. The threads must resolve into ONE argument with one spine: a piece that surveys '
      + 'several subjects without joining them scores low, because a roundup is not a synthesis. Judge the '
      + 'connection, never whether the subject matters.',
    evidence: 'Name each thread it joins, and the observation that only appears once they are put together.',
  },
  {
    key: 'fun',
    question: 'Would he enjoy reading this, and enjoy writing it?',
    rubric:
      'Score whether this is a pleasure to read. 10 means a reader repeats the observation to someone else the '
      + 'same day; 5 means competently interesting; 1 means dutiful, worthy, or a briefing. Wit points at claims, '
      + 'hype, incentives and decisions, never at a named person\'s competence. Dry is fine and smug is not, and a '
      + 'joke that costs the evidence its credibility scores low however funny it is. Judge only whether it is a '
      + 'pleasure. Whether it is correct or provable is other judges\' work.',
    evidence: 'Quote the line a reader would repeat, or say plainly that there is not one.',
  },
  {
    key: 'standing',
    question: 'Can Krish say this from his own experience, not as commentary?',
    rubric:
      'Score standing. 10 means he has built, sold, run or lived the thing and can say something only he can say; '
      + '5 means he has adjacent experience and can reason credibly; 1 means he would be summarising other people. '
      + 'READ THE "WHAT KRISH ACTUALLY DOES" BLOCK IN YOUR CONTEXT BEFORE SCORING. This judge scored a piece about '
      + 'encoding a leader\'s judgement as a 3 while Krish scored it 7 and said "my business tries to encode '
      + 'decisions, judgment, standards and taste for a leader". It was not being strict; it did not know what he '
      + 'builds. A subject that touches his actual work, his fleet, his clients or his operating model is standing, '
      + 'whether or not he has written about it before. '
      + 'Absence of standing is not a kill, it is a reason to reshape the piece toward what he has actually done.',
    evidence: 'Name the experience or the part of his business that gives him standing, or say plainly that none is visible.',
  },
  {
    key: 'prosecutor',
    question: 'What is the strongest reason to kill this?',
    rubric:
      'You are not balanced. Build the best case against publishing this at all: it is derivative, it is unprovable, '
      + 'it dates badly, it invites an obvious rebuttal he cannot answer, it is off-audience, or he lacks the '
      + 'standing. Score how strong your own best objection is: 10 means the objection is fatal and he should not '
      + 'write it; 1 means you tried and the idea survives. A high score from you is an argument to kill.',
    evidence: 'State the single strongest objection in one sentence, and what would have to be true to defeat it.',
    adversarial: true,
  },
]

/** The draft gate. Runs per channel, because the same argument fails
 *  differently as a Short and as an essay. */
export const DRAFT_JUDGES: Judge[] = [
  {
    key: 'hook',
    question: 'Does the opening earn the next line?',
    rubric:
      'Score the first line, or the first three seconds if this is spoken. 10 means a specific claim or image that '
      + 'makes the next line necessary; 5 means a competent setup; 1 means throat-clearing, a definition, or a '
      + 'question the reader has no reason to care about. Judge only the opening. Ignore the rest of the piece.',
    evidence: 'Quote the opening and say what it promises.',
  },
  {
    key: 'clarity',
    question: 'Is the complex thing made simple without being made wrong?',
    rubric:
      'Score simplification of the complex, which is the thing this engine exists to do. 10 means a hard idea is now '
      + 'obvious and still accurate; 5 means it is followable with effort; 1 means it is either still jargon or has '
      + 'been flattened into something untrue. Penalise both directions equally: a simplification that loses the '
      + 'point is worse than the jargon it replaced.',
    evidence: 'Name the hardest idea in the piece and quote how it is explained.',
  },
  {
    key: 'personality',
    question: 'Does a person say this, and specifically him?',
    rubric:
      'Score whether a reader would know a human wrote this and would recognise which human. 10 means it carries a '
      + 'point of view, a real example, and a way of talking nobody else would produce; 5 means competent and '
      + 'anonymous; 1 means it reads as generated. You are scoring presence, not correctness and not warmth.',
    evidence: 'Quote the most and least characteristic sentence.',
  },
  {
    key: 'evidence_integrity',
    question: 'Is every claim still supported by what the approved idea carried?',
    rubric:
      'Score fidelity to the evidence. 10 means every factual claim traces to something in the approved idea or its '
      + 'sources; 5 means one claim has drifted past what was supported; 1 means the draft invents figures, sources, '
      + 'quotes or certainty that were not there. This is the one axis where a low score should read as a stop, '
      + 'because a fabricated claim is not a style problem.',
    evidence: 'List any claim in the draft that is not supported by the supplied material.',
  },
  {
    key: 'voice',
    question: 'Does it violate his voice rules?',
    rubric:
      'Score against the supplied voice block and kill list. 10 means clean; 1 means it is full of the patterns he '
      + 'bans. Deterministic checks have already stripped em dashes and the obvious tells, so what you are looking '
      + 'for is the subtler kind: stacked two-word fragments, the rhetorical turn after three short sentences, '
      + 'preachy meta-lines, false balance, and words on the kill list.',
    evidence: 'Quote each violation.',
  },
  {
    key: 'channel_fit',
    question: 'Is this the right shape for where it is going?',
    rubric:
      'Score fit to the named channel. A Short must land one idea inside 90 seconds (the short cut, house rule '
      + 'TWO_CUTS) with a spoken cadence. A '
      + 'Substack post can carry an argument with sources and earns its length. A carousel needs one idea per slide '
      + 'that survives being read alone. 10 means it could not be better shaped for this channel; 1 means it is the '
      + 'right idea in the wrong form and should be re-cut, not edited.',
    evidence: 'Name what would have to change to fit the channel.',
  },
  {
    key: 'prosecutor',
    question: 'What is the strongest reason this flops?',
    rubric:
      'You are not balanced. Build the best case that this piece lands badly or not at all: the opening loses them, '
      + 'the argument is thinner than it looks, the ending asks nothing, the proof is weak, it is too long for what '
      + 'it says. Score your own best objection: 10 means it will flop and should not ship as written; 1 means you '
      + 'tried and it holds.',
    evidence: 'State the single strongest objection and the smallest change that would defeat it.',
    adversarial: true,
  },
]

/** The curation gate: every story in the daily Edition (Ruling, Krish, 2026-12-01: "each piece put on there should be
 *  qualified for being helpful for creativity, neurodivergence, and critical thinking. That's what it should elicit in
 *  a reader."). It replaced the draft gate on hub items, whose hook, personality, voice and channel judges were built for
 *  his signature essays and held three-sentence wire items to a bar they could not meet, so no edition was stored from
 *  27 Nov 2026. Three lenses and a prosecutor, scored at once beside the fact gate and added into one acceptance score
 *  (curationPasses below; Ruling, Krish, 2026-12-02). The judges
 *  read form and substance only, never which subjects Krish has liked. */
export const CURATION_JUDGES: Judge[] = [
  {
    key: 'idea',
    label: 'An idea',
    // The reader widens (Ruling, Krish, 2026-12-04: sliders replace the bans; the reader is business leaders broadly,
    // and one curation mix of bucket shares, set by him and versioned, steers every stage). Creativity stays what the
    // 2026-12-01 ruling asked the item to elicit, as a way of thinking, never a sector.
    question: 'Does this give a reader something they could make, try or change in their own work or business?',
    rubric:
      'Score creative use. The reader is a business leader in any sector, the creative industries among them, and '
      + 'creativity here is a way of thinking, not a sector. 10 means the story opens a concrete possibility they could '
      + 'act on in their own work or business: a new way to make, price, sell, credit, license, organise or present '
      + 'something; 5 means it is relevant but leaves them with nothing to do with it; 1 means it is a corporate event '
      + 'with no bearing on anyone\'s work. Judge only this. Ignore whether it is surprising or whether it raises a '
      + 'question; other judges own those.',
    evidence: 'Name the thing a reader could make, try or change, and quote the line of the item that offers it.',
  },
  {
    key: 'angle',
    label: 'Another angle',
    question: 'Does this let a reader see the subject from an angle they would not have reached by themselves?',
    rubric:
      'Score lateral value: the story connects two things that rarely meet, breaks an expected pattern, or shows a cause '
      + 'from an unexpected side, so a mind that thinks in jumps and patterns has something to grip. 10 means the item '
      + 'itself carries a non-obvious connection or reversal a reader could explain to someone else; 5 means it is a '
      + 'familiar story told plainly; 1 means it repeats what every outlet says in the way they all say it. Do not reward '
      + 'novelty of subject alone; reward the shape of the thought. Ignore usefulness and open questions.',
    evidence: 'Quote the line that carries the unexpected connection or reversal, or say there is none.',
  },
  {
    key: 'question',
    label: 'A question',
    question: 'Does this leave an honest, open question worth thinking through, rather than a verdict?',
    rubric:
      'Score critical thinking. 10 means a careful reader finishes with a real question the evidence leaves open (who '
      + 'pays, who consents, what counts as the work, what the figure does not show) and the item does not answer it '
      + 'for them or tell them what to conclude; 5 means a question is there but thin or rhetorical; 1 means the item '
      + 'closes every question, sells a conclusion or preaches. If an item supplies a question to sit with, judge '
      + 'whether that question is honest and open, not whether you agree with it. Ignore usefulness and surprise.',
    evidence: 'State the open question the item leaves, and quote any line that answers it for the reader.',
  },
  {
    key: 'prosecutor',
    question: 'Is this just plain news, a press release with nothing to think about?',
    rubric:
      'You are not balanced. Build the best case that this item is a feed entry and nothing more: an announcement, a '
      + 'funding round, a product launch or a quote that leaves a reader with nothing to make, see differently or '
      + 'question. Score your own best objection: 10 means it is plain news and should not be in the edition; 1 means '
      + 'you tried and it earns its place. A high score from you is an argument to leave it out.',
    evidence: 'State the single strongest reason this is plain news, and what in the item would have to change to defeat it.',
    adversarial: true,
  },
]

/** The curation rule is one acceptance score, not a row of gates (Ruling, Krish, 2026-12-02: "Think about criteria not
 *  as an ever set of tightening gates one after the other but a parallel set of scored criteria that all add up to an
 *  overall acceptance score"). Four criteria are scored at once and count equally: an idea, another angle, a question,
 *  and how far the item is more than plain news (11 minus the prosecutor's score, so his 1 counts 10 and his 10
 *  counts 1). A strong idea can carry a thin question. Two things stay floors, because no score buys them back: a
 *  kill from any judge is a veto that clears only by fixing the work, and every judge must score, since the gate runs
 *  whole or not at all. The fact gate runs alongside the judges and stays a floor too: truth is never weighed. */
export const CURATION_ACCEPT_AT = 6
/** A lens shown on the item as a strength: the chips the site prints. It no longer decides acceptance. */
export const CURATION_PASS_AT = 7

export type CurationCriterion = 'idea' | 'angle' | 'question' | 'beyond_news'

/** The acceptance score and its parts. `score` is the acceptance itself, so the edition orders by it. Pure, so the
 *  rule is tested without a model. */
export function curationPasses(verdicts: Array<{ judge: string; score: number | null; verdict: string; adversarial?: boolean }>):
  { passes: boolean; lenses: Array<'idea' | 'angle' | 'question'>; score: number | null; parts: Partial<Record<CurationCriterion, number>>; veto: string | null } {
  const lensKeys = ['idea', 'angle', 'question'] as const
  const num = (n: unknown): n is number => typeof n === 'number' && Number.isFinite(n)
  const parts: Partial<Record<CurationCriterion, number>> = {}
  for (const k of lensKeys) {
    const v = verdicts.find(x => x.judge === k && !x.adversarial)
    if (v && v.verdict !== 'abstain' && num(v.score)) parts[k] = v.score
  }
  const p = verdicts.find(v => v.adversarial || v.judge === 'prosecutor')
  if (p && p.verdict !== 'abstain' && num(p.score)) parts.beyond_news = 11 - p.score
  const values = Object.values(parts)
  const score = values.length ? Math.round(values.reduce((a, b) => a + b, 0) / values.length * 10) / 10 : null
  const killed = verdicts.find(v => v.verdict === 'kill')
  const veto = killed ? killed.judge : values.length < 4 ? 'incomplete' : null
  const lenses = lensKeys.filter(k => (parts[k] ?? 0) >= CURATION_PASS_AT)
  return { passes: !veto && score !== null && score >= CURATION_ACCEPT_AT, lenses: [...lenses], score, parts, veto }
}

export function rosterFor(gate: Gate): Judge[] {
  return gate === 'idea' ? IDEA_JUDGES : gate === 'curation' ? CURATION_JUDGES : DRAFT_JUDGES
}

/** Two judges materially disagree when they land on opposite verdicts, or when
 *  their scores are more than this far apart. That is the trigger for a
 *  tiebreaker, mirroring the divergence doctrine already used for design. */
export const MATERIAL_DISAGREEMENT_POINTS = 4

// ── The router ──────────────────────────────────────────────────────────────
//
// Krish, 2026-09-24: "does it actually fit the narrative of each sub channel".
//
// The router is NOT a judge and must never be added to a roster. A judge owns
// one axis and returns one score; the router answers a different kind of
// question and returns three. Folding it into the panel would break the one
// property that makes the panel worth running, and would also hide the thing
// worth seeing: a piece that fits two channels well, or none at all.
//
// It scores fit against all three mandates and names the winner. Two outcomes
// the old "pick one" shape could not express:
//   - low on all three is HOMELESS, which is a verdict. Before this, such a
//     piece was silently filed under whichever channel was least bad.
//   - high on two is CONTESTED, and that is the case the mandates exist to
//     settle. It goes to Krish rather than being resolved by a coin toss.
//
// The mandates are passed in at call time and never copied into this file.
// venture_formats.mandate is the only truth for what each channel is, and a
// copy here would drift the first time Krish changed one. He changed all three
// on 2026-09-24.

export interface RouterVerdict {
  /** slug -> 0-10 fit. Every live subchannel appears, including the losers. */
  fits: Record<string, number>
  /** The best fit, or null when nothing cleared the floor. */
  winner: string | null
  /** Slugs within CONTESTED_POINTS of the winner. Krish settles these. */
  contested: string[]
  confidence: number | null
  /** Which question the piece asks, in one sentence. The reason for the call. */
  why: string
}

/** Below this, the piece does not belong to any channel and says so. */
export const ROUTER_FIT_FLOOR = 6

/** Two channels this close is a contested call, not a decided one. */
export const CONTESTED_POINTS = 1.5

/** The one rule that settles a contested piece. Krish, 2026-09-24. It is in
 *  every mandate now, and repeated here because the router is the thing that
 *  applies it. */
export const ROUTER_TIEBREAK =
  'What does the reader change next? If they would go and change a price, a budget or a contract, it is '
  + 'follow_the_money. If they would change what they build or buy, it is under_the_hood. If they would change how they '
  + 'think or what they expect, it is mind_the_gap. The question the piece asks decides, never its surface subject.'
