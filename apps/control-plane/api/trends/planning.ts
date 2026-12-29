import type { VercelRequest, VercelResponse } from '@vercel/node'
import { guardEngine } from '../_auth.js'
import { DEFAULT_CONTROL_CENTER_URL } from '../_fleet.js'
import { validNews } from './_newsCounts.js'

// Same public-engine counts when the planning host cannot reach Control Center.
// Fixed destination and caller. Never forward an arbitrary response or request.
export function planningCounts(block: any) {
  if (block?.scope !== 'counts' || block?.status !== 'ok' || !block.reading) return null
  const r = block.reading
  const code = (s: unknown) => typeof s === 'string' && /^[a-z0-9][a-z0-9_.:-]{0,119}$/.test(s) ? s : null
  const number = (n: unknown) => typeof n === 'number' && Number.isFinite(n) ? n : null
  const day = (s: unknown) => typeof s === 'string' && /^\d{4}-\d\d-\d\d$/.test(s) ? s : null
  if (!day(r.as_of) || ![r.domains, r.series, r.movers].every(Array.isArray)) return null
  return {
    status: 'ok', scope: 'counts', reading: {
      as_of: r.as_of,
      domains: r.domains.map((d: any) => ({ domain: code(d.domain), observations: number(d.observations), momentum: number(d.momentum) })),
      movers: r.movers.map((m: any) => ({ key: code(m.key), domain: code(m.domain), direction: ['up', 'down'].includes(m.direction) ? m.direction : null, momentum: number(m.momentum) })),
      series: r.series.map((s: any) => ({ series_key: code(s.series_key), points: number(s.points), last_observed_on: day(s.last_observed_on), momentum: number(s.momentum) })),
      calls_summary: Object.fromEntries(['open', 'due', 'resolved', 'not_checkable'].map(k => [k, number(r.calls_summary?.[k])])),
      ...(validNews(r.news) ? { news: r.news } : {}),
    },
  }
}

export default async function handler(req: VercelRequest, res: VercelResponse) {
  if (guardEngine(req, res, ['GET'])) return
  res.setHeader('Cache-Control', 'no-store')
  const token = process.env.ENGINE_OPERATOR_TOKEN
  if (token) {
    try {
      const response = await fetch(DEFAULT_CONTROL_CENTER_URL + '/api/trends/content-engine', {
        headers: { Authorization: 'Bearer ' + token }, redirect: 'error', signal: AbortSignal.timeout(10000),
      })
      if (response.ok) {
        const result = planningCounts((await response.json()).ai_trends)
        if (result) return res.json({ ok: true, ai_trends: result })
      }
    } catch { /* no provider response in public logs */ }
  }
  return res.status(503).json({ ok: false, error: 'counts_unavailable' })
}
