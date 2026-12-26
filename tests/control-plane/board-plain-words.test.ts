import { describe, expect, it } from 'vitest'
import { readFileSync } from 'node:fs'
import { CAPTIONS, RECIPES, motionBank, retiredStyle } from '../../apps/control-plane/api/board/_style'
import { CAPTION_LINES, LOOK_LINES, MOTION_LINES, TEMPLATE_LINES } from '../../apps/control-plane/api/board/_styleWords'

// The words the board puts on the Content page are for someone with no background (Ruling, Krish, 2026-12-25: "We can't
// have cryptic smartass sentences. Everything needs to be able to be understood easily by anyone with no context").
// This reads the two frozen weeks, which hold every sentence the board writes for them, and refuses the insider words
// they used to carry. The ideas' own words (titles, stories, his quotes) are not the board's, so they are not read.

type Body = Record<string, unknown>
const FIXTURES = ['view.json', 'week-2026-11-09.view.json'].map(f => `apps/control-plane/api/board/fixtures/${f}`)
/** The fields the board writes itself (a bare lower-case word there is a code, never drawn). */
const SAID = new Set(['label', 'line', 'done', 'goes', 'ask', 'held', 'next', 'note', 'why'])
/** Parts of the view no page draws, or that carry someone else's words. */
const SKIP = new Set(['prompt', 'detail', 'moved', 'sources', 'rules', 'runs_on', 'steps', 'media_notes', 'sessions'])
/** Words only an insider knows, and what the page says instead. */
const INSIDER: Array<[RegExp, string]> = [
  [/content-engine|\bthe engine\b/i, 'the content program'],
  [/\bGrowth\b(?!\))/, 'the posting program'],
  [/\b(ideas|revise|overnight|Sunday ideas|Friday) run\b/i, 'the next time the program looks for ideas'],
  [/narrative lock|\bsign the lock\b|\bthe lock\b/i, 'the story'],
  [/\btaste ledger\b|\ba cue\b/i, 'your likes and dislikes'],
  [/making record|making\.py|\.py\b|sha256/i, 'say what happened, never the file or script'],
  [/\bcuts?\b(?! (to|between))/i, 'video'],
  [/\btakes?\b(?! (it|them|off|out|back|over|place))/, 'recording'],
  [/\bfiled\b|\bon file\b/i, 'saved'],
  [/\bpublish board\b/i, 'planned for <day>'],
  [/\bprimary source\b/i, 'original source'],
  [/\btone floor\b|\bhard floors?\b/i, 'say what was compared with what'],
  [/\bQA\b/, 'the final checks'],
  [/\bcritic\b/i, 'the AI reviewer'],
  [/^Held\b|\bheld by\b/i, 'Waiting'],
  [/\bfleshed out\b|\bbranded\b/i, 'Look chosen, Story agreed'],
  [/\bmarked live\b|\bmark it live\b/i, 'marked as posted'],
]

/** His own names for things, said as he says them. */
const HIS_WORDS = [/My takes are in the Inbox/g]

function said(v: unknown, path = '', out: Array<[string, string]> = []): Array<[string, string]> {
  if (Array.isArray(v)) v.forEach((x, i) => said(x, `${path}[${i}]`, out))
  else if (v && typeof v === 'object') for (const [k, x] of Object.entries(v as Body)) {
    if (SKIP.has(k)) continue
    if (typeof x === 'string') { if (SAID.has(k) && !/^[a-z_]+$/.test(x)) out.push([`${path}.${k}`, x]) } else said(x, `${path}.${k}`, out)
  }
  return out
}

describe('the board says everything in plain words', () => {
  for (const file of FIXTURES) it(file.split('/').pop()!, () => {
    const bad: string[] = []
    for (const [where, text] of said(JSON.parse(readFileSync(file, 'utf8')))) {
      // Anything in quotation marks is his, or an idea's own title.
      const words = HIS_WORDS.reduce((t, re) => t.replace(re, ''), text).replace(/"[^"]*"/g, '""')
      for (const [re, instead] of INSIDER) if (re.test(words)) bad.push(`${where}: "${text.slice(0, 160)}" (say: ${instead})`)
    }
    expect([...new Set(bad)]).toEqual([])
  })

  it('every style he can pick has a plain description the page shows whole', () => {
    const bank = JSON.parse(readFileSync('config/style-references.json', 'utf8')) as Body
    const looks = ((bank.formats as Body).production as Body[]).map(l => String(l.id)).filter(id => !retiredStyle('format_look', id))
    const missing = [...motionBank(bank).filter(m => !MOTION_LINES[m.id]).map(m => `motion ${m.id}`), ...CAPTIONS.filter(c => !CAPTION_LINES[c.id]).map(c => `captions ${c.id}`),
      ...looks.filter(id => !LOOK_LINES[id]).map(id => `look ${id}`), ...RECIPES.filter(r => !TEMPLATE_LINES[r.id]).map(r => `template ${r.id}`)]
    expect(missing, 'add its line to _styleWords.ts').toEqual([])
    for (const lines of [MOTION_LINES, CAPTION_LINES, LOOK_LINES, TEMPLATE_LINES])
      for (const [id, line] of Object.entries(lines)) expect(line.length, id).toBeLessThanOrEqual(240)
  })
})
