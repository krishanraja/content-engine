import type { VercelRequest, VercelResponse } from '@vercel/node'
import { guardEngine } from '../_auth.js'
import { DEFAULT_CONTROL_CENTER_URL } from '../_fleet.js'
import { planningCounts } from './_newsCounts.js'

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
        const data = await response.json() as { ai_trends?: unknown }
        const result = planningCounts(data?.ai_trends)
        if (result) return res.json({ ok: true, ai_trends: result })
      }
    } catch { /* no provider response in public logs */ }
  }
  return res.status(503).json({ ok: false, error: 'counts_unavailable' })
}
