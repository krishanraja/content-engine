import { createHash } from 'node:crypto'
import { validCheck } from './_checkedTime.js'
import { readMaterials } from './_content.js'
import { gateStatus, sourcesHash, type FactCheck, type FactLedger } from './_factGate.js'
import { receipts } from './_receipts.js'

// One local parent for every file in a pack. Rechecking a corrected source
// creates a new parent even when the final sentence happens to be identical.
export function checkedParent(meta: Record<string, unknown>, body: string): string | null {
  return checkedArticle(meta, body)?.parent_sha256 ?? null
}

/** The same article identity for the making client and a private evidence review. */
export function checkedArticle(meta: Record<string, unknown>, body: string) {
  return articleEvidence(meta, body)?.checked_article ?? null
}

export function articleEvidence(meta: Record<string, unknown>, body: string) {
  const article = body.replace(/\r\n?/g, '\n').trim()
  const fc = meta.fact_check as FactCheck | undefined
  if (!article || !fc || !validCheck(fc.ran_at) || !gateStatus(meta, body, { requireSources: true }).ok) return null
  const ledger = meta.fact_ledger as FactLedger | undefined
  const sources_sha256 = ledger?.sources_hash ?? sourcesHash(meta)
  const text_sha256 = createHash('sha256').update(article).digest('hex')
  // Pin the verdicts and quotes themselves so an edited response cannot
  // simply repeat the old IDs. Match pack_evidence.py's sorted UTF-8 JSON.
  const passages = receipts(fc, readMaterials(meta))
  // Bind the source the editor sees to its passage, even when two records
  // contain the same words. Formatting and screen-fit hints may change.
  const citations = passages.map(r => [r.sentence, r.quote, r.source.title, r.source.url])
  const proof = JSON.stringify([text_sha256, sources_sha256, fc, citations], (_, value) =>
    value && typeof value === 'object' && !Array.isArray(value)
      ? Object.fromEntries(Object.keys(value).sort().map(key => [key, value[key]])) : value)
  const checked_article = { parent_sha256: createHash('sha256').update(proof).digest('hex'), text_sha256, sources_sha256 }
  return { checked_article, receipts: passages }
}
