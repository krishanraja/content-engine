import type { VercelRequest, VercelResponse } from '@vercel/node'

// GET /api/hub/tools: what AI tools cost a month, each price as its maker prints it.
//
// Public and read-only on purpose: every price is on its maker's own public page, only for the tools named in
// config/hub-tools.json. A failed read is a 503, never an empty list, so the site keeps what it had.
export default async function handler(req: VercelRequest, res: VercelResponse) {
  res.setHeader('Access-Control-Allow-Origin', '*')
  res.setHeader('Cache-Control', 'no-store')
  if (req.method !== 'GET') {
    res.setHeader('Allow', 'GET')
    return res.status(405).json({ ok: false, error: 'method_not_allowed' })
  }
  try {
    const [{ readTools }, { supabase }] = await Promise.all([import('../../lib/hub/tools.js'), import('../_supabase.js')])
    const answer = await readTools(supabase)
    res.setHeader('Cache-Control', 'public, max-age=300, s-maxage=1800, stale-while-revalidate=86400')
    return res.status(200).json({ ok: true, version: 1, tools: answer })
  } catch {
    console.warn('hub tools unavailable')
    return res.status(503).json({ ok: false, error: 'tools_unavailable' })
  }
}
