// The one format for every email to Krish, in content-engine.
//
// The design's home is control-center src/lib/ownerEmail.ts (merged in its PR #1050). This repository cannot import
// control-center, so this file mirrors it: the same structure, the same words checker and the same markup, line for
// line, so a diff against the home shows only what is left out (the venture labels, the decision-block parser and the
// day labels, which nothing here uses), the default kicker, "Content Engine", and one wrap rule on a line (sectionHtml)
// so a long link cannot widen the page on a phone. A change to the design is made there first and copied here.
//
// Ruling (Krish, 2026-12-01): every email to Krish is black and white, clear, actionable and high leverage: at most 3
// decisions, each a plain yes/no with a recommendation, answered in one tap; internal words are banned.
// Krish, 2026-12-01: "Yes I want everything in an upgraded design." So every email content-engine sends him (the UX
// feedback email, the inbox test) is built here, and tests/control-plane/owner-email.test.ts builds each one from
// fixtures and fails on a banned word, a subject without a known verb, or an HTML part that is not the design.
//
// Pure: no reads, no sends. The senders go out through notifyKrishEmail (api/_alert.ts), which files the HTML beside
// the plain text as multipart/alternative (api/_google.ts mimeMessage).

/** The verbs a subject starts with. "Decide today:" is the same-day decision email. */
export const OWNER_EMAIL_VERBS = ['Decide', 'Do', 'Money', 'Ready'] as const
export type OwnerEmailVerb = typeof OWNER_EMAIL_VERBS[number]

/** The most decisions one email asks of him. */
export const OWNER_EMAIL_MAX_DECISIONS = 3

/** A press in the email: a button in the HTML, `label: url` in the plain text. Only an https url is ever shown. */
export interface OwnerEmailAction {
  label: string
  url: string
}

/** One thing in a card: a bold title, a grey detail, and at most one press. */
export interface OwnerEmailItem {
  title: string
  detail?: string
  action?: OwnerEmailAction
}

/** A small table: its column heads, its rows, and an optional bold total row. */
export interface OwnerEmailTable {
  columns: string[]
  rows: string[][]
  total?: string[]
}

/** One yes/no decision, drawn as its own card. */
export interface OwnerEmailDecision {
  /** "1 of 3 · Mindmake". */
  kicker: string
  /** The plain yes/no question. */
  ask: string
  recommend: 'yes' | 'no'
  /** Why it matters, what it takes, what happens if he skips it. */
  rows: Array<{ label: string; text: string }>
  /** The two presses; the primary one is filled. */
  buttons: Array<{ label: string; url: string; primary: boolean }>
}

/**
 * A section of the body: an optional heading and what it holds. `lines` is the
 * older plain form (a line starting "- " is a list item); `items`, `table` and
 * `decisions` are the structured kinds the HTML draws as cards.
 */
export interface OwnerEmailSection {
  heading?: string
  lines?: string[]
  items?: OwnerEmailItem[]
  table?: OwnerEmailTable
  decisions?: OwnerEmailDecision[]
}

/** The line under the cards, with an optional link. */
export interface OwnerEmailFooter {
  text: string
  link?: OwnerEmailAction
}

export interface OwnerEmailInput {
  /** `Decide: 2 calls this week (2 min)`: a verb, what, and the minutes it takes when he must act. */
  subject: string
  /** The small grey line on top of the HTML: "Heartside · UX feedback". Defaults to "Content Engine". */
  kicker?: string
  /** The big line of the HTML. Defaults to the subject without its verb and minutes (headlineOf). */
  headline?: string
  /** One sentence: what needs him. */
  lead: string
  sections: OwnerEmailSection[]
  footer?: string | OwnerEmailFooter | null
}

/** One email to him: the subject, the plain text and the designed HTML, from one structure. */
export interface OwnerEmailOut {
  subject: string
  body: string
  html: string
}

/**
 * The internal words banned from any email to him, each a pattern matched as
 * a word, case-insensitively (the slug pattern alone is lowercase only, since a
 * slug is lowercase). Product and service names (Higgsfield, ElevenLabs,
 * GitHub, Control Centre) are fine.
 */
export const OWNER_EMAIL_BANNED: ReadonlyArray<{ word: string; re: RegExp }> = [
  { word: 'U1 to U5', re: /\bU[1-5]\b/gi },
  { word: 'ladder', re: /\bladders?\b/gi },
  { word: 'North Star', re: /\bnorth\s+star\b/gi },
  { word: 'reading', re: /\breadings?\b/gi },
  { word: 'play', re: /\b(?:recovery\s+)?plays?\b/gi },
  { word: 'memo', re: /\bmemos?\b/gi },
  { word: 'repository', re: /\brepos?\b|\brepositor(?:y|ies)\b/gi },
  { word: 'proposal', re: /\bproposals?\b/gi },
  { word: 'wall', re: /\bwalls?\b/gi },
  { word: 'directive', re: /\bdirectives?\b/gi },
  { word: 'revenue desk', re: /\brevenue\s+desk\b/gi },
  { word: 'blind', re: /\bblind\b/gi },
  { word: 'board', re: /\bboards?\b/gi },
  { word: 'week number', re: /\bW\d{1,2}\b/gi },
  { word: 'em dash', re: /—/g },
]

/** Plain English words that happen to carry a hyphen, so they are never read as a slug. */
const PLAIN_HYPHENATED = new Set([
  'follow-up', 'follow-ups', 'sign-up', 'sign-ups', 'top-up', 'top-ups', 'auto-reload', 'auto-reloads', 'one-tap',
  'one-off', 'check-in', 'check-ins', 'e-mail', 'set-up', 'pay-as-you-go', 'co-founder', 'long-form', 'short-form',
  'up-to-date', 'well-known', 'day-to-day', 'year-end', 'half-hour', 'two-minute', 'five-minute', 'ten-minute',
])

/** A lowercase hyphenated token, the shape of an engine id or a unit key (`growth-mindmake`, `personal-lorimer-pc-backup`). */
const SLUG = /(?<![\w./-])[a-z][a-z0-9]*(?:-[a-z0-9]+)+(?![\w/-])/g
/** A link is the press itself, never words he reads, so its slug-shaped item key is not a problem. */
const URL = /https?:\/\/\S+/g

/** Every banned word in a text, once each, in the order the list names them; then any slug. Pure. */
export function ownerEmailProblems(text: string): string[] {
  const plain = text.replace(URL, ' ')
  const hits: string[] = []
  for (const b of OWNER_EMAIL_BANNED) {
    for (const m of plain.matchAll(b.re)) {
      const said = b.word === 'em dash' ? 'em dash' : m[0]
      if (!hits.includes(said)) hits.push(said)
    }
  }
  for (const m of plain.matchAll(SLUG)) {
    if (PLAIN_HYPHENATED.has(m[0])) continue
    const said = `slug ${m[0]}`
    if (!hits.includes(said)) hits.push(said)
  }
  return hits
}

const SUBJECT_VERB = /^(Decide|Do|Money|Ready)(?: today)?: \S/
const MINUTES = /\(\d+ min\)$/

/** What is wrong with a subject: no known verb, or no minutes when he must act. Pure. */
export function subjectProblems(subject: string): string[] {
  const out: string[] = []
  const m = SUBJECT_VERB.exec(subject)
  if (!m) { out.push(`the subject starts with none of ${OWNER_EMAIL_VERBS.map(v => `${v}:`).join(', ')}`); return out }
  const verb = m[1] as OwnerEmailVerb
  if ((verb === 'Decide' || verb === 'Do') && !MINUTES.test(subject)) out.push('a subject that asks him to act ends with the minutes it takes, "(N min)"')
  if (verb === 'Money' && !MINUTES.test(subject) && !/(?:, no action|nothing to do this week)$/.test(subject)) out.push('a money subject ends with "(N min)" or says there is no action')
  return out
}

/** Every problem with a whole email: its subject, and the banned words in subject, body and the HTML's visible text. Pure. */
export function emailProblems(mail: { subject: string; body: string; html?: string }): string[] {
  const out = [...subjectProblems(mail.subject), ...ownerEmailProblems(`${mail.subject}\n${mail.body}`)]
  if (mail.html) for (const p of ownerEmailProblems(htmlVisibleText(mail.html))) if (!out.includes(p)) out.push(p)
  return out
}

/** The big line of the HTML from a subject: its verb, its minutes and "no action" taken off. Pure. */
export function headlineOf(subject: string): string {
  const h = subject.trim()
    .replace(/^(?:Decide|Do|Money|Ready)(?: today)?:\s*/, '')
    .replace(/\s*\(\d+ min\)$/, '')
    .replace(/,\s*no action$/, '')
  return h ? h[0].toUpperCase() + h.slice(1) : subject.trim()
}

/** Only an https url is ever a link or a press. Pure. */
export const isHttps = (url: string | null | undefined): url is string => typeof url === 'string' && /^https:\/\/[^\s"'<>]+$/.test(url.trim())

/** A table row as a plain line: "- Name: this week $14.50, usual $4.31". Pure. */
function tableLine(columns: readonly string[], row: readonly string[]): string {
  const rest = row.slice(1).map((cell, i) => {
    if (!cell) return ''
    const head = (columns[i + 1] ?? '').trim()
    return head ? `${head[0].toLowerCase()}${head.slice(1)} ${cell}` : cell
  }).filter(Boolean)
  return `${row[0] ?? ''}${rest.length ? `: ${rest.join(', ')}` : ''}`
}

/** The plain text of one section, or '' when it holds nothing. Pure. */
function sectionText(s: OwnerEmailSection): string {
  const out: string[] = []
  for (const l of s.lines ?? []) { const t = l.trimEnd(); if (t.trim()) out.push(t) }
  for (const it of s.items ?? []) {
    out.push(`- ${it.title.trim()}`)
    if (it.detail?.trim()) out.push(`  ${it.detail.trim()}`)
    if (it.action && isHttps(it.action.url)) out.push(`  ${it.action.label}: ${it.action.url.trim()}`)
  }
  if (s.table && s.table.rows.length) {
    for (const r of s.table.rows) out.push(`- ${tableLine(s.table.columns, r)}`)
    if (s.table.total) out.push(`${(s.table.total[0] ?? '').trim()}: ${s.table.total.slice(1).filter(Boolean).join(', ')}`)
  }
  const blocks: string[] = []
  if (out.length) blocks.push([...(s.heading ? [s.heading] : []), ...out].join('\n'))
  for (const d of s.decisions ?? []) {
    blocks.push([
      d.kicker,
      d.ask,
      `We recommend: ${d.recommend === 'yes' ? 'Yes' : 'No'}.`,
      ...d.rows.map(r => `${r.label}: ${r.text}`),
      ...d.buttons.filter(b => isHttps(b.url)).map(b => `${b.label}: ${b.url.trim()}`),
    ].join('\n'))
  }
  return blocks.join('\n\n')
}

const footerOf = (f: OwnerEmailInput['footer']): OwnerEmailFooter | null => {
  if (!f) return null
  const o = typeof f === 'string' ? { text: f } : f
  return o.text.trim() || (o.link && isHttps(o.link.url)) ? o : null
}

/**
 * The email, from one structure: the plain text (the lead, each section, the
 * footer) and the designed HTML Krish approved on 2026-12-01 ("yes build it and
 * send me a test"): grey page, white cards, a kicker, a headline, the lead, then
 * the cards and the footer. Every dynamic string is escaped. Pure.
 */
export function ownerEmail(input: OwnerEmailInput): OwnerEmailOut {
  const parts: string[] = [input.lead.trim()]
  for (const s of input.sections) {
    const t = sectionText(s)
    if (t) parts.push(t)
  }
  const foot = footerOf(input.footer)
  if (foot) parts.push([foot.text.trim(), foot.link && isHttps(foot.link.url) ? `${foot.link.label}: ${foot.link.url.trim()}` : ''].filter(Boolean).join(' '))
  const subject = input.subject.trim()
  return { subject, body: parts.join('\n\n'), html: ownerEmailHtml({ ...input, subject, footer: foot }) }
}

// The HTML (the approved mock of 2026-12-01). Email-safe: tables and inline styles only, no <style>, no images,
// at most 560px wide, readable at 390px.

const C = {
  ink: '#14161a', muted: '#5b6270', faint: '#8a909c', line: '#e6e8ec', bg: '#f4f5f7', card: '#ffffff',
  accent: '#2b4bd8', accentBg: '#eef2ff', warn: '#b4530a',
} as const
const FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Helvetica,Arial,sans-serif"

/** Escape text for HTML, quotes included. Pure. */
export function escapeHtml(s: string): string {
  return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;')
}

/** What a reader sees of an HTML email: tags dropped, entities read back. Pure. */
export function htmlVisibleText(html: string): string {
  return html
    .replace(/<head[\s\S]*?<\/head>/gi, ' ')
    .replace(/<[^>]+>/g, ' ')
    .replace(/&nbsp;/g, ' ').replace(/&middot;/g, '·').replace(/&bull;/g, '•').replace(/&lt;/g, '<').replace(/&gt;/g, '>')
    .replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&amp;/g, '&')
    .replace(/[ \t]+/g, ' ')
}

const button = (label: string, url: string, primary: boolean): string => primary
  ? `<a href="${escapeHtml(url.trim())}" style="display:inline-block;background:${C.accent};color:#ffffff;text-decoration:none;font-family:${FONT};font-weight:600;font-size:15px;line-height:1.2;padding:12px 20px;border-radius:10px;">${escapeHtml(label)}</a>`
  : `<a href="${escapeHtml(url.trim())}" style="display:inline-block;background:#ffffff;color:${C.ink};text-decoration:none;font-family:${FONT};font-weight:600;font-size:15px;line-height:1.2;padding:11px 19px;border-radius:10px;border:1px solid ${C.line};">${escapeHtml(label)}</a>`

const card = (inner: string): string =>
  `<tr><td style="padding:0 0 14px;"><table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:${C.card};border:1px solid ${C.line};border-radius:14px;border-collapse:separate;"><tr><td style="padding:20px;font-family:${FONT};color:${C.ink};">${inner}</td></tr></table></td></tr>`

const label = (text: string): string =>
  `<div style="font-size:12px;letter-spacing:.06em;text-transform:uppercase;color:${C.faint};font-weight:700;margin:0 0 2px;">${escapeHtml(text)}</div>`

/** Escaped text with each https url in it made a link. Pure. */
const linked = (text: string): string => escapeHtml(text).replace(/https:\/\/[^\s<"']+/g, u => `<a href="${u}" style="color:${C.accent};">${u}</a>`)

function itemsHtml(items: readonly OwnerEmailItem[], underHeading: boolean): string {
  const rows = items.map((it, i) => {
    // Under a heading every item has its rule; in a card of its own the first starts the card.
    const top = i === 0 && !underHeading ? 'padding:0 0 14px;' : `padding:14px 0;border-top:1px solid ${C.line};`
    const last = i === items.length - 1 && !underHeading && items.length === 1 ? 'padding:0;' : top
    const action = it.action && isHttps(it.action.url) ? `<div style="margin-top:10px;">${button(it.action.label, it.action.url, true)}</div>` : ''
    const detail = it.detail?.trim() ? `<div style="font-size:14px;line-height:1.45;color:${C.muted};margin-top:3px;">${escapeHtml(it.detail.trim())}</div>` : ''
    return `<tr><td style="${last}font-family:${FONT};color:${C.ink};"><div style="font-size:16px;font-weight:700;line-height:1.35;">${escapeHtml(it.title.trim())}</div>${detail}${action}</td></tr>`
  }).join('')
  return `<table role="presentation" width="100%" cellpadding="0" cellspacing="0">${rows}</table>`
}

function tableHtml(t: OwnerEmailTable): string {
  const n = t.columns.length
  const align = (i: number) => (i === 0 ? 'left' : 'right')
  const head = t.columns.map((c, i) => `<td align="${align(i)}" style="padding:12px 0 6px;color:${C.faint};font-size:12px;font-weight:600;border-top:1px solid ${C.line};">${c.trim() ? escapeHtml(c) : '&nbsp;'}</td>`).join('')
  const cellStyle = (i: number) => i === 0 ? 'padding:6px 0;' : i === n - 1 && n > 2 ? `padding:6px 0 6px 12px;color:${C.muted};` : 'padding:6px 0 6px 12px;font-weight:700;'
  const body = t.rows.map(r => `<tr>${Array.from({ length: n }, (_, i) => `<td align="${align(i)}" style="${cellStyle(i)}">${escapeHtml(r[i] ?? '')}</td>`).join('')}</tr>`).join('')
  const total = t.total
    ? `<tr>${Array.from({ length: n }, (_, i) => `<td align="${align(i)}" style="padding:10px 0 0${i ? ' 12px' : ''};font-weight:700;border-top:1px solid ${C.line};${i && t.total![i] ? `color:${C.warn};` : ''}">${escapeHtml(t.total![i] ?? '')}</td>`).join('')}</tr>`
    : ''
  return `<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="font-family:${FONT};font-size:14px;color:${C.ink};"><tr>${head}</tr>${body}${total}</table>`
}

function decisionHtml(d: OwnerEmailDecision): string {
  const rows = d.rows.map(r => `<tr><td style="padding:3px 12px 3px 0;width:118px;vertical-align:top;font-size:13px;line-height:1.45;color:${C.faint};font-weight:600;">${escapeHtml(r.label)}</td><td style="padding:3px 0;font-size:14px;line-height:1.45;color:${C.ink};">${escapeHtml(r.text)}</td></tr>`).join('')
  const buttons = d.buttons.filter(b => isHttps(b.url)).map(b => button(b.label, b.url, b.primary)).join('&nbsp;&nbsp;')
  return `<div style="font-size:12px;letter-spacing:.06em;text-transform:uppercase;color:${C.faint};font-weight:600;margin-bottom:6px;">${escapeHtml(d.kicker)}</div>`
    + `<div style="font-size:19px;line-height:1.3;font-weight:700;margin-bottom:12px;">${escapeHtml(d.ask)}</div>`
    + `<div style="display:inline-block;background:${C.accentBg};color:${C.accent};font-size:13px;font-weight:700;padding:5px 10px;border-radius:999px;margin-bottom:14px;">We recommend: ${d.recommend === 'yes' ? 'Yes' : 'No'}</div>`
    + `<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin-bottom:16px;font-family:${FONT};">${rows}</table>`
    + buttons
}

function sectionHtml(s: OwnerEmailSection): string {
  const cards: string[] = []
  const lines = (s.lines ?? []).map(l => l.trimEnd()).filter(l => l.trim())
  const body: string[] = []
  if (lines.length) {
    body.push(lines.map(l => {
      const item = /^\s*- /.test(l)
      const text = l.replace(/^\s*- /, '').trim()
      // overflow-wrap: a long link in a line breaks inside the card instead of widening the page past a phone's width
      // (the one change from the home, found rendering the feedback prompt at 390px on 2026-12-01; to be copied back).
      return `<div style="font-size:14px;line-height:1.5;color:${C.ink};margin:4px 0;overflow-wrap:anywhere;word-break:break-word;">${item ? '&bull;&nbsp;' : ''}${linked(text)}</div>`
    }).join(''))
  }
  if (s.items?.length) body.push(itemsHtml(s.items, Boolean(s.heading) || body.length > 0))
  if (s.table && s.table.rows.length) body.push(tableHtml(s.table))
  if (body.length) cards.push(card(`${s.heading ? label(s.heading) : ''}${body.join('')}`))
  for (const d of s.decisions ?? []) cards.push(card(decisionHtml(d)))
  return cards.join('')
}

/** The designed HTML of one email. Pure. */
export function ownerEmailHtml(input: OwnerEmailInput): string {
  const foot = footerOf(input.footer)
  const footHtml = foot
    ? `<tr><td style="padding:8px 4px 0;font-family:${FONT};font-size:13px;line-height:1.5;color:${C.faint};">${escapeHtml(foot.text.trim())}${foot.link && isHttps(foot.link.url) ? `${foot.text.trim() ? ' ' : ''}<a href="${escapeHtml(foot.link.url.trim())}" style="color:${C.accent};">${escapeHtml(foot.link.label)}</a>` : ''}</td></tr>`
    : ''
  const headline = (input.headline ?? '').trim() || headlineOf(input.subject)
  return '<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
    + `<title>${escapeHtml(input.subject.trim())}</title></head>`
    + `<body style="margin:0;padding:0;background:${C.bg};">`
    + `<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:${C.bg};"><tr><td align="center" style="padding:24px 12px;">`
    + `<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:560px;font-family:${FONT};color:${C.ink};">`
    + `<tr><td style="padding:0 4px 6px;font-family:${FONT};font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:${C.faint};font-weight:600;">${escapeHtml((input.kicker ?? '').trim() || 'Content Engine')}</td></tr>`
    + `<tr><td style="padding:0 4px 4px;font-family:${FONT};font-size:26px;line-height:1.2;font-weight:700;color:${C.ink};">${escapeHtml(headline)}</td></tr>`
    + `<tr><td style="padding:0 4px 20px;font-family:${FONT};font-size:15px;line-height:1.5;color:${C.muted};">${escapeHtml(input.lead.trim())}</td></tr>`
    + input.sections.map(sectionHtml).join('')
    + footHtml
    + '</table></td></tr></table></body></html>'
}

/** "1 call", "2 calls". Pure. */
export function plural(n: number, one: string, many = `${one}s`): string {
  return `${n} ${n === 1 ? one : many}`
}

/** A list of names in plain English: "A", "A and B", "A, B and C". Pure. */
export function andList(names: readonly string[]): string {
  if (names.length <= 1) return names[0] ?? ''
  return `${names.slice(0, -1).join(', ')} and ${names[names.length - 1]}`
}
