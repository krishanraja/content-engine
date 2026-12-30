import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { describe, expect, test } from 'vitest'
import { checkedArticle } from '../../apps/control-plane/api/_checkedArticle.js'
import {
  bodyHash, combine, datedContext, figuresCovered, figuresOnFile, EXTRACT_SYSTEM, gateStatus, inOrder, leftoversOf, norm, numbersIn, numbersNotOnFile, primaryText, quoteHolds, quotesFail, readsAsForecast, labelledAside, resolveLeftovers, sectionOf, sentences, SOURCE_MARK,
  SECOND_LOOK_SYSTEM, sourcesText, splitFresh, summarise, sweep, signOff, stillBlocking, carrySignOffs,
  type CheckedClaim, ENTAIL_SYSTEM, INDEPENDENT_SYSTEM, ON_FILE_SYSTEM, carryForward, countRun, factLedgerCoverage, rerunCeiling, settle, settledLeftovers, sentenceKey, sourcePartHashes, sourcesHash, type FactCheck, type FactLedger, FACT_GATE_VERSION,
} from '../../apps/control-plane/api/_factGate.js'

// The fact gate (Krish, 2026-09-25). The cases below are the real ones: the
// engine's first draft of piece 2 turned Cisco's "$900 million annually" into
// "close to a million dollars a year", and gave Anthropic one model in 2024.
const SOURCES = [
  "Cisco's Jeetu Patel laid out the math. At roughly $200 of token usage per employee per week, that's about $10,000 a year per person. With 90,000 employees, a company is looking at $900 million annually.",
  'Glean CEO Arvind Jain has estimated that roughly 95% of enterprise AI usage is still running on the most expensive frontier models.',
].join('\n\n')

const checked = (verdict: CheckedClaim['verdict']): CheckedClaim => ({
  sentence: 's', claim: 'c', kind: 'number',
  on_file: { verdict: 'supported', quote: 'The quoted passage.', note: null, primary: true },
  independent: { verdict: verdict === 'verified_on_file' ? 'unclear' : 'supported', evidence: 'The quoted passage.', url: 'https://example.test/source', checker: 'perplexity:sonar-pro', correct_value: null },
  verdict,
})

describe('the on-file check trusts text, never the checker', () => {
  test('a verbatim quote carrying every number in the claim holds', () => {
    assert.equal(quoteHolds('With 90,000 employees, a company is looking at $900 million annually.', SOURCES,
      'Cisco: 90,000 employees would cost $900 million a year'), true)
  })
  test('the rescaled number does not: "close to a million" is not in any quote about $900 million', () => {
    assert.equal(quoteHolds('With 90,000 employees, a company is looking at $900 million annually.', SOURCES,
      'one company spends close to a million dollars a year, about 1 million'), false)
  })
  test('a paraphrase the sources do not contain does not hold', () => {
    assert.equal(quoteHolds('Cisco spends $900 million a year on AI tokens.', SOURCES, 'Cisco spends $900 million a year'), false)
  })
  test('curly quotes and markdown emphasis do not break a real match', () => {
    assert.equal(quoteHolds('Glean CEO Arvind Jain has estimated that roughly **95%** of enterprise AI usage', SOURCES, '95% of enterprise AI usage'), true)
  })
})

describe('a fact split across a heading and its text', () => {
  const NOTES = '4. 18 March 2026. OpenAI release notes: paid users who hit their limit on GPT-5.4 Thinking fall back to the smaller GPT-5.4 mini.'
  test('two real passages that carry every number between them hold', () => {
    assert.equal(quotesFail(['18 March 2026. OpenAI release notes', 'paid users who hit their limit on GPT-5.4 Thinking fall back to the smaller GPT-5.4 mini'],
      NOTES, 'By March 2026 paid users who hit the GPT-5.4 Thinking limit fall back to GPT-5.4 mini'), null)
  })
  test('one passage without the date does not', () => {
    assert.match(String(quotesFail(['paid users who hit their limit on GPT-5.4 Thinking fall back to the smaller GPT-5.4 mini'],
      NOTES, 'By March 2026 paid users fall back to GPT-5.4 mini')), /do not carry 2026/)
  })
  test('a sliver of a heading is ignored, not fatal', () => {
    assert.equal(quotesFail(['## GPT', '18 March 2026. OpenAI release notes', 'paid users who hit their limit on GPT-5.4 Thinking fall back to the smaller GPT-5.4 mini'],
      NOTES, 'By March 2026 paid users who hit the GPT-5.4 Thinking limit fall back to GPT-5.4 mini'), null)
    assert.match(String(quotesFail(['## GPT'], NOTES, 'anything')), /no passage long enough/)
  })
  test('one invented passage sinks the set', () => {
    assert.match(String(quotesFail(['18 March 2026. OpenAI release notes', 'paid users are quietly moved to GPT-5.4 mini'],
      NOTES, 'By March 2026 paid users are quietly moved to GPT-5.4 mini')), /not found word for word/)
  })
})

describe('the date lives in the heading, the fact under it', () => {
  const NOTES = [
    `${SOURCE_MARK}verbatim excerpt from https://help.openai.com/en/articles/6825453-chatgpt-release-notes`,
    '# August 12, 2025', '', '## GPT-5 Updates', '',
    '4o is back in the model picker for all paid users by default.', '',
    '# August 7, 2025', '', '## GPT-5', '',
    'It simplifies ChatGPT to a single auto-switching system that brings together the best of our previous models.',
    `${SOURCE_MARK}research`, '# Notes from 2019',
  ].join('\n')
  test('the nearest dated heading above a passage is its date', () => {
    assert.deepEqual(datedContext(NOTES, 'It simplifies ChatGPT to a single auto-switching system'), ['## GPT-5', '# August 7, 2025'])
    assert.equal(quotesFail(['It simplifies ChatGPT to a single auto-switching system'], NOTES, 'On 7 August 2025 GPT-5 became a single auto-switching system'), null)
  })
  test('a date further up, in an earlier entry, is not borrowed', () => {
    assert.match(String(quotesFail(['It simplifies ChatGPT to a single auto-switching system'], NOTES, 'On 12 August 2025 GPT-5 became a single auto-switching system')), /do not carry 12/)
  })
  test('nor one across the line where the next source starts', () => {
    assert.deepEqual(datedContext(NOTES, '4o is back in the model picker for all paid users by default.'), ['## GPT-5 Updates', '# August 12, 2025'])
    assert.equal(datedContext(`${SOURCE_MARK}a\n# 2019 notes\n${SOURCE_MARK}b\nThe fact itself, stated here.`, 'The fact itself, stated here.').length, 0)
  })
  test('numbers compare by value', () => {
    assert.deepEqual(numbersIn('$150.00, 08, 10,000 and 0.25'), ['150', '8', '10000', '0.25'])
    assert.equal(quotesFail(['| gpt-6-astra | $20.00 | $2.00 | $25.00 | $100.00 | $40.00 | $4.00 | $50.00 | $150.00 |'],
      '| gpt-6-astra | $20.00 | $2.00 | $25.00 | $100.00 | $40.00 | $4.00 | $50.00 | $150.00 |', 'Astra costs up to $150'), null)
  })
})

describe('a passage shortened with an ellipsis', () => {
  const SRC = 'we are working to increase those rates and enable chatgpt to automatically choose the right model for a given prompt.'
  test('holds when every piece is there, in order', () => {
    assert.equal(inOrder('we are working to ... enable chatgpt to automatically choose', SRC), true)
    assert.equal(inOrder('we are working to … enable chatgpt', SRC), true)
  })
  test('fails when the pieces are out of order or one is invented', () => {
    assert.equal(inOrder('enable chatgpt to automatically ... we are working to', SRC), false)
    assert.equal(inOrder('we are working to ... pick the cheapest model', SRC), false)
  })
  test('the quote check uses it', () => {
    assert.equal(quotesFail(['We are working to ... enable ChatGPT to automatically choose the right model'], SRC, 'OpenAI said it was working to have ChatGPT choose the model'), null)
  })
  test('a sliver between ellipses proves nothing', () => {
    assert.equal(inOrder('we are working to ... the ... right model', SRC), false)
  })
})

describe('the second look at what the sweep caught', () => {
  const left = (sentence: string) => ({ sentence, claim: sentence, kind: 'unclassified' as const })
  const ice = left('Now it\'s like walking into an ice cream shop with forty flavours, a "thinking" scoop that costs extra.')
  const aug = left('You\'ll just notice the answer feels a bit dumber, the way people did in August 2025.')
  const cnbc = left('In June 2026, CNBC asked the people paying the bills.')
  test('an analogy with a scare quote is set aside, with its reason', () => {
    const out = resolveLeftovers([ice], [{ i: 0, claims: [], reason: 'analogy' }])
    assert.equal(out.claims.length, 0)
    assert.match(out.setAside[0].reason, /second look: analogy/)
  })
  test('facts found inside a sentence are checked one by one', () => {
    const out = resolveLeftovers([aug], [{ i: 0, claims: [{ claim: 'In August 2025 users said GPT-5 seemed dumber', kind: 'event' }], reason: '' }])
    assert.equal(out.claims.length, 1)
    assert.equal(out.claims[0].claim, 'In August 2025 users said GPT-5 seemed dumber')
  })
  test('a number is never waved through on a model\'s word', () => {
    const out = resolveLeftovers([cnbc], [{ i: 0, claims: [], reason: 'framing' }])
    assert.equal(out.claims.length, 1)
    assert.equal(out.setAside.length, 0)
  })
  test('a forecast with a number in it is checked as a claim, never set aside as the piece\'s own prediction', () => {
    // Ruling (Krish, 2026-11-24): "get rid of everything that suggests predictions, calls, dated, odds or scores".
    const dated = left('By 30 September 2027, at least two labs make routing the default.')
    const out = resolveLeftovers([dated], [{ i: 0, claims: [], reason: 'prediction' }])
    assert.equal(out.claims.length, 1)
    assert.equal(out.setAside.length, 0)
  })
  test('a forecast with no number is set aside, and its reason flags it', () => {
    const soon = left('Soon everyone will route by default.')
    const out = resolveLeftovers([soon], [{ i: 0, claims: [], reason: 'forecast' }])
    assert.equal(out.claims.length, 0)
    assert.match(out.setAside[0].reason, /reads as a forecast, verify the premise, deadline, independent source and disproof/)
    assert.doesNotMatch(resolveLeftovers([ice], [{ i: 0, claims: [], reason: 'analogy' }]).setAside[0].reason, /forecast/)
  })
  test('a labelled scenario or guess with a number is set aside, and flagged', () => {
    // R1 asks for labelled guesses and labelled inference; TIMELINE and _judges/expand.ts ask for labelled scenarios.
    const scenario = left('Scenario one: if half of firms switch by 2027, the vendor loses 40% of its revenue.')
    const guess = left('Our guess: the bill rises about 30% next year.')
    const out = resolveLeftovers([scenario, guess], [{ i: 0, claims: [], reason: 'scenario' }, { i: 1, claims: [], reason: 'labelled_inference' }])
    assert.equal(out.claims.length, 0)
    assert.deepEqual(out.setAside.map(a => a.sentence), [scenario.sentence, guess.sentence])
    for (const a of out.setAside) assert.match(a.reason, /reads as a forecast, verify the premise, deadline, independent source and disproof/)
  })
  test('a numbered scenario labelled only by its section heading is set aside too, and only under such a heading', () => {
    const line = left('Half of firms switch, and the vendor loses 40% of its revenue.')
    const body = `## WHAT IT IS NOW

GPT-5 became the default.

## THE FORKS

${line.sentence}`
    const out = resolveLeftovers([line], [{ i: 0, claims: [], reason: 'scenario' }], body)
    assert.equal(out.claims.length, 0)
    assert.match(out.setAside[0].reason, /labelled, with a number in it, verify the premise, deadline, independent source and disproof/)
    const plain = resolveLeftovers([line], [{ i: 0, claims: [], reason: 'scenario' }], `## WHAT IT IS NOW

${line.sentence}`)
    assert.equal(plain.claims.length, 1)
  })
  test('an unlabelled dated forecast stays a claim, whatever reason the second look gives', () => {
    const dated = left('By 30 June 2027, X happens.')
    for (const reason of ['forecast', 'scenario', 'labelled_inference']) {
      assert.equal(resolveLeftovers([dated], [{ i: 0, claims: [], reason }]).claims.length, 1, reason)
    }
    assert.equal(labelledAside(dated.sentence, 'scenario'), false)
  })
  test('a sentence the second look did not answer stays a claim', () => {
    const out = resolveLeftovers([ice, cnbc], [])
    assert.equal(out.claims.length, 2)
  })
  test('each sentence travels with the heading it sits under', () => {
    const body = '## WHAT IT IS NOW\n\nGPT-5 became the default.\n\n## THE FORKS\n\nFirst sign: the model picker disappears from the app.'
    assert.equal(sectionOf(body, 'First sign: the model picker disappears from the app.'), 'THE FORKS')
    assert.equal(sectionOf(body, 'GPT-5 became the default.'), 'WHAT IT IS NOW')
  })
  test('"you\'ll" reads as the future', () => {
    assert.equal(readsAsForecast('You\'ll just notice the answer feels a bit dumber.'), true)
    assert.equal(readsAsForecast('Anthropic sold three models in 2024.'), false)
    // House rule R1 labels a guess as a guess (piece 1, 2026-09-30).
    assert.equal(readsAsForecast("Here's our guess, in full: Amazon's real worry is the $68.6 billion."), true)
    assert.equal(readsAsForecast('Amazon filed an amended complaint on 21 September.'), false)
  })
})

describe('nothing with a number or a quotation goes unchecked', () => {
  const body = [
    '## WHAT IT IS NOW',
    "Cisco's product chief did the sums: $900 million a year. Anthropic sold one model in 2024.",
    '',
    'By 30 September 2027, at least two labs make routing the default.',
  ].join('\n')

  test('headings are not sentences', () => {
    assert.equal(sentences(body).some(s => s.includes('WHAT IT IS NOW')), false)
  })
  test('a checkable sentence the lister missed becomes a claim of its own', () => {
    const out = sweep(body, [{ sentence: "Cisco's product chief did the sums: $900 million a year.", claim: 'x', kind: 'number' }], [])
    assert.ok(out.claims.some(c => c.kind === 'unclassified' && c.sentence.includes('Anthropic sold one model in 2024')))
  })
  test('a dated forecast is never set aside: it is read again as a claim of its own', () => {
    const out = sweep(body, [], [{ sentence: 'By 30 September 2027, at least two labs make routing the default.', reason: 'prediction' }])
    assert.equal(out.claims.some(c => c.sentence.includes('2027')), true)
    assert.equal(out.setAside.length, 0)
  })
  test('a labelled scenario or guess with a number is honoured, for the second look to read', () => {
    const scenario = 'Scenario one: if half of firms switch by 2027, the vendor loses 40% of its revenue.'
    const guess = 'Our guess: the bill rises about 30% next year.'
    const out = sweep(`${body}

${scenario} ${guess}`, [], [{ sentence: scenario, reason: 'scenario' }, { sentence: guess, reason: 'labelled_inference' }])
    assert.deepEqual(out.setAside.map(a => a.sentence), [scenario, guess])
    assert.equal(out.claims.some(c => c.sentence === scenario || c.sentence === guess), false)
    assert.ok(leftoversOf(out).some(l => l.sentence === scenario))
  })
  test('an unlabelled dated forecast set aside as a scenario is still a claim', () => {
    const line = 'By 30 June 2027, X happens.'
    const out = sweep(`${body}

${line}`, [], [{ sentence: line, reason: 'scenario' }])
    assert.equal(out.setAside.length, 0)
    assert.ok(out.claims.some(c => c.sentence === line))
  })
  test('a set-aside with no number in it is still honoured, for the second look to read', () => {
    const line = 'Then the rest followed, one by one.'
    const out = sweep(`${body}\n\n${line}`, [], [{ sentence: line, reason: 'opinion' }])
    assert.deepEqual(out.setAside, [{ sentence: line, reason: 'opinion' }])
    assert.ok(leftoversOf(out).some(l => l.sentence === line))
  })
  test('a fact with no number and no quotation is caught too', () => {
    const out = sweep('Over at Anthropic it worked the same way: a small one, a middle one and a big one, and you picked.', [], [])
    assert.equal(out.claims.length, 1)
    assert.equal(out.claims[0].kind, 'unclassified')
  })
  test('a fact dressed as an opinion may not', () => {
    const out = sweep(body, [], [{ sentence: 'Anthropic sold one model in 2024.', reason: 'opinion' }])
    assert.ok(out.claims.some(c => c.sentence.includes('Anthropic sold one model in 2024')))
    assert.equal(out.setAside.length, 0)
  })
})

describe('verdicts', () => {
  test('either checker contradicting wins', () => {
    assert.equal(combine('supported', 'contradicted'), 'contradicted')
    assert.equal(combine('contradicted', 'supported'), 'contradicted')
  })
  test('agreement verifies; one source is said as one source', () => {
    assert.equal(combine('supported', 'supported'), 'verified')
    assert.equal(combine('supported', 'unclear', true), 'verified_on_file')
    assert.equal(combine('not_found', 'supported'), 'verified_web')
  })
  test('a summary alone is not enough: the engine filed Luna\'s Batch price as its standard price', () => {
    assert.equal(combine('supported', 'unclear', false), 'unverified')
    assert.equal(combine('supported', 'unavailable'), 'unverified')
    assert.equal(combine('supported', 'supported', false), 'verified')
  })
  test('nobody finding it is unverified', () => {
    assert.equal(combine('not_found', 'unclear'), 'unverified')
    assert.equal(combine('not_found', 'unavailable'), 'unverified')
  })
})

describe('the gate', () => {
  const body = 'x'.repeat(300)
  test('no check, no move', () => {
    assert.equal(gateStatus({}, body).ok, false)
  })
  test('a check of a different body does not count', () => {
    const fc = summarise([checked('verified')], [], 'an older body', 'perplexity:sonar-pro')
    assert.equal(gateStatus({ fact_check: fc }, body).ok, false)
  })
  test('one failing claim blocks', () => {
    const fc = summarise([checked('verified'), checked('unverified')], [], body, 'perplexity:sonar-pro')
    assert.equal(fc.passed, false)
    assert.equal(gateStatus({ fact_check: fc }, body).ok, false)
  })
  test('without an independent checker nothing passes', () => {
    const fc = summarise([checked('verified_on_file')], [], body, null)
    assert.equal(gateStatus({ fact_check: fc }, body).ok, false)
  })
  test('a clean check of this exact body passes', () => {
    const fc = summarise([checked('verified'), checked('verified_on_file')], [], body, 'perplexity:sonar-pro')
    assert.equal(fc.body_hash, bodyHash(body))
    assert.equal(fc.single_source, 1)
    assert.equal(gateStatus({ fact_check: fc }, body).ok, true)
  })
  test('an old web-only record with no citation or with conflicting evidence must be checked again', () => {
    const web = checked('verified_web')
    web.sentence = body
    web.on_file.verdict = 'not_found'
    for (const url of [null, 'http://', 'https://?', 'https://wrong host', 'file:///tmp/a']) {
      web.independent.url = url
      const fact_check = summarise([web], [], body, 'fixture')
      expect(gateStatus({ fact_check }, body).ok).toBe(false)
      const hash = sourcesHash({})
      const ledger = { version: FACT_GATE_VERSION, sources_hash: hash, sentences: {
        [sentenceKey(body)]: { status: 'passed' as const, claims: [web], at: fact_check.ran_at } } }
      expect(carryForward(body, [web], [], ledger, hash).toCheck).toEqual([web])
      expect(settle(body, fact_check, undefined, hash).sentences).toEqual({})
    }
    web.independent.url = 'https://example.test/evidence'
    expect(gateStatus({ fact_check: summarise([web], [], body, 'fixture') }, body).ok).toBe(true)
    web.on_file.verdict = 'contradicted'
    expect(gateStatus({ fact_check: summarise([web], [], body, 'fixture') }, body).ok).toBe(false)
  })
  test('a check survives save-draft cleaning the dashes, and not a changed number', () => {
    const raw = 'Cisco did the sums \u2014 $900 million a year across 2025\u20132026.'
    const saved = 'Cisco did the sums, $900 million a year across 2025-2026.'
    const claim = { ...checked('verified'), sentence: raw, claim: raw }
    claim.on_file.quote = raw
    claim.independent.evidence = raw
    const fc = summarise([claim], [], raw, 'perplexity:sonar-pro')
    assert.equal(gateStatus({ fact_check: fc }, saved).ok, true)
    assert.equal(gateStatus({ fact_check: fc }, saved.replace('900', '9')).ok, false)
  })
  test('save-draft, the other road to review, asks the gate before it sends anything', () => {
    const src = readFileSync('apps/control-plane/api/content-ideas/[id]/save-draft.ts', 'utf8')
    const gate = src.indexOf('const gate = gateStatus(meta, draft)')
    assert.ok(gate > 0)
    assert.ok(gate < src.indexOf('fetch(webhook'), 'the gate must run before the factory webhook fires')
    assert.match(src, /reason: 'fact_gate'/)
  })
  test('only a pasted excerpt with the page it came from can be filed as verbatim, and only those count as primary', () => {
    const route = readFileSync('apps/control-plane/api/content-ideas/[id]/materials.ts', 'utf8')
    assert.match(route, /const verbatim = b\.verbatim === true && kind === 'paste' && \/\^https\?:/)
    const check = readFileSync('apps/control-plane/api/content-ideas/[id]/fact-check.ts', 'utf8')
    const source = { kind: 'paste', verbatim: true, content: 'A source on file.', url: 'https://example.test/filing' }
    const materials = [source, { ...source, content: '' }, { ...source, verbatim: false }, { ...source, url: 'https://' }]
    assert.equal(primaryText({ materials }), SOURCE_MARK + 'verbatim excerpt from ' + source.url + '\n' + source.content)
    assert.match(check, /const primary = primaryText\(meta\)/)
    assert.match(check, /combine\(f\.verdict, ind\.verdict, f\.primary === true\)/)
  })
  test('a set-aside takes two readings: the lister\'s set-asides go to the second look too', () => {
    const check = readFileSync('apps/control-plane/api/content-ideas/[id]/fact-check.ts', 'utf8')
    assert.match(check, /const leftovers = settledLeftovers\(body, leftoversOf\(swept\), ledger, hash, parts\)/)
    const wu = { sentence: 'Each one, no matter how expensive, will tell you it was Thomas Jefferson.', reason: 'labelled_inference' }
    assert.deepEqual(leftoversOf({ claims: [], setAside: [wu] }), [{ sentence: wu.sentence, claim: wu.sentence, kind: 'unclassified' }])
    // Through the carry-forward (walk log F52), which only adds to them.
    assert.match(check, /carryForward\(body, all, looked\.setAside, /)
    // Only new claims count toward a run's cap, and what waits is reported (F57).
    assert.match(check, /const fresh = splitFresh\(carry\.toCheck, MAX_CLAIMS\)/)
    assert.match(check, /\[await checkOne\(fresh\.now\[0\]\), \.\.\.await pool\(fresh\.now\.slice\(1\), POOL, checkOne\)\]/)
    assert.match(check, /result\.unchecked = fresh\.later/)
    assert.match(check, /summarise\(\[\.\.\.carry\.carried, \.\.\.checked\], carry\.setAside, body, checker\)/)
  })
  test('the second look numbers each batch from 0 and asks again for what it missed', () => {
    const check = readFileSync('apps/control-plane/api/content-ideas/[id]/fact-check.ts', 'utf8')
    assert.match(check, /ids\.map\(\(id, i\) => \(\{ i, section:/)
    assert.match(check, /a\.i >= 0 && a\.i < ids\.length/)
    assert.match(check, /const retried = \(await pool\(missing, 6, id => ask\(\[id\]\)\)\)\.flat\(\)/)
    assert.match(check, /result\.second_look = \{ sentences: leftovers\.open\.length, unanswered: second\.unanswered, carried: leftovers\.settled\.length \}/)
  })
  test('the PATCH that moves a piece asks the gate first', () => {
    const src = readFileSync('apps/control-plane/api/content-ideas.ts', 'utf8')
    assert.match(src, /updates\.state === 'review' \|\| updates\.state === 'approved' \|\| updates\.state === 'published'\)\s*\n\s*&& \(LIVE_SUBCHANNELS/)
    assert.match(src, /const gate = gateStatus\(jsonRecord\(current\.meta\), effective\)/)
    assert.match(src, /reason: 'fact_gate'/)
  })
})

// Until 2026-11-24 the gate read "How sure we are: N%" and the call's "Confidence: N%" as Krish's judgement: never a
// claim, never hashed by its number. A piece makes no prediction now (Ruling, Krish, 2026-11-24: "the signature
// format is the 5 Whys; get rid of everything that suggests predictions, calls, dated, odds or scores"), so a
// confidence line is text like any other.
describe('no confidence line is special any more', () => {
  test('the gate exports no confidence reader', async () => {
    const gate = await import('../../apps/control-plane/api/_factGate.js')
    for (const name of ['isConfidenceLine', 'withoutConfidence', 'UNSET']) assert.equal(name in gate, false, name)
  })
  test('its number is hashed as written, so changing it breaks a passed check', () => {
    const body = 'Cisco did the sums, $900 million a year.\n\nHow sure we are: 75%.'
    assert.notEqual(bodyHash(body.replace('75%', '60%')), bodyHash(body))
    assert.notEqual(bodyHash(body.replace('75%.', '[to set]')), bodyHash(body))
    const fc = summarise([checked('verified')], [], body, 'perplexity:sonar-pro')
    assert.equal(gateStatus({ fact_check: fc }, body.replace('75%', '60%')).ok, false)
  })
  test('the sweep reads it like any other sentence', () => {
    const body = 'On 7 August 2025, OpenAI made GPT-5 the default in ChatGPT.\n\nHow sure we are: 75%.'
    const claim = { sentence: 'On 7 August 2025, OpenAI made GPT-5 the default in ChatGPT.', claim: 'GPT-5 became the default on 7 August 2025', kind: 'date' as const }
    const swept = sweep(body, [claim], [{ sentence: 'How sure we are: 75%.', reason: 'prediction' }])
    assert.ok(swept.claims.some(c => /How sure we are/.test(c.sentence)))
    assert.ok(leftoversOf(swept).some(l => /How sure we are/.test(l.sentence)))
  })
  test('the route keeps every listed claim and sets nothing aside as a prediction', () => {
    const src = readFileSync('apps/control-plane/api/content-ideas/[id]/fact-check.ts', 'utf8')
    assert.doesNotMatch(src, /isConfidenceLine|reason: 'prediction'/)
    assert.match(src, /const leftovers = settledLeftovers\(body, leftoversOf\(swept\), ledger, hash, parts\)/)
  })
  test('neither prompt treats the piece\'s own prediction as a set-aside', () => {
    for (const prompt of [EXTRACT_SYSTEM, SECOND_LOOK_SYSTEM]) {
      assert.doesNotMatch(prompt, /own prediction or bet/)
      assert.match(prompt, /named independent public record/)
      assert.match(prompt, /so it is flagged/)
    }
    assert.doesNotMatch(EXTRACT_SYSTEM, /\(prediction, scenario/)
  })
})

describe('spacing is not wording', () => {
  const SRC = "Multiple people in the AMA complained GPT-5 wasn't working as well for them as 4o did.\n\nAltman said the reason GPT-5 seemed \u201cdumber\u201d was the router wasn't working properly.\n\n| Model | Output |\n|---|---|\n| GPT-6 Astra | $50.00 |"
  test('a passage glued across two paragraphs still holds (piece 2, run 15)', () => {
    assert.equal(quotesFail(["complained GPT-5 wasn't working as well for them as 4o did.Altman said the reason GPT-5 seemed \u201cdumber\u201d"], SRC, 'People said GPT-5 seemed dumber'), null)
  })
  test('a respaced table row still holds (piece 2, run 14)', () => {
    assert.equal(quotesFail(['| GPT-6 Astra |  $50.00 |'], SRC, 'GPT-6 Astra costs $50'), null)
  })
  test('a passage with the quote marks dropped still holds (piece 2, run 16)', () => {
    const src = 'OpenAI introduced a \u201creal-time router\u201d that decides which model to use for a particular prompt.'
    assert.equal(quotesFail(['a real-time router that decides which model to use for a particular prompt'], src, 'x'), null)
  })

  test('different words still fail', () => {
    assert.match(quotesFail(["complained GPT-5 wasn't working as well for them as 5 did. Altman said"], SRC, 'x') || '', /not found word for word/)
    assert.match(quotesFail(['| GPT-6 Astra | $5.00 |'], SRC, 'GPT-6 Astra costs $5') || '', /not found word for word|do not carry/)
  })
})

// Walk log F33 (2026-09-28, piece 1). The filer keeps the page's markdown
// links, so a verbatim excerpt reads "[2025 filing](https://...)", and a
// checker quoting the visible words failed "word for word" on three of
// fifteen passages. The comparison now reads link text as a reader does.
describe('a link reads as its words', () => {
  const FILED = [
    'Title: amzn-20251231',
    'Amazon told investors in its [2025 filing](https://www.sec.gov/Archives/edgar/data/1018724/000101872426000004/amzn-20251231.htm) that advertising services revenue was $68.6 billion.',
    'Amazon\u2019s Conditions of Use,[those Conditions have included](https://www.thefashionlaw.com/amazon-perplexity-case/)dedicated Agent Terms since May 2025.',
  ].join('\n\n')

  test('a quote of the visible words holds against a filed excerpt that keeps the link', () => {
    assert.equal(quotesFail(['Amazon told investors in its 2025 filing that advertising services revenue was $68.6 billion.'], FILED, 'Amazon reported $68.6 billion of advertising revenue in its 2025 filing'), null)
    assert.equal(quotesFail(['those Conditions have included dedicated Agent Terms since May 2025'], FILED, 'Agent Terms since May 2025'), null)
    assert.equal(norm('[2025 filing](https://www.sec.gov/x.htm)'), '2025 filing')
  })

  test('a quote that keeps the link syntax still holds', () => {
    assert.equal(quotesFail(['in its [2025 filing](https://www.sec.gov/Archives/edgar/data/1018724/000101872426000004/amzn-20251231.htm) that advertising services revenue was $68.6 billion'], FILED, '$68.6 billion in 2025'), null)
  })

  test('a number only in a link\'s address carries nothing', () => {
    const src = 'The [annual report](https://example.test/reports/2025/68635.htm) shows advertising grew.'
    assert.match(quotesFail(['The [annual report](https://example.test/reports/2025/68635.htm) shows advertising grew.'], src, 'advertising was 68635 in 2025') || '', /do not carry 68635, 2025/)
  })

  test('different words still fail with the links stripped', () => {
    assert.match(quotesFail(['Amazon told investors in its 2025 filing that advertising revenue was $69.6 billion.'], FILED, '$69.6 billion') || '', /not found word for word/)
  })
})

// Zero tolerance survives the change (Krish, 2026-09-28: "fact check as much
// as possible until is no longer needed"). Reading links as words can only
// let a real passage be found; it never lets a contradiction through.
describe('a contradicted claim still blocks', () => {
  test('either checker contradicting wins, even over a verbatim source that supports it', () => {
    assert.equal(combine('supported', 'contradicted', true), 'contradicted')
    assert.equal(combine('contradicted', 'supported', true), 'contradicted')
  })
  test('one contradicted claim fails the whole check and the gate refuses the move', () => {
    const body = 'Amazon reported $68.6 billion of advertising revenue in 2025. It blocked the agent on 17 September.'
    const contradicted: CheckedClaim = { ...checked('contradicted'), sentence: 'It blocked the agent on 17 September.' }
    const fc = summarise([checked('verified'), contradicted], [], body, 'perplexity:sonar-pro')
    assert.equal(fc.passed, false)
    assert.equal(fc.blocking, 1)
    const gate = gateStatus({ fact_check: fc }, body)
    assert.equal(gate.ok, false)
    assert.match(gate.reason || '', /1 claim failed the fact check/)
  })
  test('the contradiction check compares link text too, so a filed contradiction is found', () => {
    const src = 'Amazon said it began blocking the agent on [18 September](https://example.test/a).'
    assert.ok(norm(src).includes(norm('began blocking the agent on 18 September')))
  })
})

// Walk log F33 again: the gate read research dives as `question` and
// `sources`, but dive-deeper and research-topic store `query` and
// `citations`, and dive-deeper also files the findings as a material. So a
// dive's question and URLs never reached the checkers, and its findings came
// in twice. Shapes below are the live ones (meta.deep_dives and
// meta.materials on piece 3, read 2026-09-28).
describe('the sources the checkers read', () => {
  const AT = '2026-09-28T19:03:10.579Z'
  const FINDINGS = 'Salesforce and NVIDIA announced Koa on 15 September 2026 at Dreamforce, built by post-training an open model.'
  const dive = { query: 'What exactly did Salesforce announce about Koa?', findings: FINDINGS, citations: ['https://www.salesforce.com/news/koa', 'https://blogs.nvidia.com/koa'], at: AT }
  const filed = { id: 'm1', kind: 'research' as const, title: dive.query, content: `${FINDINGS}\n\nSources:\n${dive.citations.join('\n')}`, url: null, at: AT }
  const verbatim = { id: 'm2', kind: 'paste' as const, by: 'claude_code', verbatim: true, url: 'https://arxiv.org/pdf/2609.15066v1', title: 'Paper (verbatim)', content: 'Koa 0.86, remaining below the strongest frontier models.' }

  test('a dive filed as a material is read once, with its question and its links', () => {
    const text = sourcesText({ deep_dives: [dive], materials: [filed, verbatim] })
    assert.equal(text.split(FINDINGS).length - 1, 1, 'the findings appear once')
    assert.match(text, /What exactly did Salesforce announce about Koa\?/)
    assert.match(text, /https:\/\/blogs\.nvidia\.com\/koa/)
    assert.match(text, /verbatim excerpt from https:\/\/arxiv\.org\/pdf\/2609\.15066v1/)
  })

  test('a dive with no material of its own is read under its stored names', () => {
    const text = sourcesText({ deep_dives: [dive], materials: [] })
    assert.match(text, new RegExp(`${SOURCE_MARK}deep dive: What exactly did Salesforce announce about Koa\\?`))
    assert.match(text, /Sources:\nhttps:\/\/www\.salesforce\.com\/news\/koa\nhttps:\/\/blogs\.nvidia\.com\/koa/)
    assert.equal(text.split(FINDINGS).length - 1, 1)
  })

  test('a row written with the older names is still read', () => {
    const text = sourcesText({ deep_dives: [{ question: 'Old question?', answer: 'Old answer about 12 things.', sources: ['https://old.test/a'] }] })
    assert.match(text, /deep dive: Old question\?\nOld answer about 12 things\.\n\nSources:\nhttps:\/\/old\.test\/a/)
  })

  test('only the verbatim excerpts are primary', () => {
    const primary = primaryText({ deep_dives: [dive], materials: [filed, verbatim] })
    assert.match(primary, /remaining below the strongest frontier models/)
    assert.doesNotMatch(primary, /Dreamforce/)
  })
})

describe('a figure for another period is not a contradiction', () => {
  // Piece 1, run 3 (2026-09-30): Amazon's 2025 annual report figure,
  // $68,635 million, was "contradicted" by a trailing-twelve-month figure to
  // March 2026. Both checkers that can call a claim contradicted are told.
  test('the web checker and the reader of its quote both carry the rule', () => {
    assert.match(INDEPENDENT_SYSTEM, /A figure for a different period .* is not a contradiction/)
    assert.match(ENTAIL_SYSTEM, /Figures for different periods .* do not conflict\. When the claim names no period, do not assume it is the evidence's period/)
  })
})

describe('a passage that starts or stops inside a link', () => {
  // Piece 3, run 5 (2026-09-30): the checker quoted from inside the press
  // release's link, and the true claim was held (walk log F51).
  const source = 'In [Salesforce’s CRM benchmark](https://www.salesforceairesearch.com/crm-benchmark), a model benchmark that includes a suite of real-world tasks, Koa already matches or exceeds leading model performance on CRM actions with three times fewer errors.'
  test('the back half of a cut link is the words a reader sees', () => {
    assert.equal(quoteHolds('In Salesforce’s CRM benchmark](https://www.salesforceairesearch.com/crm-benchmark), a model benchmark that includes a suite', source, 'Salesforce claimed three times fewer errors'), true)
  })
  test('so is the front half', () => {
    assert.equal(quoteHolds('Koa already matches or exceeds leading model performance. See [the benchmark', 'Koa already matches or exceeds leading model performance. See [the benchmark](https://example.test/b).', 'Koa matches leading models'), true)
  })
  test('the words themselves still have to match', () => {
    assert.equal(quoteHolds('In Salesforce’s CRM leaderboard](https://www.salesforceairesearch.com/crm-benchmark), a model benchmark', source, 'x claimed y'), false)
  })
})

describe('a checked sentence keeps its result until it changes (walk log F52)', () => {
  // Krish, 2026-10-02: "Yes, or cut the opinion lines". Piece 3's runs read a
  // different handful of its commentary as claims each time, so it never
  // settled. A sentence passed or set aside once, unchanged since, against the
  // same sources, keeps that result; a failed one is always checked again.
  const A = 'Koa scored 0.86 on CRM Bench, and GPT-5.5 scored 0.90.'
  const B = 'Salesforce hosts Koa within its own infrastructure, its press release says.'
  const C = 'This line wants you to picture millions of real customer records feeding the model.'
  const D = 'Our guess: an outside test would put Koa behind both of them too.'
  const BODY = `${A} ${B}\n\n${C}\n\n${D}`
  const meta = { materials: [{ id: 'm1', kind: 'paste', title: 'paper', url: 'https://example.test/p', verbatim: true, content: 'Koa 0.86. GPT-5.5 0.90.' }] }
  const hash = sourcesHash(meta)
  const passed = (sentence: string, claim: string): CheckedClaim => ({
    sentence, claim, kind: 'number',
    on_file: { verdict: 'supported', quote: 'Koa 0.86. GPT-5.5 0.90.', note: null, primary: true },
    independent: { verdict: 'supported', evidence: 'Koa 0.86. GPT-5.5 0.90.', url: 'https://example.test/w', checker: 'perplexity:sonar-pro', correct_value: null },
    verdict: 'verified',
  })
  const failed = (sentence: string): CheckedClaim => ({ ...passed(sentence, sentence), kind: 'other', on_file: { verdict: 'not_found', quote: null, note: 'opinion', primary: false }, independent: { verdict: 'unclear', evidence: null, url: null, checker: 'perplexity:sonar-pro', correct_value: null }, verdict: 'unverified' })
  const run1: FactCheck = {
    version: 1, ran_at: '2026-10-01T10:00:00.000Z', body_hash: 'x', independent_checker: 'perplexity:sonar-pro',
    claims: [passed(A, 'Koa scored 0.86'), passed(A, 'GPT-5.5 scored 0.90'), passed(B, 'Salesforce hosts Koa itself'), failed(C)],
    set_aside: [{ sentence: D, reason: 'labelled_inference' }], passed: false, blocking: 1, single_source: 0,
  }
  const ledger = settle(BODY, run1, null, hash)

  test('a run settles what passed and what was set aside, never what failed', () => {
    expect(ledger.sentences[sentenceKey(A)]).toMatchObject({ status: 'passed', at: run1.ran_at })
    expect(ledger.sentences[sentenceKey(A)]!.claims).toHaveLength(2)
    expect(ledger.sentences[sentenceKey(B)]).toMatchObject({ status: 'passed' })
    expect(ledger.sentences[sentenceKey(D)]).toMatchObject({ status: 'set_aside', reason: 'labelled_inference' })
    expect(ledger.sentences[sentenceKey(C)]).toBeUndefined()
  })

  test('the next run checks only what changed or failed', () => {
    // Run 2's lister reads A, B and D as claims (D is the commentary it set
    // aside before), and C again.
    const listed = [A, B, C, D].map(sentence => ({ sentence, claim: sentence, kind: 'other' as const }))
    const r = carryForward(BODY, listed, [], ledger, hash)
    expect(r.toCheck.map(c => c.sentence)).toEqual([C])
    expect(r.carried.map(c => c.claim)).toEqual(['Koa scored 0.86', 'GPT-5.5 scored 0.90', 'Salesforce hosts Koa itself'])
    expect(r.carried.every(c => c.carried_from === run1.ran_at)).toBe(true)
    expect(r.setAside).toEqual([{ sentence: D, reason: `kept from ${run1.ran_at}: labelled_inference` }])
    expect(r.sentences).toBe(3)
    expect(factLedgerCoverage(BODY, ledger, hash)).toEqual({
      ledger_usable: true,
      total_sentences: 4,
      reusable_sentences: 3,
      fresh_sentences: 1,
    })
  })

  test('a changed sentence is checked in full, and the ledger forgets its old words', () => {
    const changed = BODY.replace('0.90', '0.91')
    const r = carryForward(changed, [{ sentence: A.replace('0.90', '0.91'), claim: 'GPT-5.5 scored 0.91', kind: 'number' }], [], ledger, hash)
    expect(r.toCheck).toHaveLength(1)
    expect(r.carried).toHaveLength(0)
    const next = settle(changed, { ...run1, claims: [], set_aside: [] }, ledger, hash)
    expect(next.sentences[sentenceKey(A)]).toBeUndefined()
    expect(next.sentences[sentenceKey(B)]).toMatchObject({ status: 'passed' })
  })

  test('G4: a leftover in a settled sentence skips the second look and is carried exactly as a full run carries it', () => {
    // Krish, 2026-10-15: "only if you are 110% sure this does not degrade the quality". Whatever the second look
    // would answer for a settled sentence (claims, or nothing), the full run carries the same result.
    const leftovers = [A, C, D].map(sentence => ({ sentence, claim: sentence, kind: 'unclassified' as const }))
    const split = settledLeftovers(BODY, leftovers, ledger, hash)
    expect(split.settled.map(l => l.sentence)).toEqual([A, D])
    expect(split.open.map(l => l.sentence)).toEqual([C])
    const skipped = carryForward(BODY, [...split.settled, ...split.open], [], ledger, hash)
    for (const answer of [[], [{ sentence: A, claim: 'GPT-5.5 scored 0.90', kind: 'number' as const }]]) {
      const full = carryForward(BODY, [...answer, ...leftovers.filter(l => l.sentence !== A || !answer.length)], [], ledger, hash)
      expect(skipped.carried).toEqual(full.carried)
      expect(skipped.toCheck).toEqual(full.toCheck)
      expect(skipped.setAside).toEqual(full.setAside)
    }
    // No ledger, a changed sentence or changed sources: everything goes to the second look.
    expect(settledLeftovers(BODY, leftovers, null, hash).open).toHaveLength(3)
    expect(settledLeftovers(BODY.replace('0.90', '0.91'), [{ sentence: A.replace('0.90', '0.91'), claim: 'x', kind: 'unclassified' }], ledger, hash).settled).toHaveLength(0)
    expect(settledLeftovers(BODY, leftovers, ledger, 'another-sources-hash').settled).toHaveLength(0)
  })

  test('a dated forecast set aside before 2026-11-24 is read again under the new rule', () => {
    // A ledger from before the ruling: the dated forecast was set aside as the piece's own prediction.
    const E = 'By 30 June 2027, Koa leads CRM Bench.'
    const body = `${BODY}

${E}`
    const old: FactLedger = { ...ledger, sentences: { ...ledger.sentences, [sentenceKey(E)]: { status: 'set_aside', at: run1.ran_at, reason: 'prediction' } } }
    const leftovers = [D, E].map(sentence => ({ sentence, claim: sentence, kind: 'unclassified' as const }))
    const split = settledLeftovers(body, leftovers, old, hash)
    expect(split.settled.map(l => l.sentence)).toEqual([D])
    expect(split.open.map(l => l.sentence)).toEqual([E])
    expect(carryForward(body, [{ sentence: E, claim: E, kind: 'other' }], [], old, hash).toCheck.map(c => c.sentence)).toEqual([E])
    expect(factLedgerCoverage(body, old, hash).reusable_sentences).toBe(3)
    expect(settle(body, { ...run1, claims: [], set_aside: [] }, old, hash).sentences[sentenceKey(E)]).toBeUndefined()
    // A set-aside settled under the new rule carries the flag, and is kept.
    const flagged: FactLedger = { ...old, sentences: { ...old.sentences, [sentenceKey(E)]: { status: 'set_aside', at: run1.ran_at, reason: 'second look: reads as a forecast, and a piece makes no prediction; scenario' } } }
    expect(settledLeftovers(body, leftovers, flagged, hash).settled.map(l => l.sentence)).toEqual([D, E])
  })

  test('a claim across two sentences carries only when both are settled', () => {
    const across = { sentence: `${A} ${C}`, claim: 'both', kind: 'other' as const }
    expect(carryForward(BODY, [across], [], ledger, hash).toCheck).toEqual([across])
    const both = { sentence: `${A} ${B}`, claim: 'both', kind: 'other' as const }
    expect(carryForward(BODY, [both], [], ledger, hash).toCheck).toEqual([])
  })

  test('a source only added keeps every line that passed or was set aside; a source removed or changed does not', () => {
    // Krish, 2026-10-14: filing one source re-checked the whole piece, and lines that had passed failed.
    const parts = sourcePartHashes(meta)
    const kept = settle(BODY, run1, null, hash, parts)
    expect(kept.source_parts).toEqual(parts)
    const listed = [A, B, C, D].map(sentence => ({ sentence, claim: sentence, kind: 'other' as const }))
    const added = { materials: [...meta.materials, { id: 'm2', kind: 'paste', title: 'new', content: 'A new source.' }] }
    const r = carryForward(BODY, listed, [], kept, sourcesHash(added), sourcePartHashes(added))
    expect(r.toCheck.map(c => c.sentence)).toEqual([C])
    expect(r.carried).toHaveLength(3)
    expect(Object.keys(settle(BODY, { ...run1, claims: [], set_aside: [] }, kept, sourcesHash(added), sourcePartHashes(added)).sentences)).toHaveLength(3)
    const changed = { materials: [{ ...meta.materials[0], content: 'Koa 0.80. GPT-5.5 0.90.' }] }
    expect(carryForward(BODY, listed, [], kept, sourcesHash(changed), sourcePartHashes(changed)).toCheck).toEqual(listed)
    expect(factLedgerCoverage(BODY, kept, sourcesHash(added), sourcePartHashes(added)).ledger_usable).toBe(true)
  })

  test('new or changed sources, or another gate version, start the ledger again', () => {
    const listed = [{ sentence: A, claim: 'Koa scored 0.86', kind: 'number' as const }]
    const moreSources = { materials: [...meta.materials, { id: 'm2', kind: 'paste', title: 'new', content: 'A new source.' }] }
    expect(sourcesHash(moreSources)).not.toBe(hash)
    expect(carryForward(BODY, listed, [], ledger, sourcesHash(moreSources)).toCheck).toEqual(listed)
    expect(carryForward(BODY, listed, [], { ...ledger, version: 2 as never }, hash).toCheck).toEqual(listed)
    expect(Object.keys(settle(BODY, { ...run1, claims: [], set_aside: [] }, ledger, sourcesHash(moreSources)).sentences)).toHaveLength(0)
    expect(factLedgerCoverage(BODY, ledger, sourcesHash(moreSources))).toEqual({
      ledger_usable: false,
      total_sentences: 4,
      reusable_sentences: 0,
      fresh_sentences: 4,
    })
  })

  test('an exact short scenario label settles without fuzzy-matching other text', () => {
    const body = 'Guess one.\n\nAmazon wins.'
    const result = {
      ...run1,
      claims: [],
      set_aside: [
        { sentence: 'Guess one.', reason: 'scenario label' },
        { sentence: 'Amazon wins.', reason: 'hypothetical outcome' },
      ],
    }
    const ledger = settle(body, result, undefined, hash)
    expect(factLedgerCoverage(body, ledger, hash)).toEqual({
      ledger_usable: true,
      total_sentences: 2,
      reusable_sentences: 2,
      fresh_sentences: 0,
    })
  })
})

describe('a table copied from a PDF', () => {
  // Piece 3's Table 1 was filed as flattened text: "Claude Opus 4.8 69.0 86.2
  // ... 0.87 OpenAI GPT-5.5 62.5 ... 0.90". The reader read the wrong column
  // twice (walk log F50). It is told how a flattened row maps to its columns,
  // and code still confirms the quoted row carries the claim's numbers.
  test('the on-file reader is told how to read a flattened row', () => {
    assert.match(ON_FILE_SYSTEM, /A table copied from a PDF loses its grid/)
    assert.match(ON_FILE_SYSTEM, /quote the whole row together with the header line/)
  })
  test('a whole flattened row carries the score it is quoted for', () => {
    const source = '> Tau2Bench BFCL CRM Bench Model Airline Retail Telecom Weighted Avg. Acc. Topic Func. Text Weighted Avg.\n> Claude Opus 4.8 69.0 86.2 64.0 74.00 78.18 0.99 0.83 0.79 0.87 OpenAI GPT-5.5 62.5 81.6 95.8 83.99 67.63 0.99 0.82 0.89 0.90'
    assert.equal(quoteHolds('OpenAI GPT-5.5 62.5 81.6 95.8 83.99 67.63 0.99 0.82 0.89 0.90', source, 'GPT-5.5 scored 0.90 on CRM Bench.'), true)
  })
})

describe('a long piece is checked across runs, never blocked for its length (F57)', () => {
  test('one run checks at most the cap of new claims and says how many wait', () => {
    const claims = Array.from({ length: 67 }, (_, i) => `claim ${i}`)
    const { now, later } = splitFresh(claims, 60)
    expect(now).toHaveLength(60)
    expect(now[0]).toBe('claim 0')
    expect(later).toBe(7)
  })

  test('under the cap, every new claim is checked now', () => {
    expect(splitFresh(['a', 'b'], 60)).toEqual({ now: ['a', 'b'], later: 0 })
  })

  test('claims left for the next run read as waiting, not as failures', () => {
    const body = 'One. Two.'
    const base = { version: FACT_GATE_VERSION, ran_at: '2026-10-05T13:30:00Z', body_hash: '', independent_checker: 'perplexity:sonar-pro', claims: [], set_aside: [], single_source: 0 }
    const waiting = gateStatus({ fact_check: { ...base, body_hash: bodyHash(body), passed: false, blocking: 7, unchecked: 7 } }, body)
    expect(waiting.ok).toBe(false)
    expect(waiting.reason).toMatch(/7 claims are still to check/)
    const mixed = gateStatus({ fact_check: { ...base, body_hash: bodyHash(body), passed: false, blocking: 8, unchecked: 7 } }, body)
    expect(mixed.reason).toMatch(/8 claims failed the fact check/)
  })
})

// The free pre-check: no model, no verdict, only what a paid run would find.
describe('numbersNotOnFile', () => {
  const meta = { materials: [{ kind: 'paste', verbatim: true, url: 'https://example.com/a', content: SOURCES }] }
  test('a number on file by value is not listed, whatever its spelling', () => {
    expect(numbersNotOnFile('Cisco pays about $10000 a year per person. It has 90,000 employees.', meta)).toEqual([])
  })
  test('a number on no source is listed with its sentence', () => {
    expect(numbersNotOnFile('Glean says 96% of usage runs on frontier models.', meta))
      .toEqual([{ sentence: 'Glean says 96% of usage runs on frontier models.', numbers: ['96'] }])
  })
  test('a forecast and a confidence line are read like any other sentence, as the gate reads them', () => {
    expect(numbersNotOnFile('By 30 June 2027, OpenAI will make thinking the default.\n\nHow sure we are: 35%.', meta)).toEqual([
      { sentence: 'By 30 June 2027, OpenAI will make thinking the default.', numbers: ['30', '2027'] },
      { sentence: 'How sure we are: 35%.', numbers: ['35'] },
    ])
  })
  test('a model label is separate from a headline that introduces a date', () => {
    expect(numbersNotOnFile('## GPT-5\n\nCisco has 90,000 employees.', meta)).toEqual([])
    expect(numbersNotOnFile('## GPT-5 IN 2031\n\nCisco has 90,000 employees.', meta))
      .toEqual([{ sentence: 'GPT-5 IN 2031', numbers: ['5', '2031'] }])
  })
})

describe('G3: a ceiling on paid reruns per piece per day', () => {
  test('two runs a day go; a third needs Krish\'s words, which are kept with the count', () => {
    const day = '2026-10-18'
    let meta: Record<string, any> = {}
    expect(rerunCeiling(meta, day, '')).toBeNull()
    meta = { fact_runs: countRun(meta, day, `${day}T09:00:00Z`, '') }
    expect(rerunCeiling(meta, day, '')).toBeNull()
    meta = { fact_runs: countRun(meta, day, `${day}T10:00:00Z`, '') }
    expect(rerunCeiling(meta, day, '')).toMatch(/third needs Krish's words/)
    expect(rerunCeiling(meta, day, 'go ahead, one more')).toBeNull()
    meta = { fact_runs: countRun(meta, day, `${day}T11:00:00Z`, 'go ahead, one more') }
    expect(meta.fact_runs).toEqual({ day, count: 3, said: [{ at: `${day}T11:00:00Z`, said: 'go ahead, one more' }] })
    // A new day starts the count again.
    expect(rerunCeiling(meta, '2026-10-19', '')).toBeNull()
    expect(countRun(meta, '2026-10-19', '2026-10-19T08:00:00Z', '')).toEqual({ day: '2026-10-19', count: 1 })
  })
  test('the route refuses before any model call and counts each stored run', () => {
    const check = readFileSync('apps/control-plane/api/content-ideas/[id]/fact-check.ts', 'utf8')
    assert.ok(check.indexOf("reason: 'rerun_ceiling'") < check.indexOf('new GateRun()'))
    assert.match(check, /fact_runs: countRun\(nowMeta, today, result\.ran_at, said\)/)
  })
})

describe('Krish signs off a line the checker could not match (guard G9)', () => {
  const body = 'x'.repeat(300)
  const line = (sentence: string, verdict: CheckedClaim['verdict']): CheckedClaim => ({ ...checked(verdict), sentence })
  const fc = summarise([line('Think of it as a car.', 'unverified'), line('Nearly 80%.', 'unverified'), line('A fact.', 'verified')], [], body, 'perplexity:sonar-pro')

  test('a line he passes in his words stops blocking; the gate opens when every one is passed', () => {
    const one = signOff(fc, [{ sentence: 'Think of it as a car.', said: 'the car is our analogy, fine' }], '2026-10-18T12:00:00Z')
    assert.equal(one.ok, true)
    if (!one.ok) return
    assert.equal(stillBlocking(one.fact_check).length, 1)
    assert.equal(gateStatus({ fact_check: one.fact_check }, body).ok, false)
    const both = signOff(one.fact_check, [{ sentence: 'Nearly 80%.', said: 'the paper says nearly 80%' }])
    assert.equal(both.ok, true)
    if (!both.ok) return
    assert.deepEqual(both.fact_check.signed_off!.map(s => [s.decided_by, s.verdict]), [['Krish', 'unverified'], ['Krish', 'unverified']])
    assert.equal(gateStatus({ fact_check: both.fact_check }, body).ok, true)
    for (const side of ['on_file', 'independent'] as const) {
      const damaged = structuredClone(both.fact_check)
      damaged.claims[0]![side].verdict = 'contradicted'
      expect(gateStatus({ fact_check: damaged }, body).ok).toBe(false)
    }
    for (const broken of [{ at: '' }, { verdict: '' }, { said: ' ' }, { decided_by: 'fixture' }]) {
      const signs = both.fact_check.signed_off!.map(s => ({ ...s, ...broken }))
      assert.equal(gateStatus({ fact_check: { ...both.fact_check, signed_off: signs } }, body).ok, false)
    }
    // A changed word in the body still undoes the whole check.
    assert.equal(gateStatus({ fact_check: both.fact_check }, body + 'y').ok, false)
  })

  test('without his words, or for a line that is not blocking, nothing is signed', () => {
    assert.equal(signOff(fc, [{ sentence: 'Think of it as a car.', said: ' ' }]).ok, false)
    assert.equal(signOff(fc, [{ sentence: 'A fact.', said: 'fine' }]).ok, false)
    assert.equal(signOff(fc, [{ sentence: 'A line not in the piece.', said: 'fine' }]).ok, false)
    assert.equal(signOff(fc, []).ok, false)
  })

  test('a line the sources contradict is refused, with his words or without (Krish, 2026-10-18)', () => {
    const bad = summarise([line('Think of it as a car.', 'unverified'), line('Ten times the cost.', 'contradicted')], [], body, 'perplexity:sonar-pro')
    const out = signOff(bad, [{ sentence: 'Think of it as a car.', said: 'fine' }, { sentence: 'Ten times the cost.', said: 'I checked, fine' }])
    assert.equal(out.ok, false)
    if (!out.ok) assert.match(out.error, /contradict/)
    assert.equal(bad.signed_off, undefined)
  })

  test('claims a run left unchecked keep the gate shut', () => {
    const signed = signOff(fc, [{ sentence: 'Think of it as a car.', said: 'fine' }, { sentence: 'Nearly 80%.', said: 'fine' }])
    if (!signed.ok) throw new Error(signed.error)
    assert.equal(gateStatus({ fact_check: { ...signed.fact_check, unchecked: 2, blocking: 4 } }, body).ok, false)
  })

  test('a new run keeps a sign-off only while its exact sentence still blocks', () => {
    const signed = signOff(fc, [{ sentence: 'Think of it as a car.', said: 'fine' }])
    if (!signed.ok) throw new Error(signed.error)
    const rerun = summarise([line('Think of it as a car.', 'unverified')], [], body, 'perplexity:sonar-pro')
    assert.equal(carrySignOffs(signed.fact_check, rerun).signed_off!.length, 1)
    const disputed = summarise([line('Think of it as a car.', 'contradicted'), ...rerun.claims], [], body, 'fixture')
    expect(gateStatus({ fact_check: { ...disputed, passed: true, blocking: 0 } }, body).ok).toBe(false)
    expect(gateStatus({ fact_check: { ...rerun, passed: true, claims: [null] } }, body).ok).toBe(false)
    expect(carrySignOffs(signed.fact_check, disputed).signed_off).toBeUndefined()
    expect(signOff(disputed, [{ sentence: 'Think of it as a car.', said: 'fixture' }]).ok).toBe(false)
    expect(gateStatus({ fact_check: { ...disputed, signed_off: signed.fact_check.signed_off } }, body).ok).toBe(false)
    const reworded = summarise([line('Think of it as a lorry.', 'unverified')], [], body, 'perplexity:sonar-pro')
    assert.equal(carrySignOffs(signed.fact_check, reworded).signed_off, undefined)
  })
})

describe('no bare scores in the article (house rule PLAIN_SCORES, Krish 2026-10-18)', () => {
  test("the article's own lines he named are refused, and their plain versions pass", async () => {
    const { bareScores, publishChecks } = await import('../../apps/control-plane/api/_publishChecks.js')
    const old = 'Claude Sonnet 5.5 on its highest setting scored 56 against that 42.3, at about ten times the cost per task of Opus 5.5 on its lowest. '
      + 'On Anthropic\'s own chart for one test of computer tasks, Opus 5.5 at medium scored 57.6% for $2.94, against 52.3% for $15.83 from Opus 5 at max.'
    assert.deepEqual(bareScores(old).map(f => f.number), ['56', '57.6%'])
    const plain = 'Claude Sonnet 5.5 on its highest setting did about a third better than Opus 5.5 on its lowest, at about ten times the cost per task. '
      + 'On Anthropic\'s own chart for one test of computer tasks, Opus 5.5 at its default setting beat Opus 5 at max effort for about a fifth of the cost. '
      + 'It scored 40% higher. Nearly 80% of the conversations were about three things. GPT-6.1 Sol came out in 2026. '
      + 'Its test scores are on the release notes, https://help.openai.com/en/articles/6825453-chatgpt-release-notes'
    assert.deepEqual(bareScores(plain), [])
    const check = publishChecks(old, { ok: true, reason: null }).find(c => c.id === 'PLAIN_SCORES')!
    assert.equal(check.blocking, true)
    assert.equal(check.ok, false)
  })
})

describe('evidence pins after a check', () => {
  const body = 'The total was 42.'
  const meta = { research: [body] }
  const fact_check = summarise([{ ...checked('verified'), sentence: body, claim: body,
    independent: { ...checked('verified').independent, evidence: body },
    on_file: { verdict: 'supported', quote: body, note: null } }], [], body, 'fixture')
  const fact_ledger = settle(body, fact_check, null, sourcesHash(meta), sourcePartHashes(meta))
  const read = (research: string[]) => gateStatus({ research, fact_check, fact_ledger }, body)
  test('a source replacement or removal invalidates unchanged copy', () => {
    expect(read([body]).ok).toBe(true)
    expect(read(['The total was 24.'])).toMatchObject({ ok: false, reason: expect.stringMatching(/source/) })
    expect(read([]).ok).toBe(false)
  })
  test('filing additional evidence keeps the existing ledger', () => {
    expect(read([body, 'Appendix']).ok).toBe(true)
  })
  test('a saved review is pinned to the evidence, with stable field order and the original ledger on additions', () => {
    const original = checkedArticle({ ...meta, fact_check, fact_ledger }, body)
    const reordered = Object.fromEntries(Object.entries(fact_check).reverse())
    expect(original?.sources_sha256).toBe(fact_ledger.sources_hash)
    expect(checkedArticle({ research: [body, 'Appendix'], fact_check: reordered, fact_ledger }, body)).toEqual(original)
    const revision = structuredClone(fact_check)
    revision.claims[0]!.independent.evidence = 'New report. The total was 42.'
    const ledger = settle(body, revision, undefined, sourcesHash(meta), sourcePartHashes(meta))
    const current = checkedArticle({ ...meta, fact_check: revision, fact_ledger: ledger }, body)
    expect(current?.text_sha256).toBe(original?.text_sha256)
    expect(current?.parent_sha256).not.toBe(original?.parent_sha256)
  })
  test('a missing claim or damaged check cannot inherit the settled verdict', () => {
    const claim = fact_check.claims[0]!
    for (const claims of [[], [{ ...claim, independent: null }], [{ ...claim, on_file: null }],
      [{ ...claim, on_file: { ...claim.on_file, quote: 'The total was 24.' } }],
      [{ ...claim, independent: { ...claim.independent, evidence: 'Changed after the original check.' } }]]) {
      expect(gateStatus({ ...meta, fact_ledger, fact_check: { ...fact_check, claims } }, body).ok).toBe(false)
    }
  })
  test('matching records cannot turn a quote for a different number into support', () => {
    const wrong = 'The total was 24.'
    const materials = [{ id: 'register', kind: 'paste', content: wrong, verbatim: true, url: 'https://example.test/source' }]
    const claim = { ...checked('verified_on_file'), sentence: body, claim: body }
    claim.on_file.quote = wrong
    const fc = summarise([claim], [], body, 'fixture')
    const ledger = settle(body, fc, null, sourcesHash({ materials }), sourcePartHashes({ materials }))
    expect(gateStatus({ materials, fact_check: fc, fact_ledger: ledger }, body).ok).toBe(false)
    expect(gateStatus({ materials, fact_check: { ...fc, claims: [] }, fact_ledger: { ...ledger, sentences: {} } }, body).ok).toBe(false)
  })
})

describe('visible numbers survive claim extraction', () => {
  const sentence = 'The weekly register contains 24 distinct entries.'
  const paraphrase = 'The register contains entries.'
  const wrong = 'The weekly register contains 42 distinct entries.'
  const shortened: CheckedClaim = { ...checked('verified_on_file'), sentence, claim: paraphrase,
    on_file: { verdict: 'supported', primary: true, quote: wrong, note: null } }
  test('neither reading can erase the figure, including a partial answer', () => {
    expect(sweep(sentence, [shortened], []).claims.some(c => c.claim.includes('24'))).toBe(true)
    const left = leftoversOf(sweep(sentence, [], []))
    const second = resolveLeftovers(left, [{ i: 0, claims: [{ claim: paraphrase, kind: 'other' }], reason: '' }])
    expect(second.claims.some(c => c.claim.includes('24'))).toBe(true)
  })
  test('a shorter claim cannot settle, be carried, become a parent or clear the gate', () => {
    const materials = [{ id: 'register', kind: 'paste', content: wrong, verbatim: true, url: 'https://example.test/register' }]
    const hash = sourcesHash({ materials })
    const fact_check = summarise([shortened], [], sentence, 'fixture')
    const key = sentenceKey(sentence)
    const ledger = settle(sentence, fact_check, null, hash)
    expect(ledger.sentences[key]).toBeUndefined()
    const old = { ...ledger, sentences: { [key]: { at: fact_check.ran_at, status: 'passed' as const, claims: [shortened] } } }
    expect(carryForward(sentence, [shortened], [], old, hash).toCheck).toEqual([shortened])
    for (const fact_ledger of [old, ledger, undefined]) {
      const meta = { materials, fact_check, fact_ledger }
      expect(gateStatus(meta, sentence).ok).toBe(false)
      expect(checkedArticle(meta, sentence)).toBeNull()
    }
  })
  test('two claims can account for one sentence without treating a link address as evidence', () => {
    const line = 'There are 42 rows and [24 names](https://example.test/2026).'
    const claims = ['The register has 42 rows.', 'There are 24 names.'].map(quote => ({
      ...shortened, sentence: line, claim: quote, on_file: { ...shortened.on_file, quote },
    }))
    const materials = [{ id: 'register', kind: 'paste', url: 'https://example.test/register', content: claims.map(c => c.claim).join(' '), verbatim: true }]
    const fact_check = summarise(claims, [], line, 'fixture')
    const fact_ledger = settle(line, fact_check, null, sourcesHash({ materials }))
    expect(sweep(line, claims, []).claims).toHaveLength(2)
    expect(gateStatus({ materials, fact_check, fact_ledger }, line).ok).toBe(true)
    const missing = { ...claims[1]!, claim: 'See [names](https://example.test/24).' }
    expect(sweep(line, [claims[0]!, missing], []).claims.some(c => c.claim.includes('24 names'))).toBe(true)
  })
})

describe('quantities stay attached to the evidence that earned the verdict', () => {
  const line = 'The register lists 42 rows and [24 distinct entries](https://example.test/2026).'
  const file = (quote: string): CheckedClaim => ({
    ...checked('verified_on_file'), sentence: line, claim: quote,
    on_file: { verdict: 'supported', quote, primary: true, note: null },
  })
  test('a compound sentence can cite two passages in reverse order but cannot switch their labels', () => {
    for (const correct of [false, true]) {
      const claims = [file(`It lists ${correct ? 24 : 42} distinct entries.`), file(`It lists ${correct ? 42 : 24} rows.`)]
      const materials = [{ id: 'register', kind: 'paste', url: 'https://example.test/register', verbatim: true, content: claims.map(c => c.claim).join(' ') }]
      const fact_check = summarise(claims, [], line, 'fixture')
      const fact_ledger = settle(line, fact_check, undefined, sourcesHash({ materials }))
      const meta = { materials, fact_check, fact_ledger }
      expect(!!checkedArticle(meta, line)).toBe(correct)
      expect(!!fact_ledger.sentences[sentenceKey(line)]).toBe(correct)
      expect(figuresOnFile(line, claims)).toBe(correct)
      expect(sweep(line, claims, []).claims).toHaveLength(correct ? 2 : 3)
      const left = leftoversOf(sweep(line, [], []))
      expect(resolveLeftovers(left, [{ i: 0, claims, reason: '' }]).claims).toHaveLength(correct ? 2 : 3)
    }
  })
  test('a numerical headline needs its own support even when the body has already passed', () => {
    const sentence = 'There are 24 distinct entries in the register.'
    const claim = { ...file(sentence), sentence }
    const materials = [{ id: 'register', kind: 'paste', url: 'https://example.test/register', verbatim: true, content: sentence }]
    for (const title of ['The register has 42 distinct entries.', '42 rows', 'It cost £42', 'Growth of 42%',
      'Distinct entries: 42', 'The weekly register contains 42', 'A tally of 42']) {
      const body = '# ' + title + '\n\n' + sentence
      const fact_check = summarise([claim], [], body, 'fixture')
      expect(numbersNotOnFile(body, { materials })).toEqual([{ sentence: title, numbers: ['42'] }])
      expect(leftoversOf(sweep(body, [claim], [])).map(c => c.sentence)).toContain(title)
      expect(checkedArticle({ materials, fact_check }, body)).toBeNull()
      expect(figuresOnFile(body, [claim])).toBe(false)
    }
    const title = '24 entries'
    const body = '## The 5 Whys\n\n## ' + title + '\n\n' + sentence
    const claims = [claim, { ...claim, claim: title, sentence: title }]
    const fact_check = summarise(claims, [], body, 'fixture')
    const fact_ledger = settle(body, fact_check, undefined, sourcesHash({ materials }))
    expect(leftoversOf(sweep(body, claims, []))).toHaveLength(0)
    expect(factLedgerCoverage(body, fact_ledger, sourcesHash({ materials })).reusable_sentences).toBe(2)
    expect(checkedArticle({ materials, fact_check, fact_ledger }, body)).toBeTruthy()
  })
  test('a web verdict cannot make a different or absent quantity pass or carry forward', () => {
    const sentence = 'There were 24 distinct entries.'
    for (const evidence of [sentence, 'There were 42 distinct entries.', 'There were entries.', 'See https://example.test/24']) {
      const web = checked('verified_web')
      web.sentence = web.claim = sentence
      web.on_file = { verdict: 'not_found', quote: null, note: null }
      web.independent.evidence = evidence
      const fact_check = summarise([web], [], sentence, 'fixture')
      const fact_ledger = settle(sentence, fact_check, undefined, sourcesHash({}))
      expect(!!checkedArticle({ fact_check, fact_ledger }, sentence)).toBe(evidence === sentence)
      expect(!!fact_ledger.sentences[sentenceKey(sentence)]).toBe(evidence === sentence)
    }
  })
  test('rejects conflicting signs, currencies, percentages and magnitudes without rounding the digits', () => {
    for (const [a, b] of [
      ['−24 percent', '+24%'], ['-24', '24'], ['24%', '24 entries'], ['£24 million', '£24 thousand'],
      ['$24 million', '£24 million'], ['£24m', '£24k'], ['US$24', '£24'], ['9007199254740993', '9007199254740992'], ['24 entries', '[entries](https://example.test/24)'],
    ] as const) {
      const passage = `The reported total is ${b}.`
      expect(figuresCovered(a, [passage]), a).toBe(false)
      expect(quoteHolds(passage, passage, a), a).toBe(false)
    }
    for (const [a, b] of [['-24 percent', '−24%'], ['£24 million', 'GBP 24.00 million'], ['GPT-5 in 2025-26', 'GPT-5 in 2025–26'],
      ['$10,000.00', 'USD 10000'], ['$24', 'US$24'], ['24 per cent', '24%'], ['24, 42', '42 and 24']] as const)
      expect(figuresCovered(a, [b]), a).toBe(true)
  })
})

describe('verbatim evidence keeps each amount whole', () => {
  const quote = '24 distinct entries are on the list.'
  const larger = '124 distinct entries are on the list.'
  const sentence = 'The weekly register contains 24 distinct entries.'
  const claim: CheckedClaim = { ...checked('verified_on_file'), sentence, claim: sentence,
    on_file: { verdict: 'supported', primary: true, quote, note: null } }
  const fact_check = summarise([claim], [], sentence, 'fixture')
  test('no excerpt starts or stops inside an amount, including either side of an ellipsis', () => {
    for (const [excerpt, source] of [[quote, larger], ['The price was £24', 'The price was £240.'],
      ['The price was £24', 'The price was £24.99.'], ['The price was £24', 'The price was £24 million.'],
      ['24% of the total balance.', '−24% of the total balance.'], ['£24 million invested.', '-£24 million invested.'],
      ['The count was 24 ... as reported yesterday.', 'The count was 240 entries as reported yesterday.'],
      ['The original register ... 24 distinct entries.', 'The original register had 124 distinct entries.'],
      ['The list has 24 entries.', 'The list has 2 4 entries.'],
      ['The original register ... as reported yesterday.', 'The original register.\n### SOURCE: second\nas reported yesterday.'],
    ] as const) expect(quoteHolds(excerpt, source, ''), source).toBe(false)
    expect(quoteHolds(quote, larger + '\n' + quote, sentence)).toBe(true)
    expect(quoteHolds('The original register ... 24 distinct entries.',
      'The original register had 124 distinct entries. It now has 24 distinct entries.', sentence)).toBe(true)
  })
  test('source addresses, display titles and larger numbers cannot support an article, including before ledgers', () => {
    for (const content of [larger, 'distinct entries are on the list.', 'https://example.test/24\ndistinct entries are on the list.', quote]) {
      const materials = [{ id: 'reg', kind: 'paste', verbatim: true, title: '24', url: 'https://example.test/24', content }]
      const hash = sourcesHash({ materials })
      const ledger = settle(sentence, fact_check, undefined, hash)
      for (const fact_ledger of [ledger, undefined]) {
        const meta = { materials, fact_check, fact_ledger }
        expect(!!checkedArticle(meta, sentence), content).toBe(content === quote)
        expect(gateStatus(meta, sentence).ok).toBe(content === quote)
      }
      expect(!!numbersNotOnFile(sentence, { materials }).length).toBe(content !== quote)
    }
    for (const url of [undefined, 'mailto:reader@example.test', 'https://user:pass@example.test', 'not a link']) {
      const materials = [{ id: 'reg', kind: 'paste', verbatim: true, content: quote, url }]
      expect(checkedArticle({ materials, fact_check }, sentence)).toBeNull()
    }
    expect(checkedArticle({ fact_check }, sentence)).toBeNull()
  })
})

test('an Observatory headline cannot verify itself and an overturned idea stays on hold',()=>{
  const meta={source_label:'AI Observatory',adjacent_stories:[{title:'The invented result',url:'https://one.example'}]}
  assert.doesNotMatch(sourcesText(meta),/invented result/)
  assert.match(gateStatus({...meta,observatory_withdrawn:true},'body').reason||'',/overturned/)
})
