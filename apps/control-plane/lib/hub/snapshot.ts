import { z } from 'zod'
import { sectors, stocks, trendLanes, type Snapshot } from './types.js'

const number = z.number().nullable()
const index = z.object({ day_pct: number, month_pct: number, series: z.array(z.number()) })
const video = z.object({ id: z.string(), url: z.url(), posted_at: z.string().nullable() }).nullable()
const image = z.object({ kind: z.enum(['person','company','generated']).nullable(), url: z.url().nullable(),
  credit: z.string().optional(), file_page: z.url().optional(), brief: z.string().optional() }).refine(photo => {
    if (photo.kind === null) return photo.url === null
    if (photo.kind === 'generated') return !!(photo.url || photo.brief)
    return !!photo.credit?.trim() && !!photo.file_page?.startsWith('https://commons.wikimedia.org/wiki/File:') &&
      !!photo.url?.startsWith('https://upload.wikimedia.org/wikipedia/commons/')
  })
// A public comment quoted under a story (voices.ts); the shape makeyourmindup.ai reads (apps/cover/lib/hub.ts voices()).
const voice = z.object({ text: z.string().min(1).max(400), author: z.string().min(1).max(60), platform: z.literal('youtube'),
  likes: z.int().nonnegative().optional(), url: z.url().startsWith('https://') })
const voices = z.array(voice).min(2).max(5)
const sector = z.string().refine(s => sectors.some(row => row.key === s))
const trendKey = z.string().refine(t => trendLanes.some(row => row.key === t))
const trend = z.object({ key: trendKey, label: z.string().min(1), line: z.string(), moving: z.string().min(1).nullable(), why: z.string().min(1).nullable(),
  items: z.array(z.object({ id: z.string().min(1), trend: trendKey, date: z.iso.date(), source: z.string().min(1), url: z.url(),
    headline: z.string().min(1), dek: z.string().min(1), why: z.string().min(1), coverage: z.int().positive(),
    facts: z.array(z.object({ claim: z.string().min(1).max(300), quote: z.string().min(1).max(400) })).max(5).optional() })).max(3) })
  .refine(t => t.items.every(i => i.trend === t.key) && (t.moving === null) === (t.why === null) && (t.moving === null || t.items.length > 0))
const shape = z.object({
  ok: z.literal(true), version: z.literal(1), generated_at: z.iso.datetime(), edition_date: z.iso.date(),
  subsectors: z.array(z.object({ key: sector, label: z.string(), line: z.string(), story_count: z.int().nonnegative(), index })).length(6),
  items: z.array(z.object({ id: z.string().min(1), subsector: sector, date: z.iso.date(), source: z.string().min(1), url: z.url(),
    headline: z.string().min(1), dek: z.string().min(1), why: z.string().min(1),
    question: z.string().min(1).max(160).optional(), lenses: z.array(z.enum(['idea','angle','question'])).max(3).optional(),
    curation: z.number().min(0).max(10).optional(), companies: z.array(z.string()),
    tickers: z.array(z.string()), coverage: z.int().positive(), image, voices: voices.optional() })).min(3).max(12),
  ticker: z.object({ as_of: z.string().nullable(), index: index.extend({ name: z.literal('Creative 24') }),
    stocks: z.record(z.string(),z.object({ name: z.string(), subsector: sector, price: number, currency: z.string().nullable(),
      day_pct: number, month_pct: number, spark: z.array(z.number()), spark_dates: z.array(z.iso.date()).optional(),
      as_of: z.string().nullable(), missing: z.boolean() })) }),
  attention: z.array(z.object({ name: z.string(), wiki_title: z.string(), views_today: z.int().nonnegative(),
    avg_30d: z.number().nonnegative(), spiking: z.boolean(), as_of: z.iso.date() })),
  pieces: z.array(z.object({ piece_id: z.string(), title: z.string(), series: z.string().nullable(), published_at: z.string(),
    article_url: z.url().nullable(), video, short: video })).max(3),
  trends: z.array(trend).max(3).optional(),
  piece_questions: z.record(z.url(), z.string().min(2).max(200).endsWith('?')).optional(),
  piece_voices: z.record(z.url(), voices).optional(),
  week_cards: z.array(z.object({ subsector: sector, story_id: z.string().min(1), date: z.iso.date(), headline: z.string().min(1),
    change: z.string().min(1).max(260), you: z.string().min(8).max(260).startsWith('If you '), source: z.string().min(1), url: z.url(),
    money: z.number().nonnegative(), written_on: z.iso.date() })).max(6)
    .refine(cards => new Set(cards.map(c => c.subsector)).size === cards.length).optional(),
})
export function readSnapshot(payload: unknown): Snapshot | null {
  const result = shape.safeParse(payload)
  if (!result.success) return null
  const s = result.data
  if (new Set(s.items.map(item => item.id)).size !== s.items.length || sectors.some(({key}) =>
    s.subsectors.find(r => r.key === key)?.story_count !== s.items.filter(i => i.subsector === key).length) ||
    Object.keys(stocks).some(symbol => !Object.hasOwn(s.ticker.stocks, symbol)) ||
    new Set((s.trends || []).map(t => t.key)).size !== (s.trends || []).length) return null
  return s as Snapshot
}
