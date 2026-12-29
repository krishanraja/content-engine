import type { VercelRequest, VercelResponse } from '@vercel/node'
import { guardEngine, operatorBearerAllowed } from '../_auth.js'
import { loadConfig } from '../_content.js'
import { driveListFolder } from '../_google.js'
import { DEFAULT_LOOKBACK_DAYS } from './_scan.js'
import { processDrops } from './_drops.js'

// Only named Markdown in the configured folder. Never return filenames, URLs, pitches or credentials.
// Manual recovery is deliberately narrower than a generic replay. It cannot start a paid read.
export default async function handler(req: VercelRequest, res: VercelResponse) {
  if (guardEngine(req, res, ['GET', 'POST'])) return
  res.setHeader('Cache-Control', 'private, no-store')
  const write = req.method === 'POST'
  if (write && (!operatorBearerAllowed(req) || req.body?.action !== 'import_pending')) {
    return res.status(403).json({ ok: false, error: 'operator_import_only' })
  }
  const cfg = await loadConfig(['cleo_inspiration_folder_id', 'cleo_inspiration_drive_lookback_days'])
  const folder = String(cfg.cleo_inspiration_folder_id || '').trim()
  if (!folder) return res.status(503).json({ ok: false, error: 'no_folder' })
  const listing = await driveListFolder(folder, Number(cfg.cleo_inspiration_drive_lookback_days) || DEFAULT_LOOKBACK_DAYS)
  if (!listing.ok) return res.status(502).json({ ok: false, error: 'drive_list_failed' })
  try {
    const files = await processDrops(listing.files, new Date(), write)
    return res.status(200).json({ ok: !files.some(f => f.status === 'failed'), files })
  } catch {
    return res.status(503).json({ ok: false, error: 'drop_scan_unavailable' })
  }
}
