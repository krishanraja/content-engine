import type { VercelRequest, VercelResponse } from '@vercel/node'
import { guardEngine } from './_auth.js'
import { notifyKrishEmail } from './_alert.js'
import { ownerEmail } from './_ownerEmail.js'

// POST /api/alert-check, on the engine key: sends Krish ONE fixed test email through the alert path and says how it
// went (`via`: inbox, send or draft), so the route his alerts take can be proved without a real feedback recording.
// Krish asked for it, 2026-12-01 ("send a test?"), after the inbox fix (#1052). It sends only this fixed text, to
// him only, and is never on a schedule.
//
// Since Krish, 2026-12-01: "Yes I want everything in an upgraded design.", it is built by api/_ownerEmail.ts like every
// other email to him, so the test also proves the designed HTML arrives beside the plain text.

export const TEST_EMAIL = ownerEmail({
  subject: 'Ready: a test of where Content Engine emails land, no action',
  kicker: 'Content Engine · Test',
  lead: 'This shows where Content Engine\'s emails to you land and how they look; there is nothing to do.',
  sections: [{
    items: [
      { title: 'In your Inbox, unread, with this design', detail: 'Everything works: the email was filed in your Inbox and drawn as designed.' },
      { title: 'Only in Sent', detail: 'Google does not yet let Content Engine file into your Inbox for this account.' },
      { title: 'Plain text with no cards', detail: 'Your mail app showed the text version; the words are the same.' },
    ],
  }],
  footer: 'Nothing to do.',
})
export const TEST_SUBJECT = TEST_EMAIL.subject
export const TEST_BODY = TEST_EMAIL.body

export default async function handler(req: VercelRequest, res: VercelResponse) {
  if (guardEngine(req, res, ['POST'])) return
  const result = await notifyKrishEmail(TEST_EMAIL.subject, TEST_EMAIL.body, { sendOnly: true, html: TEST_EMAIL.html })
  return res.status(result.sent ? 200 : 503).json({ ok: result.sent, via: result.via, ...(result.error ? { error: result.error } : {}) })
}
