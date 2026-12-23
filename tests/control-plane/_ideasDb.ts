// content_ideas for the tests of his Approve, with the rules that matter to it: one row to an id, an update that lands
// only on the row it read, and the ideas gate (a row reaches a day only while his approval stands). The real rules are
// held on the real migrations by tests/ideas-gate-db.mjs; this keeps what was written, so a test can say what was not.

type Body = Record<string, any>

/** One row as the engine keeps it: an idea on no day, that nothing has been made from. */
export const ideaRow = (id: string, over: Body = {}): Body => ({ id, idea: 'An idea.', thesis: null, source_url: null, canonical_url: null, source_snippet: null, body: null, state: 'seeded',
  scheduled_for: null, lane_slot: null, buried_at: null, published_at: null, protected_at: null, meta: {}, updated_at: 'u0', ...over })

export function ideasDb(rows: Body[] = [], opts: { approved?: boolean; insertFails?: boolean } = {}) {
  const inserts: Body[] = [], updates: Body[] = []
  let writes = 0
  const from = (table: string) => {
    const where: Array<(r: Body) => boolean> = []
    let insert: Body | null = null, patch: Body | null = null, single = false
    const q: any = {
      select: () => q,
      eq: (k: string, v: unknown) => { where.push(r => r[k] === v); return q },
      insert: (r: Body) => { insert = r; return q },
      update: (u: Body) => { patch = u; return q },
      maybeSingle: () => { single = true; return q },
      then: (ok: (v: unknown) => unknown, bad?: (e: unknown) => unknown) => Promise.resolve().then(() => {
        if (table !== 'content_ideas') return { data: null, error: { message: `${table} is not in this test` } }
        if (insert) {
          if (opts.insertFails) return { data: null, error: { message: 'connection lost' } }
          if (rows.some(r => r.id === insert!.id)) return { data: null, error: { message: 'duplicate key value violates unique constraint "content_ideas_pkey"' } }
          inserts.push(insert)
          rows.push({ ...ideaRow(insert.id), ...insert, updated_at: `u${++writes}` })
          return { data: [{ id: insert.id }], error: null }
        }
        const got = rows.filter(r => where.every(w => w(r)))
        if (patch) {
          if (patch.scheduled_for && opts.approved === false) return { data: null, error: { message: 'not_approved_by_krish: it goes on the publish board only with his approval' } }
          for (const r of got) { updates.push(patch); Object.assign(r, patch, { updated_at: `u${++writes}` }) }
          return { data: got.map(r => ({ id: r.id })), error: null }
        }
        return { data: structuredClone(single ? got[0] ?? null : got), error: null }
      }).then(ok, bad),
    }
    return q
  }
  const rpc = async (fn: string, a: Body) => (fn === 'board_save' ? { data: { ok: true, revision: 1, body: a.p_body }, error: null }
    : fn === 'board_overlay' ? { data: { sessions: [], materials: [] }, error: null } : { data: null, error: { message: `${fn} is not in this test` } })
  return { db: { from, rpc } as never, rows, inserts, updates }
}
