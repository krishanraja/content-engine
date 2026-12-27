import type { SupabaseClient } from '@supabase/supabase-js'
import config from '../../../../config/hub-numbers.json' with { type: 'json' }

// The measured numbers the public site shows: the one reader of the AI observatory's series for makeyourmindup.ai.
//
// The observatory reads each publisher's own series daily and stores every value with the time it was read; when a
// publisher revises a past value the new one is stored beside the old. A reader sees the newest reading of each date.
// config/hub-numbers.json names every series that may be public, and nothing outside it can be asked for. Nothing here
// writes, calls a model or sends.

export interface PublicSeries { key: string; producer: string; url: string; terms: string }
export interface NumberSeries extends PublicSeries {
  unit: string
  /** Oldest first: the date the value is for, and the value. */
  points: Array<[day: string, value: number]>
}
export const NUMBERS: { collector: string; series: readonly PublicSeries[] } = config

const PAGE = 1000, MAX_ROWS = 20_000
const DAY = /^\d{4}-\d{2}-\d{2}$/
type Row = Record<string, unknown>

/** The stored rows as the public answer: in the list's order, the newest reading of each date, and no series without a
 *  value. A row that is not a plain number for a whole population on a real date is left out, never guessed at. */
export function numbersOf(rows: readonly Row[], list: readonly PublicSeries[] = NUMBERS.series): NumberSeries[] {
  const read = new Map<string, Map<string, { at: string; value: number; unit: string }>>(list.map(s => [s.key, new Map()]))
  for (const r of rows) {
    const days = read.get(String(r.series_key)), day = String(r.observed_on ?? '').slice(0, 10), at = String(r.retrieved_at ?? '')
    const value = r.value === null || r.value === '' ? NaN : Number(r.value)
    const slice = r.dims && typeof r.dims === 'object' && Object.keys(r.dims).length > 0
    if (!days || slice || !DAY.test(day) || !Number.isFinite(value) || !Number.isFinite(Date.parse(at))) continue
    const held = days.get(day)
    if (!held || Date.parse(at) > Date.parse(held.at)) days.set(day, { at, value, unit: String(r.unit ?? '') })
  }
  return list.flatMap(s => {
    const days = [...read.get(s.key)!].sort(([a], [b]) => a.localeCompare(b))
    return days.length ? [{ key: s.key, producer: s.producer, url: s.url, terms: s.terms, unit: days.at(-1)![1].unit, points: days.map(([day, v]): [string, number] => [day, v.value]) }] : []
  })
}

/** Every public series, or a throw: a read that failed or stopped early is never served as a short answer. */
export async function readNumbers(db: SupabaseClient): Promise<NumberSeries[]> {
  const rows: Row[] = []
  for (let from = 0; ; from += PAGE) {
    if (from >= MAX_ROWS) throw new Error('numbers_truncated')
    const { data, error } = await db.from('trend_measurements').select('id,series_key,observed_on,retrieved_at,value,unit,dims')
      .eq('collector', NUMBERS.collector).in('series_key', NUMBERS.series.map(s => s.key))
      .order('id', { ascending: true }).range(from, from + PAGE - 1)
    if (error || !Array.isArray(data)) throw new Error('numbers_unavailable')
    rows.push(...data as Row[])
    if (data.length < PAGE) break
  }
  const out = numbersOf(rows)
  if (!out.length) throw new Error('numbers_unavailable')
  return out
}
