import { expect, it, vi } from 'vitest'

// save() writes the edition, then reads it back and compares. The database holds JSON: a price that did not move is
// worked out as minus zero and comes back as 0, and a story with no quotes carries `voices: undefined` and comes back
// without the key. On 11, 13 and 14 Dec 2026 the edition went live and the run still failed as snapshot_write_failed,
// so it was never recorded, announced or marked complete.

vi.hoisted(() => {
  vi.stubEnv('SUPABASE_URL', 'https://fixture.invalid')
  vi.stubEnv('SUPABASE_SERVICE_ROLE_KEY', 'fixture-only')
})
const db = vi.hoisted(() => ({ change: (row: any) => row }))
vi.mock('../../apps/control-plane/api/_supabase.js', () => ({ supabase: { from: () => ({
  insert: (row: unknown) => ({ select: () => ({ single: async () => ({ data: db.change(JSON.parse(JSON.stringify(row))), error: null }) }) }),
}) } }))

import live from '../fixtures/hub/snapshot-2026-12-03.json' with { type: 'json' }
import { save } from '../../apps/control-plane/lib/hub/store.js'
import { snapshotFaults } from '../../apps/control-plane/lib/hub/snapshot.js'

const edition = () => {
  const s: any = structuredClone(live)
  Object.values<any>(s.ticker.stocks)[0].day_pct = -0
  s.items[0].voices = undefined
  return s
}

it('an unmoved price and an empty extra are saved and read back as the same edition', async () => {
  await expect(save(edition())).resolves.toBeUndefined()
})

it('still refuses a row that came back different', async () => {
  db.change = row => { row.payload.items[0].headline = 'Another headline'; return row }
  await expect(save(edition())).rejects.toThrow('snapshot_write_failed')
})

it('names the field of an edition that cannot be read, never its words', () => {
  expect(snapshotFaults(live)).toBe('')
  const bad: any = structuredClone(live)
  bad.items[1].id = bad.items[0].id
  expect(snapshotFaults(bad)).toBe('items: one id twice')
  bad.items[0].url = 'not a url'
  expect(snapshotFaults(bad)).toBe('items.0.url')
})
