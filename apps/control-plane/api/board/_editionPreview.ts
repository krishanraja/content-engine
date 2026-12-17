import edition from '../../../../config/weekly-edition.json' with { type: 'json' }
import sources from '../../../../config/hub-sources.json' with { type: 'json' }
import { CURATION, classify, fill, moveTag, type Mix } from '../_curationMix.js'
import type { EditionSteer, HubWeek, HubItem } from './_edition.js'

// What Brain Food's news would carry this week, before the Friday run drafts it: the twin of scripts/edition/edition.py
// hub_candidates and fill_of, held to the same ids by tests/fixtures/edition/preview-twin.json (tests/edition_test.py and
// tests/control-plane/edition-preview.test.ts). Control Centre's Brain Food drawer reads it from the news route, so the
// week he sees and steers is the week the drafter is handed (Ruling, Krish, 2026-12-17: the control-center UI has a
// place to view and design Brain Food every week; Brain Food carries the big tech moves, steered by the same mix).
//
// It is a preview: the drafter still checks every item against its primary source and drops one that fails. Pure.

type Row = Record<string, unknown>
const DAYS = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun']
const HUB_FIELDS = ['id', 'subsector', 'date', 'source', 'url', 'headline', 'dek'] as const

export interface PreviewCandidate {
  id: string; topic: string; subsector: string; bucket: string | null; bucket_label: string | null; sectors: string[]
  headline: string; dek: string; why: string | null; report_source: string; report_url: string; date: string
  coverage: number; days: string[]
  move?: { company: string | null; kind: string | null; tier: number | null; primary: boolean }
  kept_by_krish?: true
}
export interface EditionPreview {
  news_window: { from: string; to: string }
  heads: Array<{ key: string; label: string }>
  candidates: PreviewCandidate[]
  left_out: Record<'outside_window' | 'off_mix' | 'no_subsector' | 'unreadable' | 'repeat' | 'krish', number>
  /** Every story he left out, with its headline, so he can put it back. */
  left_by_krish: Array<{ id: string; headline: string; topic: string }>
  fill: { ids: string[]; want: Record<string, number>; got: Record<string, number>; short: number; kept: string[]; slots: number; version: number }
  moves: { read: boolean; candidates: number; tier_1: string[] }
  mix: { version: number; shares: Record<string, number>; decided_by: string | null; decided_at: string | null }
  buckets: Array<{ id: string; label: string; share: number }>
}

/** The seven days to Friday 12:00 New York (news_window), as UTC instants. */
export function newsWindow(week: string): { from: Date; to: Date } {
  const w = edition.news_window
  const end = new Date(`${week}T00:00:00Z`)
  end.setUTCDate(end.getUTCDate() + DAYS.indexOf(w.ends.day))
  const [h, m] = w.ends.time.split(':').map(Number)
  const wall = Date.UTC(end.getUTCFullYear(), end.getUTCMonth(), end.getUTCDate(), h, m)
  // The zone's offset at that wall time: format the guess in the zone and correct by the difference, twice for DST edges.
  let utc = wall
  for (let i = 0; i < 2; i++) {
    const parts = Object.fromEntries(new Intl.DateTimeFormat('en-GB', { timeZone: w.ends.timezone, hourCycle: 'h23',
      year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' }).formatToParts(new Date(utc)).map(p => [p.type, p.value]))
    const seen = Date.UTC(+parts.year, +parts.month - 1, +parts.day, +parts.hour, +parts.minute)
    utc += wall - seen
  }
  return { from: new Date(utc - w.days * 86_400_000), to: new Date(utc) }
}

/** The topic heads in the hub's order (topic_heads): its rooms, its trend lanes and the big tech moves lane. */
export function headsOf(): Array<{ key: string; label: string }> {
  const th = edition.topic_heads as { list: string; key: string; label: string; leave_out: string[]; also: string | string[] }
  const cfg = sources as unknown as Record<string, unknown>
  const rows: Row[] = [...(cfg[th.list] as Row[])]
  for (const key of Array.isArray(th.also) ? th.also : [th.also]) {
    const more = cfg[key]
    if (Array.isArray(more)) rows.push(...(more as Row[]))
    else if (more && typeof more === 'object') rows.push(more as Row)
  }
  return rows.filter(r => !th.leave_out.includes(String(r[th.key]))).map(r => ({ key: String(r[th.key]), label: String(r[th.label]) }))
}

const storyKey = (url: string) => {
  try {
    const u = new URL(url.trim())
    return `${u.protocol.toLowerCase()}//${u.host.toLowerCase()}${u.pathname.replace(/\/+$/, '')}`
  } catch { return url.trim() }
}
const when = (text: string) => {
  const t = /^\d{4}-\d{2}-\d{2}$/.test(text) ? Date.parse(`${text}T00:00:00Z`) : Date.parse(text)
  return Number.isFinite(t) ? t : null
}
const coverageOf = (it: Row) => (Number.isInteger(it.coverage) && (it.coverage as number) >= 1 ? it.coverage as number : 1)
const labelOf = (bucket: string | null) => (bucket ? CURATION.buckets.find(b => b.id === bucket)?.label ?? null : null)

/** His steer as the edition reads it: an id on both lists is left out. */
export function steerSets(steer: Partial<EditionSteer> | null | undefined) {
  const cap = edition.news.steer.max_ids
  const ids = (v: unknown) => new Set((Array.isArray(v) ? v : []).slice(0, cap).filter((x): x is string => typeof x === 'string' && x.trim().length > 0))
  const leave = ids(steer?.leave_out)
  const keep = new Set([...ids(steer?.keep)].filter(id => !leave.has(id)))
  return { keep, leave }
}

export function editionPreview(week: string, answer: Pick<HubWeek, 'days' | 'radar' | 'radar_read'>, mix: Pick<Mix, 'version' | 'shares' | 'sectors'> & Partial<Mix>,
  steer?: Partial<EditionSteer> | null): EditionPreview {
  const { from, to } = newsWindow(week)
  const allHeads = headsOf()
  const heads = new Map(allHeads.map(h => [h.key, h.label]))
  const order = [...heads.keys()]
  const radarKey = (sources as unknown as { radar_lane: { key: string } }).radar_lane.key
  const subsectorSector = new Map((sources.subsectors as Row[]).map(r => [String(r.key), typeof r.sector === 'string' ? r.sector : null]))
  const left_out = { outside_window: 0, off_mix: 0, no_subsector: 0, unreadable: 0, repeat: 0, krish: 0 }
  const left_by_krish: EditionPreview['left_by_krish'] = []
  const { keep, leave } = steerSets(steer)
  const byKey = new Map<string, PreviewCandidate>()
  const leftKeys = new Set<string>()
  const radarDays = new Map<string, Row[]>()
  for (const it of answer.radar ?? []) {
    if (it && typeof it.date === 'string') {
      const d = it.date.slice(0, 10)
      radarDays.set(d, [...(radarDays.get(d) ?? []), { ...it, subsector: radarKey }])
    }
  }
  const lists: Array<[string, Row[], number]> = [...(answer.days ?? [])].filter(d => d && typeof d.edition_date === 'string')
    .sort((a, b) => a.edition_date.localeCompare(b.edition_date)).map(d => [d.edition_date, (d.items ?? []) as unknown as Row[], Number.isInteger(d.skipped) && d.skipped >= 0 ? d.skipped : 0])
  for (const [d, items] of [...radarDays.entries()].sort((a, b) => a[0].localeCompare(b[0]))) lists.push([d, items, 0])
  for (const [day, items, skipped] of lists) {
    left_out.unreadable += skipped
    for (const it of items) {
      if (!it || HUB_FIELDS.some(k => typeof it[k] !== 'string' || !(it[k] as string).trim()) || !String(it.url).startsWith('https://')) { left_out.unreadable++; continue }
      const key = storyKey(String(it.url))
      if (leftKeys.has(key)) { left_out.krish++; continue }
      const seen = byKey.get(key) ?? [...byKey.values()].find(c => c.id === it.id)
      if (seen) {
        left_out.repeat++
        seen.coverage = Math.max(seen.coverage, coverageOf(it))
        if (!seen.days.includes(day)) seen.days.push(day)
        continue
      }
      const subsector = String(it.subsector)
      if (!heads.has(subsector)) { left_out.no_subsector++; continue }
      const at = when(String(it.date))
      if (at === null || at < from.getTime() || at > to.getTime()) { left_out.outside_window++; continue }
      const id = String(it.id)
      if (leave.has(id)) { left_out.krish++; leftKeys.add(key); left_by_krish.push({ id, headline: String(it.headline), topic: heads.get(subsector)! }); continue }
      const isMove = subsector === radarKey && [1, 2, 3].includes(Number(it.tier))
      const tag = isMove ? moveTag({ kind: it.kind as string, title: String(it.headline), body: String(it.dek) })
        : classify({ title: String(it.headline), body: String(it.dek) })
      const sectors = [...tag.sectors]
      const own = isMove ? null : subsectorSector.get(subsector)
      if (own && CURATION.sectors.some(s => s.id === own) && !sectors.includes(own)) sectors.push(own)
      const kept = keep.has(id)
      if (tag.bucket && !((mix.shares[tag.bucket] ?? 0) > 0) && !kept) { left_out.off_mix++; continue }
      const row: PreviewCandidate = { id, topic: heads.get(subsector)!, subsector, bucket: tag.bucket, bucket_label: labelOf(tag.bucket), sectors,
        headline: String(it.headline), dek: String(it.dek), why: typeof it.why === 'string' && it.why.trim() ? it.why : null,
        report_source: String(it.source), report_url: String(it.url), date: String(it.date), coverage: coverageOf(it), days: [day] }
      if (isMove) row.move = { company: (it.company as string) ?? null, kind: (it.kind as string) ?? null, tier: Number(it.tier), primary: it.primary === true }
      if (kept) row.kept_by_krish = true
      byKey.set(key, row)
    }
  }
  const candidates = [...byKey.values()].sort((a, b) => order.indexOf(a.subsector) - order.indexOf(b.subsector) || b.coverage - a.coverage
    || b.days.length - a.days.length || a.date.localeCompare(b.date))
  const slots = edition.news.max_items
  const boost = edition.news.radar.tier_boost as Record<string, number>
  const kept = candidates.filter(c => c.kept_by_krish).map(c => c.id).slice(0, slots)
  const rows = candidates.filter(c => !kept.includes(c.id)).map(c => ({ id: c.id, bucket: c.bucket, sectors: c.sectors,
    score: c.coverage + c.days.length / 10 + (c.move?.tier ? boost[String(c.move.tier)] ?? 0 : 0) }))
  const got = fill(rows, mix.shares, slots - kept.length, mix.sectors ?? [])
  return {
    news_window: { from: from.toISOString(), to: to.toISOString() }, heads: allHeads, candidates, left_out, left_by_krish,
    fill: { ...got, ids: [...kept, ...got.ids], kept, slots, version: mix.version ?? 0 },
    moves: { read: answer.radar_read !== false && Array.isArray(answer.radar), candidates: candidates.filter(c => c.move).length,
      tier_1: candidates.filter(c => c.move?.tier === 1).map(c => c.id) },
    mix: { version: mix.version ?? 0, shares: { ...mix.shares }, decided_by: mix.decided_by ?? null, decided_at: mix.decided_at ?? null },
    buckets: CURATION.buckets.map(b => ({ id: b.id, label: b.label, share: mix.shares[b.id] ?? 0 })),
  }
}

export type { HubItem }
