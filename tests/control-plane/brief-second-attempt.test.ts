// Two bad replies on a Friday cost the week its brief (18 Dec 2026). Saturday's run is the second attempt, and it never
// touches a brief that exists.
import { readFileSync } from 'node:fs'
import { beforeEach, describe, expect, it, vi } from 'vitest'

let existing: { id: string; status: string } | null = null
const asked: string[] = []
function builder(table: string) {
  asked.push(table)
  const b: Record<string, unknown> = {}
  for (const m of ['select', 'eq', 'in', 'not', 'gte', 'limit', 'order', 'is']) b[m] = () => b
  b.single = async () => ({ data: table === 'weekly_briefs' ? existing : null, error: null })
  b.then = (ok: (v: unknown) => unknown) => Promise.resolve({ data: [], error: null }).then(ok)
  return b
}
vi.mock('../../apps/control-plane/api/_supabase.js', () => ({ supabase: { from: (t: string) => builder(t) } }))

const { isSecondAttempt, runAssemble } = await import('../../apps/control-plane/api/briefs/assemble')

describe("the weekly brief's second attempt", () => {
  beforeEach(() => { existing = null; asked.length = 0 })

  it('is the scheduled Saturday run and nothing else', () => {
    expect(isSecondAttempt('GET', new Date('2026-12-26T18:10:00Z'))).toBe(true)
    expect(isSecondAttempt('GET', new Date('2026-12-25T18:00:00Z'))).toBe(false)
    expect(isSecondAttempt('POST', new Date('2026-12-26T18:10:00Z'))).toBe(false)
    const { crons } = JSON.parse(readFileSync('apps/control-plane/vercel.json', 'utf8')) as { crons: Array<{ path: string; schedule: string }> }
    expect(crons.filter(c => c.path === '/api/briefs/assemble').map(c => c.schedule)).toEqual(['0 18 * * 5', '10 18 * * 6'])
  })

  it('leaves a written brief alone, and goes on when there is none', async () => {
    existing = { id: 'b', status: 'ready' }
    expect(await runAssemble(false, true)).toMatchObject({ skipped: 'the brief is already written' })
    expect(asked).toEqual(['weekly_briefs'])
    existing = null
    asked.length = 0
    expect(await runAssemble(false, true)).toMatchObject({ skipped: expect.stringContaining('fewer than 5 items') })
    expect(asked).toContain('content_ideas')
  })
})
