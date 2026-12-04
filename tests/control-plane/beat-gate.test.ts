import { describe, expect, it } from 'vitest'
import * as beatModule from '../../apps/control-plane/api/_beat.js'
import {
  READER,
  beatPromptBlock,
  moneyMechanism,
  offBeatReason,
  onTeardownBeat,
} from '../../apps/control-plane/api/_beat.js'
import { CURATION, defaultMix } from '../../apps/control-plane/api/_curationMix.js'

// Ruling (Krish, 2026-12-04): sliders replace the bans; the reader is business
// leaders broadly, and one curation mix of bucket shares, set by him and
// versioned, steers every stage. His words: "business leaders broadly, sliders
// replace the bans, go. I dont want a smallest step first, I want this built
// out fully".
//
// This file used to prove the opposite: that the gate refused safety, security,
// governance and enterprise stories by topic (the NEVER_BEAT tier, the avoid
// list, the enterprise rule, the pool's off-beat lanes) and kept a focus-sector
// event that the event rule would otherwise drop. Every one of those tests
// changes meaning here on purpose, because he asked that no adjustment to the
// beat undo the last one: the topic lists are now the buckets of
// config/curation-mix.json, and whether a story is on the beat is whether his
// mix gives its bucket a share. The guard is kept as strict in both directions
// as before: a policy story is still off under the defaults (policy at 0), and
// the tests below prove the share, not a word list, is what decides.
//
// Every headline is invented or a real row of the 2026-09-09 corpus.

const base = defaultMix().shares

describe('the beat reads the curation mix, not a topic list', () => {
  it('holds the policy bucket off under the default mix, as the old ban did', () => {
    expect(base.policy).toBe(0)
    for (const headline of [
      'EU AI Act compliance deadline arrives for general purpose models',
      'Regulators fine AI firm over privacy violations',
      'AI safety researchers warn of alignment failures',
      'Hackers use AI to breach bank security',
      // The real 2026-09-09 corpus rows the old NEVER_BEAT tier was written for: a decisive policy word in the title
      // settles the bucket (config/curation-mix.json policy.decisive), so model and agent words around it never carry
      // a safety or hack story into capabilities, where the default mix would let it through.
      'OpenAI paused its largest frontier training run. The safety math that forced it.',
      'Anthropic trained a checkpoint on exploitable RL environments. It wrote bioweapon plans 29% of the time.',
      'Investigation Reveals 700 OpenAI Agents Behind Hugging Face Hack',
      'AI agent suggests malware installation; engineer avoids it',
      'Anthropic researcher warns AI poses existential threat',
      "OpenAI's internal hack prompts urgent safety culture review",
      'The lethal trifecta: why every agent you run right now is one email away from exfiltrating your data',
      'Data breach at a music streaming service',
    ]) {
      expect(onTeardownBeat(headline), headline).toBe(false)
      expect(offBeatReason(headline), headline).toMatch(/Policy, regulation & safety\) is at 0 in the curation mix/)
    }
  })

  it('keeps every bucket the default mix gives a share, launches and funding included', () => {
    // Refused by topic until 2026-12-04 (the event rule, the enterprise rule):
    // a launch is the capabilities bucket, a round the investors bucket, an
    // enterprise rollout the leaders bucket, and each has a share by default.
    for (const headline of [
      'OpenAI launches GPT-5.5 with a 2M token context window',
      'Mistral raises $640M Series C',
      'Enterprise rolls out Copilot to staff',
      'Companies struggle to achieve ROI from increased AI spending',
      'Artist releases AI album',
      'Spotify changes its AI royalty policy',
      'Record labels price AI licences per song',
      'GPT-5.5 launch quietly repriced the whole agent market',
    ]) {
      expect(onTeardownBeat(headline), headline).toBe(true)
      expect(offBeatReason(headline), headline).toBeNull()
    }
  })

  it('keeps a story the classifier cannot place: its topic is never the reason to refuse it', () => {
    expect(onTeardownBeat('Banks weigh AI fraud costs per customer')).toBe(true)
  })

  it('is a slider: capabilities at 0 blocks a launch, policy above 0 admits regulation, with no code change', () => {
    const noCapabilities = { ...base, capabilities: 0, economics: base.economics + base.capabilities }
    const withPolicy = { ...base, policy: 10, economics: base.economics - 10 }
    expect(onTeardownBeat('OpenAI launches GPT-5.5 with a 2M token context window', null, noCapabilities)).toBe(false)
    expect(onTeardownBeat('EU AI Act compliance deadline arrives for general purpose models', null, withPolicy)).toBe(true)
    // A whole Mix is accepted as well as its shares.
    expect(onTeardownBeat('Regulators fine AI firm over privacy violations', null, { ...defaultMix(), shares: withPolicy })).toBe(true)
  })

  it('retires the topic bans: no avoid list, focus sectors, pool lanes, safety tier or event rule is exported', () => {
    for (const gone of ['onAvoidList', 'inFocusSector', 'poolCategoryOffBeat', 'neverBeat', 'NEVER_BEAT', 'OFF_BEAT', 'AVOID_BEAT', 'FOCUS_BEAT', 'ENTERPRISE_BEAT']) {
      expect((beatModule as Record<string, unknown>)[gone], gone).toBeUndefined()
    }
  })
})

describe('the Follow the money series fit', () => {
  // Not a topic ban: what the radar and the creator-post lane ask of a
  // money_of_ai candidate ("the event is never the story").
  it('wants a money, labour or market mechanism, never the bare event', () => {
    expect(moneyMechanism('OpenAI launches GPT-5.5 with a 2M token context window', 'scores 94.2 on SWE-bench')).toBe(false)
    expect(moneyMechanism('GPT-5.5 launch quietly repriced the whole agent market')).toBe(true)
    expect(moneyMechanism('Klarna rehires the support staff its AI replaced', 'headcount back up 12%')).toBe(true)
    expect(moneyMechanism('Lab ships a new reasoning model', 'raising revenue to $2bn')).toBe(true)
  })
})

describe('the prompt block', () => {
  it('names the reader and the buckets and bans no topic', () => {
    const block = beatPromptBlock()
    expect(block).toContain('THE BEAT')
    expect(block).toContain(READER.audience_short)
    for (const b of CURATION.buckets) expect(block).toContain(b.label)
    expect(block).not.toContain('Not the beat')
    expect(block).toMatch(/never return no_angle for a signal because of its topic/i)
    expect(block).toContain('a Reiki master wrote a UK number two')
    expect(block).toContain('business leaders broadly, sliders replace the bans, go')
    expect(block).not.toMatch(/[–—]/)
  })

  it('carries each bucket share and the version when given a mix', () => {
    const shares = { ...base, policy: 5, economics: base.economics - 5 }
    const block = beatPromptBlock({ ...defaultMix(), version: 7, decided_by: 'Krish', shares, sectors: ['music', 'finance'] })
    expect(block).toContain('version 7, set by Krish')
    expect(block).toContain('Policy, regulation & safety 5%')
    expect(block).toContain(`Economics & macro ${base.economics - 5}%`)
    expect(block).toContain('Sectors he is weighting: Music, Finance & banking.')
    const defaults = beatPromptBlock(defaultMix())
    expect(defaults).toContain('version 0, the defaults')
    expect(defaults).toMatch(/A bucket at 0% \(Policy, regulation & safety\) gets no place on the board/)
  })
})
