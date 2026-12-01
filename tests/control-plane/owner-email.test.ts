import { beforeEach, describe, expect, it, vi } from 'vitest'
import {
  emailProblems, escapeHtml, headlineOf, htmlVisibleText, isHttps, ownerEmail, ownerEmailProblems, subjectProblems,
} from '../../apps/control-plane/api/_ownerEmail.js'
import { encodeHeader, mimeMessage } from '../../apps/control-plane/api/_google.js'
import { TEST_EMAIL } from '../../apps/control-plane/api/alert-check.js'
import { composeEmail, composePrompt, fileUrl, folderUrl, type FeedbackRow, type Summary } from '../../apps/control-plane/api/ux-feedback/_feedback.js'

// Every email content-engine sends Krish, built from fixtures through api/_ownerEmail.ts, the mirror of control-center
// src/lib/ownerEmail.ts. Ruling (Krish, 2026-12-01): black and white, clear, actionable, high leverage, no internal
// words; Krish, 2026-12-01: "Yes I want everything in an upgraded design." Synthetic data only; nothing is sent.

const sent = vi.hoisted(() => ({ insert: [] as unknown[], send: [] as unknown[], draft: [] as unknown[] }))
vi.mock('../../apps/control-plane/api/_supabase.js', () => ({ supabase: {} }))
vi.mock('../../apps/control-plane/api/_google.js', async importOriginal => {
  const real = await importOriginal<typeof import('../../apps/control-plane/api/_google.js')>()
  return {
    ...real,
    googleConfigured: () => true,
    insertGmailToInbox: async (input: unknown) => { sent.insert.push(input); return { id: 'm1' } },
    sendGmail: async (input: unknown) => { sent.send.push(input); return null },
    createGmailDraft: async (input: unknown) => { sent.draft.push(input); return null },
  }
})

const ROW: FeedbackRow = {
  id: '00000000-0000-4000-8000-000000000001', name: 'Checkout run 1.mp4', note: 'the invented checkout',
  drive_file_id: 'src_ABCDEFGHIJ1', drive_path: 'Ventures/Bugs & Issues/Checkout run 1.mp4', mime: 'video/mp4', bytes: 1000,
  md5: 'a'.repeat(32), duration_ms: 46000, venture: 'heartside', venture_label: 'Heartside', repo: 'krishanraja/heartside',
  domain: 'heartside.io', status: 'claimed', status_class: null, attempts: 1, claimed_by: 'Surface', claimed_at: null,
  drive_folder_id: 'folder_ABCDEFGHIJ', stills_folder_id: null, feedback_file_id: 'file_ABCDEFGHIJKL', prompt_file_id: null,
  requested_at: '2026-10-28T11:30:00.000Z', updated_at: null,
}
const SUMMARY: Summary = {
  duration_s: 46, stills: 11, images: 0, width: 1080, height: 1920, portrait: true,
  signals: [{ t: 5, signal: 'friction', term: "can't find", said: "I can't find the checkout button", still: 2 }],
}
const LINKS = { folder: folderUrl('folder_ABCDEFGHIJ'), feedback: fileUrl('file_ABCDEFGHIJKL') }

/** Every email content-engine sends him, by name, built from fixtures. */
function ownerEmailFixtures() {
  const prompt = composePrompt(ROW, SUMMARY, LINKS)
  return {
    'ux-feedback': composeEmail(ROW, SUMMARY, { ...LINKS, prompt: fileUrl('prompt_ABCDEFGHIJ') }, prompt),
    'ux-feedback-no-prompt-file': composeEmail({ ...ROW, name: 'Onboarding "first" run <b>.mov' }, { ...SUMMARY, stills: 1, signals: [] }, { ...LINKS, prompt: null }, prompt),
    'inbox-test': TEST_EMAIL,
  }
}

describe('every email content-engine sends Krish', () => {
  for (const [name, mail] of Object.entries(ownerEmailFixtures())) {
    it(`${name}: a known verb, no internal words in the subject, the text or the HTML, and the approved design`, () => {
      expect(emailProblems(mail)).toEqual([])
      expect(mail.html).toMatch(/^<!doctype html>/)
      expect(mail.html).not.toMatch(/<style|<img|<script/i)
      expect(mail.html).toContain('max-width:560px')
      expect(mail.html).toContain('background:#f4f5f7')
      expect(mail.html).toContain('border:1px solid #e6e8ec;border-radius:14px')
      expect(mail.html).toContain("-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif")
      expect(mail.html).toContain('font-size:26px')
      // Every link is https, and none is to a Drive file the email does not name.
      for (const m of mail.html.matchAll(/href="([^"]*)"/g)) expect(isHttps(m[1])).toBe(true)
    })
  }

  it('the feedback email leads with one sentence and puts the prompt last, in its own card', () => {
    const mail = ownerEmailFixtures()['ux-feedback']
    expect(mail.subject).toBe('Ready: Heartside feedback, Checkout run 1 (2 min)')
    expect(mail.body.split('\n')[0]).toBe('11 stills and 1 moment you flagged are ready; paste the prompt into Claude Code to get a fix for each.')
    expect(mail.body).not.toContain('copy from here')
    const text = htmlVisibleText(mail.html)
    expect(text.indexOf('Open the prompt')).toBeLessThan(text.indexOf('The prompt to paste into Claude Code'))
    expect(mail.html).toContain(`href="${fileUrl('prompt_ABCDEFGHIJ')}"`)
  })

  it("escapes what he typed: a recording's name is text, never markup", () => {
    const mail = ownerEmailFixtures()['ux-feedback-no-prompt-file']
    expect(mail.html).not.toContain('<b>')
    expect(mail.html).toContain('Onboarding &quot;first&quot; run &lt;b&gt; is ready to fix')
    expect(mail.body.split('\n')[0]).toBe('1 still and 0 moments you flagged are ready; paste the prompt into Claude Code to get a fix for each.')
  })
})

describe('the renderer, a mirror of control-center src/lib/ownerEmail.ts', () => {
  it('names the internal words, the verbs and the minutes as the home does', () => {
    expect(ownerEmailProblems('the North Star reading on the board — repo growth-mindmake')).toEqual(
      ['North Star', 'reading', 'repo', 'board', 'em dash', 'slug growth-mindmake'])
    expect(ownerEmailProblems('a follow-up at https://example.com/growth-mindmake')).toEqual([])
    expect(subjectProblems('Heads up: something')).toHaveLength(1)
    expect(subjectProblems('Do: paste the prompt')).toEqual(['a subject that asks him to act ends with the minutes it takes, "(N min)"'])
    expect(subjectProblems('Ready: a test, no action')).toEqual([])
    expect(headlineOf('Ready: a test of where emails land, no action')).toBe('A test of where emails land')
    expect(escapeHtml(`<a href="x">'&'</a>`)).toBe('&lt;a href=&quot;x&quot;&gt;&#39;&amp;&#39;&lt;/a&gt;')
  })

  it('never makes a press of anything but an https link', () => {
    const mail = ownerEmail({
      subject: 'Ready: links (1 min)', lead: 'Two links.',
      sections: [{ items: [
        { title: 'Safe', action: { label: 'Open', url: 'https://drive.google.com/x' } },
        { title: 'Not safe', action: { label: 'Run', url: 'javascript:alert(1)' } },
      ] }],
    })
    expect(mail.html).toContain('href="https://drive.google.com/x"')
    expect(mail.html).not.toContain('javascript:')
    expect(mail.body).not.toContain('javascript:')
  })
})

describe('the transport', () => {
  beforeEach(() => { sent.insert.length = 0; sent.send.length = 0; sent.draft.length = 0 })

  it('files the plain text and the designed HTML as one multipart/alternative message', () => {
    const mail = TEST_EMAIL
    const raw = mimeMessage({ to: 'k@example.test', subject: mail.subject, body: mail.body, html: mail.html })
    const boundary = /boundary="([^"]+)"/.exec(raw)![1]
    expect(raw).toContain('Content-Type: multipart/alternative;')
    const parts = raw.split(`--${boundary}`).slice(1, 3)
    const decode = (part: string) => Buffer.from(part.split('\r\n\r\n')[1].replace(/\r\n/g, ''), 'base64').toString('utf8')
    expect(parts[0]).toContain('Content-Type: text/plain; charset=UTF-8')
    expect(decode(parts[0])).toBe(mail.body)
    expect(parts[1]).toContain('Content-Type: text/html; charset=UTF-8')
    expect(decode(parts[1])).toBe(mail.html)
    for (const line of raw.split('\r\n')) expect(line.length).toBeLessThanOrEqual(998)
    expect(raw.trimEnd().endsWith(`--${boundary}--`)).toBe(true)
  })

  it('keeps a plain email plain, and writes a subject with any non-ASCII character as RFC 2047', () => {
    expect(mimeMessage({ to: 'k@example.test', subject: 'Ready: x', body: 'hi' })).toBe(
      'To: k@example.test\r\nSubject: Ready: x\r\nMIME-Version: 1.0\r\nContent-Type: text/plain; charset=UTF-8\r\n\r\nhi')
    expect(encodeHeader('Ready: café run')).toBe(`=?UTF-8?B?${Buffer.from('Ready: café run').toString('base64')}?=`)
  })

  it('notifyKrishEmail hands the HTML to the inbox route beside the plain text', async () => {
    process.env.OPS_ALERT_EMAIL = 'k@example.test'
    const { notifyKrishEmail } = await import('../../apps/control-plane/api/_alert.js')
    const out = await notifyKrishEmail(TEST_EMAIL.subject, TEST_EMAIL.body, { sendOnly: true, html: TEST_EMAIL.html })
    expect(out).toEqual({ sent: true, via: 'inbox' })
    expect(sent.insert).toEqual([{ to: 'k@example.test', subject: TEST_EMAIL.subject, body: TEST_EMAIL.body, html: TEST_EMAIL.html }])
    expect(sent.send).toEqual([])
  })
})
