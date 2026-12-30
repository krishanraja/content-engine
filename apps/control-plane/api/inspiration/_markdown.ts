import { openHints } from './_research.js'
import { BUCKET_IDS } from '../_curationMix.js'
import { normalizeUrl, sha256 } from '../_observation-shape.js'
import type { DriveFile } from './_scan.js'

// Only named files in the configured top-level folder. The H1 must independently match.
// Never send a failed digest to vision or silently settle part of a digest.
export function dropKind(f: DriveFile) {
  const name = (f.name || '').trim()
  if (!/\.md$/i.test(name) || f.mimeType === 'application/vnd.google-apps.folder') return null
  if (/^(?:\d{4}-\d\d-\d\d\s+)?Weekly MYMU inspiration\b/i.test(name)) return 'weekly'
  if (/^(?:\d{4}-\d\d-\d\d\s+)?Content seed\b/i.test(name)) return 'seed'
  return null
}

export type Item = {
  kind: 'weekly' | 'seed'; title: string; why: string; source: string; links: string[]
  series: string[]; buckets: string[]; published: string | null; constraints?: string
}

export function linksIn(line: string): string[] {
  const links = new Set<string>()
  for (const raw of line.match(/https?:\/\/[^\s<>"'|;]+/gi) || []) {
    let value = raw.replace(/[.,\]]+$/, '')
    if (value.endsWith(')') && !value.includes('(')) value = value.slice(0, -1)
    try {
      const u = new URL(value)
      if (u.username || u.password || /(^|\.)(drive|docs|mail)\.google\.com$/.test(u.hostname) ||
          [...u.searchParams.keys()].some(k => /token|signature|secret|password|^key$/i.test(k))) continue
      if (value.length <= 1200 && normalizeUrl(value)) links.add(u.href)
    } catch { /* not a source */ }
  }
  return [...links]
}

function sourceDay(line: string): string | null {
  const date = line.replace(/https?:\/\/\S+/gi, '').match(/\b(?:20\d\d-\d\d-\d\d|\d{1,2} (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* 20\d\d)\b/i)?.[0]
  if (!date) return null
  const at = Date.parse(date.includes('-') ? date : date + ' UTC')
  return Number.isFinite(at) ? new Date(at).toISOString().slice(0, 10) : null
}

const seriesOf = (value: string) => [...new Set((value.toLowerCase().match(/\b(?:follow[._ ]the[._ ]money|under[._ ]the[._ ]hood|mind[._ ]the[._ ]gap)\b/g) || []).map(s => s.replace(/[. ]/g, '_')))]
const bucketsOf = (value: string) => BUCKET_IDS.filter(b => value.toLowerCase().split(/[^a-z_]+/).includes(b))
function field(text: string, label: string) {
  const line = text.split('\n').map(s => s.replace(/\*\*/g, '').replace(/^\s*[-*]?\s*/, '')).find(s => s.toLowerCase().startsWith(label + ':'))
  return line?.slice(label.length + 1).trim() || ''
}

export function parseDrop(name: string, text: string): Item[] {
  const kind = dropKind({ id: '', name })
  const body = text.replace(/^\uFEFF/, '').replace(/\r\n?/g, '\n').trim()
  if (!kind || body.length > 128000 || body.includes('\0')) throw new Error('invalid_document')
  if (kind === 'seed') {
    const title = body.match(/^#\s+Content seed:\s*(.+)$/im)?.[1].trim()
    const source = field(body.split(/^## /m)[0], 'source')
    const constraints = body.split(/^##\s+Editorial constraints\s*$/im)[1]?.split(/^##\s|^---\s*$/m)[0].trim()
    if (!title || title.length > 400 || !source || !constraints || constraints.length > 4000) throw new Error('missing_or_oversized_seed_fields')
    const fit = body.split(/^##\s+Suggested fit\s*$/im)[1] || ''
    return [{ kind, title, source, links: linksIn(source), published: null, constraints,
      why: 'Read the original pitch and verify the findings before using it.\nEditorial constraints\n' + constraints,
      buckets: bucketsOf(field(fit, 'mix bucket')), series: seriesOf(field(fit, 'series')) }]
  }
  const declared = (s: string) => Number(s.match(/\((\d+)\s+items?\)/i)?.[1])
  const count = declared(name)
  if (!/^#\s+Weekly MYMU inspiration\b/i.test(body) || !count || count > 30 || declared(body.split('\n')[0]) !== count) throw new Error('digest_count_mismatch')
  const parts = body.split(/^##\s+(?=\d+[.)]\s)/m).slice(1)
  if (parts.length !== count) throw new Error('story_count_mismatch')
  return parts.map((part, i) => {
    const [heading, ...lines] = part.split(/^---\s*$|^Reserve\s*\(/im)[0].split('\n')
    const title = heading.replace(/^\d+[.)]\s+/, '').trim()
    const detail = lines.join('\n')
    const source = field(detail, 'primary source')
    const links = linksIn(source)
    const why = field(detail, 'why it fits')
    const series = seriesOf(field(detail, 'suggested series'))
    const buckets = bucketsOf(field(detail, 'mix bucket'))
    if (parseInt(heading) !== i + 1 || !title || title.length > 400 || !why || !links.length || !buckets.length || !series.length ||
        !field(detail, 'novelty') || source.length > 3000 || why.length > 3000) throw new Error('invalid_story_' + (i + 1))
    return { kind, title, why, source, links, buckets, series, published: sourceDay(source) }
  })
}

// Do not turn a pitch's supporting links into its identity. A text-only seed still has a stable key.
export const identity = (item: Item) => item.links[0] || 'content-seed:' + sha256(item.title.toLowerCase().replace(/\s+/g, ' '))
export const key = (url: string) => normalizeUrl(url) || url
export function seedInput(item: Item, id: string, run: string) {
  return { idea: item.title, thesis: item.why, source_url: identity(item), drive_file_id: id,
    source_ref: run, source_label: item.kind === 'seed' ? 'Content seed' : 'MYMU weekly',
    source_excerpt: item.source + '\nSuggested series: ' + item.series.join(', ') + '\nMix bucket: ' + item.buckets.join(', '),
    evidence_present: item.links, sweep_bucket: item.buckets[0], temporal_class: 'developing' }
}

// Sunday sees the source links and suggestions. Never copy the folder, file id or private pitch body.
export function dropHints(row: Record<string, any>) {
  if (row.source_type !== 'inspiration_sweep') return {}
  const label = row.meta?.source_label
  if (label === 'AI Observatory') {
    const match = /^observatory:([a-z]+):([1-9]\d*):([1-9]\d*)$/.exec(String(row.source_ref || ''))
    const held = { inspiration_origin: 'observatory', source_links: [] as string[], verify_primary: true }
    if (String(row.source_ref).startsWith('observatory:open:')) return { ...held, ...openHints(row) }
    if (!match || match[2] === match[3]) return held
    try {
      const sources = JSON.parse(row.source_snippet)
      if (!Array.isArray(sources) || sources.length !== 2) return held
      const urls = match.slice(2).map(id => new URL(sources.find(s => String(s.id) === id).url))
      if (urls.some(u => u.protocol !== 'https:' || u.username || u.password) ||
          urls[0]!.hostname === urls[1]!.hostname || !urls.some(u => u.href === row.source_url)) return held
      return { ...held, observatory_angle: match[1], source_links: urls.map(u => u.href) }
    } catch { return held }
  }
  if (label !== 'MYMU weekly' && label !== 'Content seed') {
    return { inspiration_origin: row.meta?.drive_file_id ? 'drive' : row.meta?.newsletter_key ? 'newsletter' : 'sweep' }
  }
  const excerpt = String(row.source_snippet || '')
  return { inspiration_origin: label === 'Content seed' ? 'content_seed' : 'mymu_weekly',
    suggested_series: seriesOf(field(excerpt, 'suggested series')), suggested_buckets: bucketsOf(field(excerpt, 'mix bucket')),
    source_links: linksIn(excerpt), verify_primary: true,
    ...(label === 'Content seed' ? { editorial_constraints: String(row.thesis || '').split('\nEditorial constraints\n')[1] || 'Read original before use.' } : {}) }
}
