import type { VercelRequest, VercelResponse } from '@vercel/node'
import { guardEngine } from '../_auth.js'
import { fleetChat, fleetEmbed } from '../_fleet.js'
import type { Chat } from '../_claimReader.js'
import type { Embed } from '../_researchChunks.js'
import { ANSWER_NOTE, answerFrom, readablePassages } from '../_researchAnswer.js'
import { PASSAGES_DEFAULT, PASSAGES_MAX, searchPassages, supabasePassageStore, type RpcDb } from '../_researchPassages.js'
import { parseFindQuery } from './find.js'

// Question every research document at once (2026-12-31), on the engine key (or Krish's cookie).
//
//   GET  /api/research-library/ask?q=<question>[&limit=1..20][&venture=<slug> | &shelf=<slug>][&meaning=1]
//        The passages that best match, each with its document, place and words. Free: it searches by words. meaning=1 also
//        searches the stored vectors, which pays for one embedding of the question.
//   POST /api/research-library/ask { question, venture?, shelf? }
//        One answer made only of whole sentences from those passages, each exactly as its document has it, with the one
//        before and the one after, the title, the day it was filed and its links; or answered: false with the reason. A
//        passage that was not read, being too long or past what one read holds, says so in its not_read. A model
//        chooses the sentences by id and writes none of the answer (api/_researchAnswer.ts). It takes nothing else: any other
//        field is a 400. One embedding and one read on Control Center's fleet route.
//
// Every model call here waits on RESEARCH_ASK, which ships off: until it is set to `on` nothing is spent, meaning=1 is
// refused, and POST answers `answers_switched_off` with the passages the free search found. Once on, each call is held to
// this engine's daily cap and the fleet's monthly ceiling on that route (api/_fleet.ts). It answers from one shelf at a
// time, never from a private document; find.ts with an asker is what searches a whole knowledge group. It writes nothing.

export const config = { maxDuration: 120 }

export const askSwitchedOn = (env: Record<string, string | undefined> = process.env) => env.RESEARCH_ASK === 'on'

interface Deps { db: () => Promise<RpcDb>; embed: Embed; chat: Chat; on: () => boolean }

// What each method acts on. Anything else is refused, never ignored: find's since, kinds and fresh, or a misspelt shelf,
// would otherwise answer a wider question than was asked.
const TAKES = { GET: ['q', 'limit', 'venture', 'shelf', 'meaning'], POST: ['question', 'venture', 'shelf'] }

export function createAskHandler(deps: Deps) {
  return async function handler(req: VercelRequest, res: VercelResponse) {
    if (guardEngine(req, res, ['GET', 'POST'])) return
    res.setHeader('Cache-Control', 'no-store')
    const asking = req.method === 'POST'
    const body = req.body && typeof req.body === 'object' && !Array.isArray(req.body) ? req.body as Record<string, unknown> : {}
    const sent = asking ? body : req.query
    const heeded = Object.entries(sent).every(([k, v]) => TAKES[asking ? 'POST' : 'GET'].includes(k) && !Array.isArray(v)) && (!asking || !Object.keys(req.query || {}).length)
    const given = asking ? { q: body.question, venture: body.venture ?? undefined, shelf: body.shelf ?? undefined } : req.query
    const parsed = parseFindQuery({ limit: String(PASSAGES_DEFAULT), ...given })
    const meaning = asking ? undefined : req.query.meaning
    if (!heeded || !parsed || parsed.limit > PASSAGES_MAX || (meaning !== undefined && meaning !== '1')) {
      return res.status(400).json({ ok: false, error: 'invalid_query' })
    }
    const on = deps.on()
    if (meaning && !on) return res.status(409).json({ ok: false, error: 'meaning_switched_off' })
    const where = { venture: parsed.venture, shelf: parsed.shelf ?? null }
    const asked = { q: parsed.q, venture: where.shelf ? null : where.venture ?? 'publication', shelf: where.shelf }
    let found, size
    try {
      const db = await deps.db()
      // The shelf is checked before anything is paid for.
      size = where.shelf ? await db.rpc('research_size_of_shelf', { p_shelf: where.shelf }) : await db.rpc('research_shelf_size', { p_venture: where.venture })
      if (size.error) throw new Error('shelf size unreadable')
      if (size.data === null || size.data === undefined) return res.status(404).json({ ok: false, error: 'unknown_shelf', shelf: where.shelf })
      found = await searchPassages(supabasePassageStore(db), parsed.q, { on: where, limit: asking ? PASSAGES_MAX : parsed.limit, embed: on && (asking || meaning) ? deps.embed : undefined })
    } catch {
      // An unreadable library is never an empty one.
      return res.status(503).json({ ok: false, error: 'passage_index_unavailable' })
    }
    const { read, passed_over } = asking ? readablePassages(found.passages, found.texts, parsed.limit) : { read: [], passed_over: 0 }
    const passages = asking ? read.map(r => ({ ...r.passage, not_read: r.not_read })) : found.passages
    const searched = {
      ok: true, ...asked, shelf_size: Number(size.data), searched_by: found.searched_by, meaning_error: found.meaning_error,
      passages: passages.map((p, i) => ({ number: i + 1, ...p })),
    }
    if (!asking) return res.status(200).json({ ...searched, cost_usd: found.cost_usd })
    if (!on) return res.status(200).json({ ...searched, answered: false, passed_over, why: 'answers_switched_off', note: ANSWER_NOTE, sentences: [], cost_usd: 0 })
    // Of the best matches, how many the reader could not be sent and the search looked past.
    const answer = await answerFrom(parsed.q, read, deps.chat)
    return res.status(200).json({ ...searched, passed_over, ...answer, cost_usd: Number((found.cost_usd + answer.cost_usd).toFixed(6)) })
  }
}

export default createAskHandler({
  db: async () => (await import('../_supabase.js')).supabase as unknown as RpcDb,
  embed: (input, opts) => fleetEmbed(input, opts, { timeoutMs: 20_000 }),
  chat: req => fleetChat(req, { timeoutMs: 75_000 }),
  on: askSwitchedOn,
})
