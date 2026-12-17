// Read-only evidence for the Sunday room and Control Centre. No vote, approval or judge input.
import type { AudienceBlock, AudiencePiece } from './options.js'

export function articlePath(url: unknown) {
  if (typeof url !== 'string') return null
  try {
    const u = new URL(url)
    if (u.protocol !== 'https:' || !['home.makeyourmindup.ai', 'makeyourmindup.ai', 'www.makeyourmindup.ai'].includes(u.hostname)) return null
    return /^\/p\/[a-z0-9][a-z0-9-]*\/?$/.test(u.pathname) ? u.pathname.replace(/\/$/, '') : null
  } catch { return null }
}

type Row = Record<string, any>
const dayMs = 86400000
export function attachLandings(audience: AudienceBlock, publications: Row[], landings: Row[], coverage: Row[]) {
  const paths = new Map<string, string[]>()
  for (const p of publications) {
    const path = articlePath(p.published_url)
    if (path) paths.set(path, [...(paths.get(path) ?? []), String(p.id).toLowerCase()])
  }
  const days = new Set(coverage.map(r => r.metric_date))
  for (const [path, ids] of paths) {
    if (ids.length !== 1) continue
    const piece = audience.pieces.find(p => p.id === ids[0])
    if (!piece) continue
    const window = Array.from({ length: 7 }, (_, n) => new Date(Date.parse(piece.published_on) + n * dayMs).toISOString().slice(0, 10))
    if (!window.every(day => days.has(day))) continue
    // An absent URL can be a reporting gap. Never turn one into a zero.
    const byDay = new Map<string, number>()
    for (const r of landings) {
      if (!window.includes(r.metric_date) || String(r.dim_value).split(/[?#]/)[0]?.replace(/\/$/, '') !== path) continue
      if (!Number.isSafeInteger(r.sessions) || r.sessions < 0) continue
      byDay.set(r.metric_date, Math.max(byDay.get(r.metric_date) ?? 0, r.sessions))
    }
    if (byDay.size) piece.article_visits = [...byDay.values()].reduce((a, b) => a + b, 0)
  }
}

export function framing(text: string) {
  if (/\b(?:experiment\w*|real businesses|field trials?|researchers? (?:gave|tested)|randomi[sz]ed|controlled trial|tested|piloted|study found|\d[\d,]+ runs)\b/i.test(text)) return 'experiment'
  if (/\b(?:employees?|staff|workers?|managers?|hiring|bosses|workplace|jobs?|teams|workforce)\b/i.test(text) &&
      /\b(?:ranked|gamed|forced|required|quota|made|target|hiring|mandate\w*|fired|paid|pay|jobs?|productivity|surveillance|layoffs?|replaced?)\b/i.test(text)) return 'workplace'
  if (/\b(?:acqui\w+|merger|bought|agreed to buy|buyout|takeover|signed|launch\w*|released?|announc\w+|valuation|funding round|shares rose)\b/i.test(text)) return 'industry'
  return 'other'
}

const median = (xs: number[]) => {
  const a = xs.slice().sort((x, y) => x - y)
  return (a[Math.floor((a.length - 1) / 2)]! + a[Math.floor(a.length / 2)]!) / 2
}

export function storyFeedback(option: Row, series: string, audience: AudienceBlock) {
  const text = String(option.idea || option.title || option.pitch || '')
  const kind = framing(text)
  const pitch = String(option.pitch || option.thesis || '')
  const angle = /\b(?:why (?:would|is|are|has|did|do|does|can)|who (?:wins|pays|loses)|what (?:happens if|changes for|if)|if .{5,80}then|five whys|alternative scenarios?)\b[^.?!]{18,}/i.test(pitch)
  const eligible = kind !== 'industry' || angle
  const peers = audience.pieces.filter(p => p.series === series && p.id !== option.id)
  const tagged = peers.filter(p => p.sessions !== null && p.sessions >= 20 && p.sign_ups !== null && p.sign_ups >= 0 && p.sign_ups <= p.sessions)
  const pages = peers.filter(p => p.article_visits !== undefined)
  const comparable = tagged.filter(p => framing(p.idea ?? '') === kind).length
  const conversions = comparable >= 3 && tagged.length - comparable >= 3
  const pool = conversions ? tagged : pages
  const value = (p: AudiencePiece) => conversions ? 100 * p.sign_ups! / p.sessions! : p.article_visits!
  const same = pool.filter(p => framing(p.idea ?? '') === kind)
  const rest = pool.filter(p => framing(p.idea ?? '') !== kind)
  const enough = kind !== 'other' && same.length >= 3 && rest.length >= 3
  const a = enough ? median(same.map(value)) : null
  const b = enough ? median(rest.map(value)) : null
  // A modest, reversible sorting signal. No effect for a sparse or indistinguishable sample.
  const lift = a === null || b === null || Math.abs(a - b) < Math.max(1, b * 0.2) ? 0 : a > b ? 2 : -2
  const unit = conversions ? '% sign-up sessions' : ' article visits'
  const visits = pages.reduce((n, p) => n + p.article_visits!, 0)
  const tracked = peers.filter(p => p.sessions !== null && p.sessions > 0 && p.sign_ups !== null).length
  const context = pages.length ? pages.length + (pages.length === 1 ? ' piece' : ' pieces') + ' in this series drew ' + visits + (visits === 1 ? ' visit' : ' visits') + ' in the first week.' : 'No matched article visits yet.'
  const reason = a !== null && b !== null
    ? 'In the first week, the median for ' + same.length + ' similar stories was ' + Number(a.toFixed(1)) + unit + ' vs ' + Number(b.toFixed(1)) + ' across ' + rest.length + ' others in this series.'
    : context + (tracked ? ' ' + tracked + (tracked === 1 ? ' piece had tracked traffic.' : ' pieces had tracked traffic.') : ' Sign-ups unknown.') + ' Too early to change the order.'
  return { kind, eligible, angle, lift, reason, similar: same.length, comparison: rest.length, since: audience.since,
    basis: conversions ? 'sign_up_rate' : 'article_visits', ids: pool.map(p => p.id) }
}

export function feedbackIndex(rows: Row[], audience: AudienceBlock) {
  return Object.fromEntries(rows.filter(r => r.id).map(r => {
    const series = r.lane_slot || r.meta?.week_option?.series
    const { ids, ...summary } = storyFeedback({ ...r, pitch: r.meta?.week_option?.pitch }, series || '', audience)
    return [r.id, summary]
  }))
}
