import { combine, summarise, type CheckedClaim, type OnFileVerdict } from '../../apps/control-plane/api/_factGate.js'

// The publisher can establish a fact on its own when the independent
// checker returned an inconclusive result. A missing result is different.
export function hubClaim(sentence: string, on: OnFileVerdict = 'supported', claim = sentence): CheckedClaim {
  return {
    sentence, claim, kind: 'event',
    on_file: { verdict: on, primary: true, quote: on === 'not_found' ? null : sentence, note: null },
    independent: { verdict: 'unclear', checker: 'fixture', evidence: null, url: null, correct_value: null },
    verdict: combine(on, 'unclear', true),
  }
}

export function hubCheck(body: string, claims = [hubClaim(body)]) {
  return summarise(claims, [], body, 'fixture', '2026-11-26T06:00:00Z')
}
