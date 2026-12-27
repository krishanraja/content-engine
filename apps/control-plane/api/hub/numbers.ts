import type { VercelRequest, VercelResponse } from '@vercel/node'

// GET /api/hub/numbers: the measured numbers makeyourmindup.ai shows, each with its producer and its history.
//
// Public and read-only on purpose: every value is one its publisher already makes public, and only the series named in
// config/hub-numbers.json can be served. A failed read is a 503, never an empty list, so the site keeps what it had.
export default async function handler(req: VercelRequest, res: VercelResponse) {
  res.setHeader('Access-Control-Allow-Origin', '*')
  res.setHeader('Cache-Control', 'no-store')
  if (req.method !== 'GET') {
    res.setHeader('Allow', 'GET')
    return res.status(405).json({ ok: false, error: 'method_not_allowed' })
  }
  try {
    const [{ readNumbers }, { supabase }] = await Promise.all([import('../../lib/hub/numbers.js'), import('../_supabase.js')])
    const series = await readNumbers(supabase)
    res.setHeader('Cache-Control', 'public, max-age=300, s-maxage=1800, stale-while-revalidate=86400')
    return res.status(200).json({ ok: true, version: 1, series })
  } catch {
    console.warn('hub numbers unavailable')
    return res.status(503).json({ ok: false, error: 'numbers_unavailable' })
  }
}
