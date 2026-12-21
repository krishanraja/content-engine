import { describe, expect, it } from 'vitest'
import { readFileSync } from 'node:fs'
import { StoreError, addText, shelfOf, type StoreDb } from '../../apps/control-plane/api/_pieceStore'
import { inLibrary } from '../../apps/control-plane/api/_researchLibrary'

// The book's research shelf (Rulings, Krish, 2026-12-03: krishanraja/ghostwriter writes the book; the book is the one
// ruled exception to Make Your Mind Up's no-name rule and lives in its own section). The book is publication's, which
// files on its pieces, so its research goes on a registered research shelf, scope shelf:<slug>, through the same door
// as a venture shelf, never on a piece and never into the Drive research library. The database half is the migration
// 20261230090000_research_book_shelf.sql, written here and applied only by Krish's say-so.

type Body = Record<string, any>
function fakeDb() {
  const calls: Array<{ fn: string; args: Body }> = []
  const db: StoreDb = {
    rpc(fn, args) {
      calls.push({ fn, args })
      const p = (args as Body).p as Body
      return Promise.resolve({ data: { ok: true, duplicate: false, material: { id: 'm1', scope: `shelf:${p.shelf}`, shelf: p.shelf, sha256: 'x' } }, error: null })
    },
    from() { throw new Error('a shelf write reads no table') },
  }
  return { db, calls }
}
const RESEARCH = '# Chapter 3: what thinking was for\n\nTwo findings, each with its source page.'

describe('the research shelf door', () => {
  it('files a text on shelf:book in the store alone, with no piece, day, venture or working set', async () => {
    const { db, calls } = fakeDb()
    const r = await addText(db, { shelf: 'book', content: RESEARCH, title: 'Chapter 3 research', session_id: 'gw-1' }, true, 'Claude Code')
    expect(r).toMatchObject({ ok: true, working_set: 'store_only', shelf: 'shelf:book' })
    expect(calls).toHaveLength(1)
    expect(calls[0].fn).toBe('board_material_put')
    const p = calls[0].args.p as Body
    expect(p).toMatchObject({ shelf: 'book', storage: 'text', kind: 'research', title: 'Chapter 3 research' })
    for (const key of ['piece_id', 'week', 'day', 'venture']) expect(p).not.toHaveProperty(key)
  })

  it('refuses a malformed slug and a shelf mixed with a piece, a day or a venture', () => {
    expect(() => shelfOf({ shelf: 'The Book!' })).toThrow('invalid_shelf')
    expect(() => shelfOf({ shelf: 'book', piece_id: '8287846b-6618-4a19-9fb8-23ad4eca2718' })).toThrow('shelf_and_piece')
    expect(() => shelfOf({ shelf: 'book', week: '2026-11-16', day: 'mon' })).toThrow('shelf_and_piece')
    expect(() => shelfOf({ shelf: 'book', venture: 'mindmake' })).toThrow('shelf_and_piece')
    expect(shelfOf({ shelf: ' Book ' })).toBe('book')
    expect(shelfOf({})).toBeNull()
  })

  it('refuses a text holding an email address, as a venture shelf does, and writes nothing', async () => {
    const { db, calls } = fakeDb()
    const err = await addText(db, { shelf: 'book', content: RESEARCH + '\nContact: someone@example.com' }, true, 'Claude Code').catch(e => e)
    expect(err).toBeInstanceOf(StoreError)
    expect((err as StoreError).message).toBe('holds_an_email_address')
    expect(calls).toHaveLength(0)
  })
})

describe('the Drive mirror keeps to Make Your Mind Up pieces', () => {
  const research = { kind: 'research', role: 'research', storage: 'text', archived_at: null, bytes: 10 }
  it('never copies a research shelf item', () => {
    expect(inLibrary({ ...research, scope: 'shelf:book' })).toBe(false)
  })
  it('asks the store for no research shelf item when it sweeps', () => {
    const src = readFileSync(new URL('../../apps/control-plane/api/_researchLibraryGoogle.ts', import.meta.url), 'utf8')
    expect(src).toContain(".not('scope', 'like', 'shelf:%')")
  })
})

describe('the migration holds the shelf in the database', () => {
  const sql = readFileSync(new URL('../../supabase/migrations/20261230090000_research_book_shelf.sql', import.meta.url), 'utf8')
  it('registers the book shelf, owned by ghostwriter and serving publication, and checks every write against it', () => {
    expect(sql).toMatch(/create table if not exists public\.research_shelves/)
    expect(sql).toMatch(/\('book', 'The book', 'krishanraja\/ghostwriter', 'publication'/)
    expect(sql).toMatch(/s\.slug = p_shelf and s\.active/)
    expect(sql).toMatch(/unknown_shelf/)
    expect(sql).toMatch(/shelf_and_piece/)
    expect(sql).toMatch(/scope = 'shelf:' \|\| shelf and piece_id is null and week is null and day is null and venture is null/)
  })
  it('leaves every shelf out of Make Your Mind Up\'s search and shelf size', () => {
    expect(sql.match(/scope !~ '\^\(venture\|shelf\):'/g)?.length).toBe(2)
    expect(sql).toMatch(/research_find_on\(p_query, p_limit, p_since, p_kinds, p_fresh, p_venture, null\)/)
    expect(sql).toMatch(/research_find_on\(p_query, p_limit, null, null, null, null, null\)/)
  })
  it('grants nothing beyond the service role, and writes no em dash', () => {
    expect(sql).not.toMatch(/grant [a-z, ]+ to (anon|authenticated|public)/i)
    expect(sql).not.toMatch(/\u2014/)
  })
})

describe('CTRL and Mindmake get their own shelves (Ruling, Krish, 2026-12-17: "Shelves yes")', () => {
  const sql = readFileSync(new URL('../../supabase/migrations/20270101090600_research_shelves_ctrl_mindmake.sql', import.meta.url), 'utf8')
  it('registers ctrl for mm_ctrl, owned by the ctrl repository, and mindmake for mindmake, owned by the mindmake repository', () => {
    expect(sql).toMatch(/\('ctrl', 'CTRL research', 'krishanraja\/ctrl', 'mm_ctrl'/)
    expect(sql).toMatch(/\('mindmake', 'Mindmake research', 'krishanraja\/mindmake', 'mindmake'/)
    expect(sql).toMatch(/on conflict \(slug\) do nothing/)
  })
  it('only adds rows: no grant, no table change, no em dash', () => {
    expect(sql).not.toMatch(/\b(grant|alter|drop|create|delete|update)\b/i)
    expect(sql).not.toMatch(/\u2014/)
  })
  it('files a text on shelf:ctrl through the same door as the book', async () => {
    const { db, calls } = fakeDb()
    const r = await addText(db, { shelf: 'ctrl', content: RESEARCH, title: 'CTRL research' }, true, 'Claude Code')
    expect(r).toMatchObject({ ok: true, shelf: 'shelf:ctrl' })
    expect((calls[0].args.p as Body).shelf).toBe('ctrl')
  })
})
