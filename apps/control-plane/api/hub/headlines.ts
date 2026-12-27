import type { VercelRequest, VercelResponse } from '@vercel/node'

// GET /api/hub/headlines: who the AI headlines are about, counted from the morning news search's own log.
//
// Public and read-only on purpose: a count and links to the publishers' own pages, only for the names and outlets in
// config/hub-headlines.json. A failed read is a 503, never an empty list, so the site keeps what it had.
export default async function handler(req: VercelRequest, res: VercelResponse) {
  res.setHeader('Access-Control-Allow-Origin', '*')
  res.setHeader('Cache-Control', 'no-store')
  if (req.method !== 'GET') {
    res.setHeader('Allow', 'GET')
    return res.status(405).json({ ok: false, error: 'method_not_allowed' })
  }
  try {
    const [{ readHeadlines }, { supabase }] = await Promise.all([import('../../lib/hub/headlines.js'), import('../_supabase.js')])
    const answer = await readHeadlines(supabase)
    res.setHeader('Cache-Control', 'public, max-age=300, s-maxage=1800, stale-while-revalidate=86400')
    return res.status(200).json({ ok: true, version: 1, ...answer })
  } catch {
    console.warn('hub headlines unavailable')
    return res.status(503).json({ ok: false, error: 'headlines_unavailable' })
  }
}
