import { describe, expect, it } from 'vitest'
import { readFileSync } from 'node:fs'
import { CLAUDE_LABEL, PUBLISH_LABEL, WEEK_CLAUDE_LABEL, itemPrompt, weekPrompt, type ModelItem, type WeekModel } from '../../apps/control-plane/api/board/_weekModel'
import { EARLIER_NOTES, withSavedNotes } from '../../apps/control-plane/api/board/_view'
import { SCHEMA_PATH, validate } from '../../scripts/check-view-contract'
import type { PressAction } from '../../apps/control-plane/api/board/_viewExtras'

// The whole week's Claude production prompt (contract 1.37.0; the session moves plan, PR 4): every item whose next action
// is its Claude production prompt, in the order it is due, each part that item's own prompt word for word, so Control
// Centre wraps the board's craft and never re-authors it. The week and its words here are synthetic.

type Body = Record<string, unknown>
const WEEK = '2026-12-07'
const MON = '11111111-1111-4111-8111-111111111111', FRI = '33333333-3333-4333-8333-333333333333'
const SCHEMA = JSON.parse(readFileSync(SCHEMA_PATH, 'utf8')) as Body

const press = (label: string): PressAction => ({ kind: 'press', label, collection: 'picks', id: `x-${label}`, op: 'live', body: {} } as unknown as PressAction)
function item(over: Partial<ModelItem> & Pick<ModelItem, 'key' | 'day' | 'date' | 'title'>): ModelItem {
  return { type: over.piece_id ? 'piece' : 'post', kind: over.piece_id ? 'piece' : 'meme', kind_label: over.piece_id ? 'The piece' : 'Meme',
    approved: null, stage: { key: 'approved', label: 'Approved' }, path: [], missed: false, line: `Where ${over.title} stands.`, next: null,
    decision: false, others: [], read: { so_what: null, story: null, why_now: null, fact: null, text: null, sources: [], research: [], said: null },
    piece_id: null, item: null, supports: null, move: null, links: [], stories: null, stories_planned: null, ...over }
}
const withPrompt = (it: ModelItem, step: string): ModelItem => ({ ...it, next: itemPrompt(WEEK, it, step) })

function week(): WeekModel {
  const mon = withPrompt(item({ key: `piece:${MON}`, day: 'mon', date: '2026-12-07', title: 'Monday piece', piece_id: MON }), 'scripts')
  const tue = withPrompt(item({ key: 'off-tue-a', day: 'tue', date: '2026-12-08', title: 'Tuesday meme' }), 'make')
  const wed = item({ key: 'piece:wed', day: 'wed', date: '2026-12-09', title: 'Wednesday piece', piece_id: 'wed', decision: true, next: press('Approve for publish') })
  const thu = item({ key: 'off-thu-b', day: 'thu', date: '2026-12-10', title: 'Thursday carousel', next: { kind: 'prompt', label: PUBLISH_LABEL, tool: 'claude', prompt: 'Post it.' } })
  const fri = withPrompt(item({ key: `piece:${FRI}`, day: 'fri', date: '2026-12-11', title: 'Friday piece', piece_id: FRI }), 'storyboard')
  const day = (d: ModelItem['day'], date: string, items: ModelItem[]) => ({ day: d, date, label: d, series: null, items, decisions: 0, ideas: 0, line: '' })
  // Days out of order on purpose: the prompt goes by when each item is due.
  return { version: 1, kinds: [], piece_path: [], post_path: [], ideas: [],
    days: [day('fri', '2026-12-11', [fri]), day('mon', '2026-12-07', [mon]), day('tue', '2026-12-08', [tue]), day('wed', '2026-12-09', [wed]), day('thu', '2026-12-10', [thu])] }
}

describe('weekPrompt: the whole week in one Claude production prompt (contract 1.37.0)', () => {
  it('lists every Claude production prompt in due order, each word for word, and leaves his presses and Growth\'s posting alone', () => {
    const m = week()
    const wp = weekPrompt(WEEK, m)!
    expect(wp.action).toMatchObject({ kind: 'prompt', label: WEEK_CLAUDE_LABEL, tool: 'claude' })
    expect(wp.order.map(s => s.key)).toEqual([`piece:${MON}`, 'off-tue-a', `piece:${FRI}`])
    for (const s of wp.order) {
      expect(s.action.label).toBe(CLAUDE_LABEL)
      // The very action the card carries, and its words whole inside the week's prompt.
      const it = m.days.flatMap(d => d.items).find(x => x.key === s.key)!
      expect(s.action).toBe(it.next)
      expect(wp.action.prompt).toContain(s.action.prompt)
    }
    // Each part keeps its own report back to the board, under its own piece and step (writeBack).
    expect(wp.action.prompt).toContain(`report_board_session with piece_id ${MON}, week ${WEEK} and day mon`)
    expect(wp.action.prompt).toContain(`piece_id ${FRI}, week ${WEEK} and day fri, step storyboard`)
    expect(wp.action.prompt.indexOf('Part 1 of 3: Monday')).toBeLessThan(wp.action.prompt.indexOf('Part 3 of 3: Friday'))
    expect(wp.waiting).toEqual([
      expect.objectContaining({ key: 'piece:wed', who: 'krish' }),
      expect.objectContaining({ key: 'off-thu-b', who: 'growth' }),
    ])
    expect(wp.action.prompt).not.toContain('Post it.')
    expect(wp.action.prompt).not.toMatch(/—/)
  })

  it('carries his saved notes once withSavedNotes has filled each item\'s prompt', () => {
    const m = week()
    const mon = m.days.find(d => d.day === 'mon')!.items[0]
    const save = (mon.next as { notes: { save: PressAction } }).notes.save
    const rows = [{ doc_id: 'c1', updated_by: 'Krish', updated_at: '2026-12-06T10:00:00Z', body: { ...(save.body as Body), text: 'A synthetic note for the test.', at: '2026-12-06T10:00:00Z' } }]
    const wp = weekPrompt(WEEK, withSavedNotes(m, rows as never))!
    expect(wp.action.prompt).toContain(EARLIER_NOTES)
    expect(wp.action.prompt).toContain('A synthetic note for the test.')
  })

  it('is null when nothing waits on a Claude session, and keeps the view contract when set', () => {
    const m = week()
    for (const d of m.days) d.items = d.items.filter(it => it.next?.kind !== 'prompt' || it.next.label !== CLAUDE_LABEL)
    expect(weekPrompt(WEEK, m)).toBeNull()
    const full = week()
    full.week_prompt = weekPrompt(WEEK, full)
    const node = (SCHEMA.properties as Body).model as Body
    expect(validate(SCHEMA, JSON.parse(JSON.stringify(full.week_prompt)), (node.properties as Body).week_prompt)).toEqual([])
  })
})
