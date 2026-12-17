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

// Matches _weekSchedule.ts and the publication counter. A shared bio, an
// ambiguous short id, a missing heartbeat or an overflow cannot identify a post.
const doors = { yt: 'youtube', fb: 'facebook', sn: 'substack-notes', li: 'linkedin' } as const
export interface ChannelEvidence {
  channel: string
  clicks: number
  accepted: number
}
export interface ReturnEvidence {
  post: string
  arrivals: number
  visits: number
}
export function postKey(content: string, id: string): string | null {
  const tag = content.toLowerCase()
  const raw = tag.startsWith('piece-') ? tag.slice(6) : tag
  if (!raw.startsWith(id + '-') || !/^[a-z0-9][a-z0-9_-]{0,63}$/.test(tag)) return null
  const suffix = raw.slice(id.length + 1)
  return /^[a-z0-9][a-z0-9_-]*$/.test(suffix) ? suffix : null
}

export function attachChannels(block: AudienceBlock, publications: Row[], counts: Row[], returns: Row[]) {
  const beats = new Set(counts.filter(r => r.event === 'beat' && r.n > 0).map(r => r.day))
  const overflow = new Set(counts.filter(r => r.src === 'overflow').map(r => r.day))
  const keys = new Map<string, string[]>()
  for (const p of publications) {
    const piece = block.pieces.find(q => q.id === p.id.toLowerCase())
    if (piece) {
      const live = ['substack','youtube','shorts','reels','tiktok','spotify','linkedin','facebook','substack-notes','feature_youtube','feature_spotify']
        .filter(k => /^https:\/\/[^\s/]+\//.test(String(p.channels?.[k]?.url || '')))
      if (articlePath(p.published_url) && !live.includes('substack')) live.unshift('substack')
      if (live.length) piece.distributed_on = live
    }
    const date = p.scheduled_for || String(p.published_at).slice(0, 10)
    if (!/^\d{4}-\d\d-\d\d$/.test(date) || !Number.isFinite(Date.parse(date))) continue
    const day = ['sun','mon','tue','wed','thu','fri','sat'][new Date(date).getUTCDay()]
    const src = day + '-' + date.slice(5, 7) + date.slice(8) + '-' + p.id.slice(0, 8).toLowerCase()
    keys.set(src, [...(keys.get(src) ?? []), p.id.toLowerCase()])
  }
  for (const piece of block.pieces) {
    const days = Array.from({ length: 7 }, (_, i) => new Date(Date.parse(piece.published_on) + i * dayMs).toISOString().slice(0, 10))
    if (days.every(d => beats.has(d) && !overflow.has(d))) {
      const channels = new Map<string, ChannelEvidence>()
      for (const r of counts) {
        const ids = keys.get(r.src)
        if (ids?.length !== 1 || ids[0] !== piece.id || !days.includes(r.day) || !Number.isSafeInteger(r.n) || r.n < 0) continue
        if (!Object.hasOwn(doors, r.from_door)) continue
        const channel = doors[r.from_door as keyof typeof doors]
        const c = channels.get(channel) ?? { channel, clicks: 0, accepted: 0 }
        if (r.event === 'go:subscribe') c.clicks += r.n
        if (r.event === 'signup') c.accepted += r.n
        channels.set(channel, c)
      }
      const observed = [...channels.values()].filter(c => c.clicks > 0 && c.accepted <= c.clicks)
      if (observed.length) piece.channels = observed.sort((a,b) => b.clicks - a.clicks || a.channel.localeCompare(b.channel))
    }
    // Do not rank the early arrivals of an edition before the final cohort has had the same opportunity.
    const byPost = new Map<string, ReturnEvidence>()
    for (const row of returns) {
      const post = postKey(String(row.dim_value), piece.id)
      if (!post || Date.parse(String(row.captured_at).slice(0,10)) < Date.parse(piece.published_on) + 14 * dayMs ||
          !Number.isFinite(Date.parse(row.captured_at)) || !days.includes(row.metric_date) || !Number.isSafeInteger(row.users) || row.users <= 0 ||
          !Number.isSafeInteger(row.sessions) || row.sessions < 0) continue
      const cell = byPost.get(post) ?? { post, arrivals: 0, visits: 0 }
      cell.arrivals += row.users
      cell.visits += row.sessions
      byPost.set(post, cell)
    }
    if (byPost.size) piece.returns = [...byPost.values()]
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
  const clicks = (p: AudiencePiece) => p.channels?.reduce((n,c) => n+c.clicks,0) ?? 0
  const accepted = (p: AudiencePiece) => p.channels?.reduce((n,c) => n+c.accepted,0) ?? 0
  const arrivals = (p: AudiencePiece) => p.returns?.reduce((n,c) => n+c.arrivals,0) ?? 0
  const later = (p: AudiencePiece) => p.returns?.reduce((n,c) => n+c.visits,0) ?? 0
  const comparable = (ps: AudiencePiece[]) => {
    const similar = ps.filter(p => framing(p.idea ?? '') === kind).length
    return kind !== 'other' && similar >= 3 && ps.length - similar >= 3
  }
  // Never sum cover and GA4 conversions: one person can appear in both systems.
  const cohorts = peers.filter(p => arrivals(p) >= 20)
  const counted = peers.filter(p => clicks(p) >= 20)
  const basis = comparable(cohorts) ? 'return_visits' : comparable(counted) ? 'cover_signups'
    : comparable(tagged) ? 'sign_up_rate' : 'article_visits'
  const pool = basis === 'return_visits' ? cohorts : basis === 'cover_signups' ? counted : basis === 'sign_up_rate' ? tagged : pages
  const value = (p: AudiencePiece) => basis === 'return_visits' ? 100 * later(p) / arrivals(p)
    : basis === 'cover_signups' ? 100 * accepted(p) / clicks(p)
      : basis === 'sign_up_rate' ? 100 * p.sign_ups! / p.sessions! : p.article_visits!
  const same = pool.filter(p => framing(p.idea ?? '') === kind)
  const rest = pool.filter(p => framing(p.idea ?? '') !== kind)
  const enough = kind !== 'other' && same.length >= 3 && rest.length >= 3
  const a = enough ? median(same.map(value)) : null
  const b = enough ? median(rest.map(value)) : null
  // A modest, reversible sorting signal. No effect for a sparse or indistinguishable sample.
  const lift = a === null || b === null || Math.abs(a - b) < Math.max(1, b * 0.2) ? 0 : a > b ? 2 : -2
  const unit = { return_visits: ' return visits per 100 new readers', cover_signups: ' sign-ups per 100 clicks',
    sign_up_rate: '% sign-up sessions', article_visits: ' article visits' }[basis]
  const visits = pages.reduce((n, p) => n + p.article_visits!, 0)
  const tracked = peers.filter(p => p.sessions !== null && p.sessions > 0 && p.sign_ups !== null).length
  const context = pages.length ? pages.length + (pages.length === 1 ? ' piece' : ' pieces') + ' in this series drew ' + visits + (visits === 1 ? ' visit' : ' visits') + ' in the first week.' : 'No matched article visits yet.'
  const byChannel = new Map<string, ChannelEvidence>()
  for (const c of peers.flatMap(p => p.channels ?? [])) {
    const entry = byChannel.get(c.channel) ?? { channel: c.channel, clicks: 0, accepted: 0 }
    entry.clicks += c.clicks
    entry.accepted += c.accepted
    byChannel.set(c.channel, entry)
  }
  const channels = [...byChannel.values()].sort((a,b) => b.clicks-a.clicks || a.channel.localeCompare(b.channel))
  const top = channels[0]
  const names: Record<string,string> = { youtube:'YouTube', 'substack-notes':'Substack Notes', facebook:'Facebook', linkedin:'LinkedIn' }
  const channel = top ? (names[top.channel] ?? 'Cover') + ' had ' + top.clicks + (top.clicks === 1 ? ' click and ' : ' clicks and ') +
    top.accepted + (top.accepted === 1 ? ' accepted sign-up.' : ' accepted sign-ups.') : ''
  const newReaders = peers.reduce((n,p) => n + arrivals(p),0)
  const returnVisits = peers.reduce((n,p) => n + later(p),0)
  const repeat = newReaders ? returnVisits + (returnVisits === 1 ? ' return visit from ' : ' return visits from ') + newReaders +
    (newReaders === 1 ? ' new reader.' : ' new readers.') : ''
  const summary = a !== null && b !== null
    ? 'In the first week, the median for ' + same.length + ' similar stories was ' + Number(a.toFixed(1)) + unit + ' vs ' + Number(b.toFixed(1)) + ' across ' + rest.length + ' others in this series.'
    : context + (top ? '' : tracked ? ' ' + tracked + (tracked === 1 ? ' piece had tracked traffic.' : ' pieces had tracked traffic.') : ' Sign-ups unknown.') + ' Too early to change the order.'
  const reason = [repeat,channel].reduce((line, extra) => extra && line.length + extra.length < 230 ? line + ' ' + extra : line, summary)
  return { kind, eligible, angle, lift, reason, channels, newReaders: newReaders || null, returnVisits: newReaders ? returnVisits : null, similar: same.length, comparison: rest.length, since: audience.since,
    basis, ids: pool.map(p => p.id) }
}

export function feedbackIndex(rows: Row[], audience: AudienceBlock) {
  return Object.fromEntries(rows.filter(r => r.id).map(r => {
    const series = r.lane_slot || r.meta?.week_option?.series
    const { ids, ...summary } = storyFeedback({ ...r, pitch: r.meta?.week_option?.pitch }, series || '', audience)
    return [r.id, summary]
  }))
}
