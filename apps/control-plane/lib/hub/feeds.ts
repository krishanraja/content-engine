import { SaxesParser } from 'saxes'
import { decode } from 'html-entities'
import sources from '../../../../config/hub-sources.json' with { type: 'json' }
import { keywordRegex } from '../../api/_beat.js'
import { classify as curationTag } from '../../api/_curationMix.js'
import { dayMs, isoDay, sectors, trendLanes } from './types.js'
import { admitted, markets, placeOf, type Market, type Region } from './regions.js'

/** `region` is the market whose trade or Google News edition found a story (regions.ts; Ruling, Krish, 2026-12-11). */
export type Feed = { url: string; subsector: string; outlet: string; trend?: string; region?: Region }
export type Candidate = { title: string; url: string; summary: string; date: string; outlet: string; domain: string; sector: string; trend?: string; region?: Region }
/** One Google News search in one market's own edition: the edition decides whose outlets answer. */
const googleNews = (query: string, m: Market) => 'https://news.google.com/rss/search?' + new URLSearchParams({ q: query + ' when:2d', ...m.google })
export const feeds: Feed[] = [...(sources.trades as Feed[]),
  ...sectors.flatMap(s => markets.map(m => ({ subsector: s.key, outlet: 'Google News', region: m.key, url: googleNews(s.query, m) }))),
  ...trendLanes.flatMap(t => markets.map(m => ({ subsector: '', trend: t.key, outlet: 'Google News', region: m.key, url: googleNews(t.query, m) }))),
]
/** Where a candidate is from (regions.ts placeOf): the places its title and summary name, its outlet, its feed's market. */
export const candidatePlace = (row: Pick<Candidate, 'title' | 'summary' | 'domain' | 'region'>) =>
  placeOf({ text: (row.title || '') + ' ' + (row.summary || ''), host: row.domain, found: row.region })
const aiWords = /\b(?:AI|artificial intelligence|machine learning|generative|ChatGPT|OpenAI|Anthropic|Gemini|LLMs?|chatbots?)\b/i
const sports = keywordRegex([{ keywords: sources.sport_keywords }])
const exceptions = keywordRegex([{ keywords: sources.sport_exceptions }], 'gi')
export const ENGLISH = /\b(?:the|and|of|to|in|for|is|on|with|its|that|from|by|as|at|are|has|will|new)\b/gi
export const FOREIGN = /\b(?:el|la|los|las|del|y|que|para|con|una|por|une|les|des|du|est|dans|und|der|die|das|mit|ist|il|di|della|che|per|não|uma|com|het|een|van)\b/gi
export const latinShare = (text: string) => {
  const letters = text.match(/\p{L}/gu) || []
  return letters.length ? letters.filter(l => /\p{Script=Latin}/u.test(l)).length / letters.length : 0
}
/** English only (Krish, 2026-12-04: "non english language news feeding in"): the headline, summary and outlet name are in
 *  Latin script, and the words are English rather than another Latin-script language. */
export function inEnglish(row: Pick<Candidate, 'title' | 'summary' | 'outlet'>) {
  const text = (row.title || '') + ' ' + (row.summary || '')
  if (latinShare(text) < 0.9 || (row.outlet && latinShare(row.outlet) < 0.9)) return false
  const english = text.match(ENGLISH)?.length ?? 0, foreign = text.match(FOREIGN)?.length ?? 0
  return !(foreign >= 3 && foreign > english)
}
// Ruling (Krish, 2026-12-04): sliders replace the bans; the reader is business leaders broadly, and one curation mix
// of bucket shares, set by him and versioned, steers every stage. So the hub drops nothing for its topic: the avoid list
// is retired, and a sector row is kept when it is about AI or names any sector of the curation mix
// (config/curation-mix.json sectors), not only a creative one. What reaches the edition is the curation judges' and the
// mix's call downstream.
export function onBeat(row: Candidate) {
  const text = row.title + ' ' + row.summary
  if (!inEnglish(row)) return false
  // United States, United Kingdom and Australia only, by their shares downstream (Ruling, Krish, 2026-12-11: "This
  // should be usa 60% UK 25% AU 15%"): a story from or about anywhere else never reaches the edition.
  if (!admitted(candidatePlace(row))) return false
  // A trend lane is about AI itself, so it needs AI words, not a sector.
  if (row.trend) return aiWords.test(text)
  // The sport false-positive exceptions ("sports car") come out before either sector test reads the text.
  const sectorText = text.replace(exceptions, ' ')
  return aiWords.test(text) || curationTag(sectorText).sectors.length > 0 || sports.test(sectorText)
}
export function plain(html: string) {
  return decode(html.replace(/<[^>]*>/g, ' ')).replace(/\s+/g, ' ').trim()
}
export function webUrl(raw: string, base?: string) {
  try {
    const u = new URL(raw, base)
    if (u.protocol === 'https:' && !u.username && !u.password && !u.port) return u
  } catch { /* skip a malformed feed link */ }
  return null
}

export function parseFeed(xml: string, feed: Feed, now: number): Candidate[] {
  const rows: Candidate[] = []
  const parser = new SaxesParser()
  const stack: string[] = []
  let fields: Record<string, string> = {}
  let depth = 0
  parser.on('doctype', () => { throw Error('unexpected_feed_doctype') })
  parser.on('opentag', tag => {
    stack.push(tag.name)
    if (!depth && ['item','entry'].includes(tag.name)) {
      depth = stack.length
      fields = {}
    } else if (depth && stack.length === depth + 1) {
      if (tag.name === 'link' && tag.attributes.href && (!tag.attributes.rel || tag.attributes.rel === 'alternate')) fields.link = String(tag.attributes.href)
      if (tag.name === 'source') fields.origin = String(tag.attributes.url || '')
    }
  })
  function append(value: string) {
    if (depth && stack.length > depth) {
      const field = stack[depth]
      fields[field] = ((fields[field] || '') + value).slice(0, 4000)
    }
  }
  parser.on('text', append)
  parser.on('cdata', append)
  parser.on('closetag', () => {
    if (depth && stack.length === depth) {
      depth = 0
      const at = Date.parse(fields.pubDate || fields.published || fields.updated || fields['dc:date'])
      const url = webUrl(fields.link?.trim())
      const google = feed.outlet === 'Google News'
      const outlet = google ? plain(fields.source || '') : feed.outlet
      const domain = (google ? webUrl(fields.origin)?.hostname : new URL(feed.url).hostname)?.replace(/^www\./, '')
      let title = plain(fields.title || '')
      if (google && title.endsWith(' - ' + outlet)) title = title.slice(0, -(outlet.length + 3))
      if (url && title && outlet && domain && at <= now && at >= now - 2 * dayMs) {
        rows.push({ title, url: url.href, date: new Date(at).toISOString(), summary: plain(fields.description || fields.summary || '').slice(0, 380),
          outlet, domain, sector: feed.subsector, ...(feed.trend ? { trend: feed.trend } : {}), ...(feed.region ? { region: feed.region } : {}) })
      }
    }
    stack.pop()
  })
  parser.write(xml).close()
  return rows
}

export type Health = { url: string; empty_since: string | null; retry_on: string | null; checked_on: string }
export function feedHealth(url: string, today: string, hasStories: boolean, prior?: Health): Health {
  const continuous = prior && (prior.retry_on || Date.parse(today) - Date.parse(prior.checked_on) <= dayMs)
  const since = hasStories ? null : (continuous && prior.empty_since) || today
  const dead = since && Date.parse(today) - Date.parse(since) >= 6 * dayMs
  return { url, checked_on: today, empty_since: since, retry_on: dead ? isoDay(Date.parse(today) + 7 * dayMs) : null }
}
