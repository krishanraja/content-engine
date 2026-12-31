import { PASSING, norm, quoteFailed, supportedClaim, type CheckedClaim, type FactCheck } from '../../api/_factGate.js'
import { isModelUnavailable } from '../../api/_modelProvider.js'

// Why the fact gate refused a written story (2026-12-30). For five weeks about half the stories the edition wrote were
// refused there, and the record said only `fact_failed`, so nobody could tell a wrong claim from a wrong check or from
// a check that never finished. This keeps, on the refused story's own row in trend_observations, the words that were
// refused, each claim that failed with what both checkers said, and one cause. It decides nothing: hubFactOk
// (editorial.ts) refuses exactly what it refused before. The words are never written to a log.

/** The causes, strongest finding first. A story takes the first that any of its failed claims shows. */
export const REFUSAL_CAUSES = [
  /** The publisher's own text says otherwise. */
  'contradicted_by_source',
  /** The web checker says otherwise and the publisher's text does not. */
  'contradicted_by_web',
  /** The publisher's text does not say it. */
  'not_in_source',
  /** The checker said the text supports it, but the passage it quoted is not in the text or lacks the claim's figure. */
  'quote_mismatch',
  /** Claims left unchecked, no independent checker, or a check that failed part-way. */
  'check_unfinished',
  /** No claim failed for any reason above, and the rule for an edition story still said no. */
  'gate_rule',
] as const
export type RefusalCause = typeof REFUSAL_CAUSES[number]

export type RefusedClaim = {
  claim: string
  cause: RefusalCause
  verdict: string | null
  on_file: { verdict: string | null; note: string | null; quote: string | null }
  independent: { verdict: string | null; checker: string | null; evidence: string | null }
}
export type FactRefusal = {
  cause: RefusalCause
  headline: string
  dek: string
  why: string
  /** How many claims failed; `claims` holds the first MAX_CLAIMS of them. */
  failed: number
  unchecked: number
  claims: RefusedClaim[]
  /** The provider's failure class when the check threw (api/_modelProvider.ts), or 'error'. Never its message. */
  stopped?: string
}

/** What one claim means for the story. `fact`: a headline or dek claim, supported by the source. `held`: a claim of
 *  the why line, verified. `unresolved`: interpretation nobody could settle, which is allowed. `failed`: refuses it.
 *  `news` is the headline and dek, normalised. This is the claim rule hubFactOk applies, in the one place. */
export function claimStanding(c: CheckedClaim, why: string, news: string): 'fact' | 'held' | 'unresolved' | 'failed' {
  if (typeof c?.sentence !== 'string' || !c.sentence.trim() || typeof c.claim !== 'string' || !c.claim.trim()) return 'failed'
  const line = c.sentence.trim()
  if (!why.includes(line) || news.includes(norm(line))) {
    return supportedClaim(c) && c.on_file.verdict === 'supported' ? 'fact' : 'failed'
  }
  const open = c.verdict === 'unverified'
  if (open) {
    if (!['supported', 'not_found'].includes(c.on_file?.verdict) ||
        !['unclear', 'unavailable'].includes(c.independent?.verdict)) return 'failed'
  } else if (!supportedClaim(c)) return 'failed'
  if (/\d/.test(c.claim) && (c.on_file.verdict !== 'supported' ||
      typeof c.on_file.quote !== 'string' || !c.on_file.quote.trim())) return 'failed'
  return open ? 'unresolved' : 'held'
}

function failedClaims(fact: FactCheck | null, body: string, why: string): CheckedClaim[] {
  if (!Array.isArray(fact?.claims)) return []
  const news = norm(why && body.endsWith(why) ? body.slice(0, -why.length) : body)
  return fact.claims.filter(c => claimStanding(c, why, news) === 'failed')
}

const checkFailed = (s: unknown) => typeof s === 'string' && s.startsWith('check failed:')

function claimCause(c: CheckedClaim): RefusalCause {
  if (c?.on_file?.verdict === 'contradicted') return 'contradicted_by_source'
  if (c?.independent?.verdict === 'contradicted') return 'contradicted_by_web'
  if (c?.on_file?.verdict === 'not_found') {
    if (checkFailed(c.on_file.note)) return 'check_unfinished'
    return quoteFailed(c.on_file.note) ? 'quote_mismatch' : 'not_in_source'
  }
  return !PASSING.has(c?.verdict) && checkFailed(c?.independent?.evidence) ? 'check_unfinished' : 'gate_rule'
}

/** The one cause of a story hubFactOk refused. Pure. A null check is one that threw before it could answer. A finding
 *  outranks an unfinished check, because that finding alone refuses the story. */
export function refusalCause(fact: FactCheck | null, body: string, why: string): RefusalCause {
  const found = new Set(failedClaims(fact, body, why).map(claimCause))
  if (!fact || (fact.unchecked ?? 0) !== 0 || !fact.independent_checker) found.add('check_unfinished')
  return REFUSAL_CAUSES.find(c => found.has(c)) ?? 'gate_rule'
}

export const MAX_CLAIMS = 12

/** Bounded, and safe for a jsonb column: Postgres refuses a NUL or half a surrogate pair, and one refused row would
 *  lose its whole batch of the edition's record. */
function cut(value: unknown, max: number): string | null {
  if (typeof value !== 'string') return null
  const chars = [...value.replace(/[\p{Cc}\p{Cs}]/gu, ' ')]
  return chars.length > max ? chars.slice(0, max - 3).join('') + '...' : chars.join('')
}

/** What the record keeps of a refused story. `error` is what the check threw, when it threw. */
export function factRefusal(fact: FactCheck | null, item: { headline: string; dek: string; why: string }, body: string, error?: unknown): FactRefusal {
  const failed = failedClaims(fact, body, item.why)
  return {
    cause: refusalCause(fact, body, item.why),
    headline: cut(item.headline, 650)!, dek: cut(item.dek, 650)!, why: cut(item.why, 650)!,
    failed: failed.length,
    unchecked: fact?.unchecked ?? 0,
    claims: failed.slice(0, MAX_CLAIMS).map(c => ({
      claim: cut(c?.claim, 300) ?? '',
      cause: claimCause(c),
      verdict: cut(c?.verdict, 40),
      on_file: { verdict: cut(c?.on_file?.verdict, 40), note: cut(c?.on_file?.note, 300), quote: cut(c?.on_file?.quote, 400) },
      independent: { verdict: cut(c?.independent?.verdict, 40), checker: cut(c?.independent?.checker, 60), evidence: cut(c?.independent?.evidence, 300) },
    })),
    ...(error !== undefined ? { stopped: isModelUnavailable(error) ? String(error.failure?.class ?? 'error') : 'error' } : {}),
  }
}
