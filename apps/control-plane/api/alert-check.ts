import type { VercelRequest, VercelResponse } from '@vercel/node'
import { guardEngine } from './_auth.js'
import { notifyKrishEmail } from './_alert.js'

// POST /api/alert-check, on the engine key: sends Krish ONE fixed test email through the alert path and says how it
// went (`via`: inbox, send or draft), so the route his alerts take can be proved without a real feedback recording.
// Krish asked for it, 2026-12-01 ("send a test?"), after the inbox fix (#1052). It sends only this fixed text, to
// him only, and is never on a schedule.

export const TEST_SUBJECT = 'Ready: content-engine inbox test (no action)'
export const TEST_BODY = [
  'This is a test of where content-engine\'s emails to you land.',
  '',
  'If you are reading this in your Inbox, unread, the fix worked. If it is only in Sent, the inbox route is not allowed for this Google account yet.',
  '',
  'Nothing to do.',
].join('\n')

export default async function handler(req: VercelRequest, res: VercelResponse) {
  if (guardEngine(req, res, ['POST'])) return
  const result = await notifyKrishEmail(TEST_SUBJECT, TEST_BODY, { sendOnly: true })
  return res.status(result.sent ? 200 : 503).json({ ok: result.sent, via: result.via, ...(result.error ? { error: result.error } : {}) })
}
