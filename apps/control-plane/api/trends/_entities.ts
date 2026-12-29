// Alias matching for the entity layer. Pure, no client, no I/O.
//
// The nine lanes are a taxonomy of SUBJECTS: model, economics, governance. They
// answer "is agentic orchestration rising" and they cannot answer "how is
// Anthropic's share of coverage moving against OpenAI", because until
// trend_entities there was no company, lab, model or person anywhere in the
// system. Every competitive question is about things that act.
//
// This is the cheap extractor and deliberately the first one: curated aliases,
// word-boundary matched, no model call, no key, fully deterministic. It misses
// a lab nobody has added to the registry, and that miss is visible and fixed by
// adding a row, which is a much better failure than an LLM quietly inventing an
// entity or tagging one company three ways.

export interface Entity {
  slug: string
  aliases: string[]
}

/**
 * One case-insensitive, word-bounded matcher per alias.
 *
 * The boundaries are the whole quality of the series. Without them 'rag'
 * matches 'fragment' and 'storage', 'mcp' matches inside an identifier, and
 * the chart looks busy while meaning nothing. A false positive here does not
 * throw: it inflates somebody's share of voice for months and the chart gives
 * no hint.
 *
 * The boundary is letters AND digits, not the \b of a plain word boundary, so
 * 'gpt' does not match inside 'gpt5'. The alias is escaped because real ones
 * contain dots ('x.ai') and hyphens ('gpt-4'), and an unescaped dot matches
 * any character, which is the same bug wearing a different hat.
 */
export function aliasMatcher(alias: string): RegExp {
  const escaped = alias.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
  return new RegExp(`(?<![\\p{L}\\p{N}])${escaped}(?![\\p{L}\\p{N}])`, 'iu')
}

/**
 * Which entities a piece of text mentions, with the alias that matched so a
 * bad alias can be found and fixed rather than merely distrusted.
 *
 * An entity is returned once however many of its aliases hit, or an entity
 * with more synonyms in the registry would outrank one with fewer purely
 * because somebody was more thorough writing it up.
 */
export function matchEntities(
  text: string,
  entities: Entity[],
): Array<{ slug: string; matchedOn: string }> {
  const out: Array<{ slug: string; matchedOn: string }> = []
  for (const entity of entities) {
    for (const alias of entity.aliases) {
      if (!alias) continue
      if (aliasMatcher(alias).test(text)) {
        out.push({ slug: entity.slug, matchedOn: alias })
        break
      }
    }
  }
  return out
}

// A server can return fewer than the requested number of rows. Only an empty
// page ends the scan. Descending ids put fresh observations first on a retry.
export async function tagPages(
  entities: Entity[],
  page: (before: number | null) => Promise<Array<{
    id: number; title: string | null; snippet: string | null
    tags: Array<{ extractor: string; entity_slug: string }>
  }>>,
  insert: (rows: Array<{ observation_id: number; entity_slug: string; extractor: string; confidence: number; matched_on: string }>) => Promise<number>,
) {
  let before: number | null = null
  let scanned = 0, tagged = 0, already = 0, pages = 0
  for (;;) {
    const batch = await page(before)
    if (!batch.length) return { scanned, tagged, already, pages }
    pages++
    const pending = []
    for (const o of batch) {
      if (!Number.isSafeInteger(o.id) || o.id < 1 || (before !== null && o.id >= before)) throw new Error('Entity scan cursor did not advance')
      before = o.id
      const known = new Set(o.tags.filter(t => t.extractor === 'alias').map(t => t.entity_slug))
      const hits = matchEntities([o.title, o.snippet].join(' '), entities).filter(hit => !known.has(hit.slug))
      if (known.size && !hits.length) already++
      else scanned++
      for (const hit of hits) pending.push({
        observation_id: o.id, entity_slug: hit.slug, extractor: 'alias', confidence: 1, matched_on: hit.matchedOn,
      })
    }
    for (let i = 0; i < pending.length; i += 500) tagged += await insert(pending.slice(i, i + 500))
  }
}
