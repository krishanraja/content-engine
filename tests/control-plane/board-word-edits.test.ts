import { describe, expect, it } from 'vitest'
import { wordEditsBrief, wordEditsOf } from '../../apps/control-plane/api/board/_wordEdits'
import { productionStage } from '../../apps/control-plane/api/board/_weekModel'
import { isResearch } from '../../apps/control-plane/api/board/_ideaResearch'

// Krish, 2026-12-31: "add the Edit by words button to Control Centre".
const P = 'b019dbf8-8051-4cab-9b5e-2ad77b3f5118', OLD = 'a'.repeat(16), NEW = 'b'.repeat(16)
const row = (id: string, key: string, at: string, more = {}) => ({ id, scope: P, key, at, storage: 'text', added_by: 'Place takes', ...more })
const his = { added_by: 'Krish', source: 'board' }
const BASE = [row('e1', `word-editor:short:${OLD}`, '2026-12-30T10:00:00Z'), row('e2', `word-editor:long:${NEW}`, '2026-12-30T10:00:00Z')]

describe('Edit by words on the card (contract 1.43.0)', () => {
  it('lists each recording with an editor, long first, with his newest saved edit', () => {
    const got = wordEditsOf({ materials: [...BASE, row('s1', `word-edit:short:${OLD}`, '2026-12-30T11:00:00Z', his)] })[P]
    expect(got).toEqual([
      { cut: 'long', label: 'Long video', editor: 'e2', save_key: `word-edit:long:${NEW}`, saved: null },
      { cut: 'short', label: 'Short video', editor: 'e1', save_key: `word-edit:short:${OLD}`, saved: { id: 's1', at: '2026-12-30T11:00:00Z' } }])
  })
  it('can fail: an edit a session filed, one he took back, and one of an older recording never count', () => {
    const saved = (more: object, materials: object[] = []) => wordEditsOf({ materials: [...BASE, ...materials, row('s1', `word-edit:short:${OLD}`, '2026-12-30T11:00:00Z', more)] })[P].find(t => t.cut === 'short')!
    expect(saved({}).saved).toBeNull()
    expect(saved({ added_by: 'Krish', source: 'session' }).saved).toBeNull()
    expect(saved({ ...his, archived_at: '2026-12-30T12:00:00Z' }).saved).toBeNull()
    expect(saved(his, [row('e3', `word-editor:short:${NEW}`, '2026-12-31T10:00:00Z')])).toMatchObject({ editor: 'e3', saved: null })
    expect(wordEditsOf(null)).toEqual({})
  })
  it('rides on the card while no cut is made, and his edit is final in the production prompt', () => {
    const wordEdits = wordEditsOf({ materials: [...BASE, row('s1', `word-edit:short:${OLD}`, '2026-12-30T11:00:00Z', his)] })
    const stage = (making: object, edits = wordEdits) => productionStage({ week: '2026-11-16', pieces: [{ id: P, meta: { making } }], picks: [], wordEdits: edits } as never, {
      pieceId: P, title: 'x', item: null, style: null, offday: false, read: { research: [] } as never, decided: null, reportAs: null,
      base: { day: 'tue', date: '2026-11-17', title: 'x', kind_label: 'Piece', piece_id: P, key: 'k' } as never })
    const recordings = [{ path: `recordings/${'d'.repeat(64)}.mp4`, cut: 'short', at: '2026-12-30T09:00:00Z' }]
    const got = stage({ recordings })!
    expect(got.word_edits).toHaveLength(2)
    expect((got.next as { prompt: string }).prompt).toContain(`word_editor.py fetch ${P} --cut short`)
    expect((got.next as { prompt: string }).prompt).not.toContain('--cut long --out')
    expect(stage({ recordings }, {})!.word_edits).toBeUndefined()
    expect(stage({ recordings, video_assets: [{}] })).toBeNull()
    expect(wordEditsBrief(P, wordEditsOf({ materials: BASE })[P])).toBeNull()
  })
  it('its files are never listed as research', () => {
    for (const role of ['word_clock', 'word_editor', 'word_edit']) expect(isResearch({ kind: 'corpus', role })).toBe(false)
  })
})
