// Checks the beat (api/_beat.ts) in BOTH directions, against the curation mix.
// A guard that over-blocks is as damaging as one that under-blocks, so the
// on-beat cases matter as much as the off-beat ones.
//   npx tsx scripts/check-teardown-beat.ts
//
// Ruling (Krish, 2026-12-04): sliders replace the bans; the reader is business
// leaders broadly, and one curation mix of bucket shares, set by him and
// versioned, steers every stage. Until then the OFF list below held a model
// launch, a benchmark, an enterprise pilot, a funding round and an open-source
// release, all refused by topic. Those are now the capabilities and investors
// buckets, on the beat under the default mix, and the one bucket the defaults
// hold at 0 is policy (governance, regulation, security, safety, breaches). So
// OFF is the policy stories, and the mix cases prove the bans really are
// sliders: capabilities at 0 blocks a launch, policy above 0 lets a regulation
// story back in, with no code change.
//
// moneyMechanism is the Follow the money series' fit ("the event is never the
// story"), checked in both directions too: it is what the radar and the
// creator-post lane ask of a money_of_ai candidate, never an intake ban.
import { moneyMechanism, onTeardownBeat } from '../api/_beat.js'
import { defaultMix } from '../api/_curationMix.js'

// Off the beat under the default mix: the policy bucket, at 0.
const OFF: [string, string][] = [
  ['EU AI Act compliance deadline arrives for general purpose models', '18 months to comply'],
  ['Data breach at AI chatbot firm exposes customer records', 'regulators open an investigation'],
  ['AI safety researchers warn of alignment failures', 'jailbreak risk rises in frontier models'],
  ['Regulators fine AI firm over privacy violations', 'the second fine this year'],
]
// On the beat under the default mix: every other bucket, launches and funding included.
const ON: [string, string][] = [
  ['OpenAI raises API pricing 40% as the subsidy era ends', 'cost per million tokens rose from $3 to $4.20'],
  ['Cursor cuts its seat price and shifts to usage billing', 'gross margin fell to 41%'],
  ['Klarna rehires the support staff its AI replaced', 'headcount back up 12%'],
  ['Why every AI coding tool is converging on the same price point', 'take rate compressed to 8%'],
  ['GPT-5.5 launch quietly repriced the whole agent market', 'margin on resold inference went negative'],
  ['The unit economics of AI search when the click stops happening', 'revenue per session fell 60%'],
  // Refused by topic until 2026-12-04, on the beat since.
  ['OpenAI launches GPT-5.5 with a 2M token context window', 'scores 94.2 on SWE-bench'],
  ['Mistral raises $640M Series C', 'valuation of $6B'],
  ['Meta open-sources Llama 5', '405 billion parameters'],
]

let fail = 0
for (const [h, s] of OFF) if (onTeardownBeat(h, s)) { console.log('FAIL should block under the default mix:', h); fail++ }
for (const [h, s] of ON) if (!onTeardownBeat(h, s)) { console.log('FAIL should pass under the default mix:', h); fail++ }

// The bans are sliders: a mix with capabilities at 0 blocks a launch, and one with policy above 0 admits regulation.
const base = defaultMix().shares
const noCapabilities = { ...base, capabilities: 0, economics: base.economics + base.capabilities }
const withPolicy = { ...base, policy: 10, economics: base.economics - 10 }
if (onTeardownBeat('OpenAI launches GPT-5.5 with a 2M token context window', 'scores 94.2 on SWE-bench', noCapabilities)) {
  console.log('FAIL a launch should be off the beat when capabilities is at 0'); fail++
}
if (!onTeardownBeat('EU AI Act compliance deadline arrives for general purpose models', '18 months to comply', withPolicy)) {
  console.log('FAIL a regulation story should be on the beat when policy is above 0'); fail++
}

// The Follow the money series' fit: a money mechanism, never the bare event.
const MONEY: [string, string, boolean][] = [
  ['OpenAI launches GPT-5.5 with a 2M token context window', 'scores 94.2 on SWE-bench', false],
  ['GPT-5.5 launch quietly repriced the whole agent market', 'margin on resold inference went negative', true],
  ['Klarna rehires the support staff its AI replaced', 'headcount back up 12%', true],
]
for (const [h, s, want] of MONEY) if (moneyMechanism(h, s) !== want) { console.log(`FAIL money mechanism should be ${want}:`, h); fail++ }

console.log(fail === 0 ? `PASS ${OFF.length} blocked, ${ON.length} passed, the mix moves both ways, ${MONEY.length} series-fit cases` : `${fail} FAILURES`)
process.exit(fail ? 1 : 0)
