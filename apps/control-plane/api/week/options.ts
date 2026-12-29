import { attachChannels, postKey, type ChannelEvidence, type ReturnEvidence, articlePath, attachLandings, feedbackIndex, storyFeedback } from './_storyFeedback.js'
import type { VercelRequest, VercelResponse } from '@vercel/node'
import { supabase } from '../_supabase.js'
import { guardEngine, operatorBearerAllowed } from '../_auth.js'
import { isMonday, keepThroughWeek, mergeCovers, mixVersionInForce, parseOptions, stampOption, type WeekOptionMeta } from '../_weekOptions.js'
import { buildSources, windows } from '../_weekSources.js'
import { buildCorrections, buildHindsight, buildInspiration, CORRECTION_DAYS, FEED_DAYS, LOOKALIKE_FEED_DAYS, RECENT_DAYS, splitFeed } from '../_inspirationSources.js'
import { CUE_COLS, cuesFrom } from '../_feedbackCues.js'
import { TASTE_VENTURE } from '../_taste.js'
import { HOUSE_RULES } from '../_houseRules.js'
import { mandateWithoutCall } from '../_mandate.js'
import { buildOffdayVerdicts, offdayWeeksBefore } from './_offdayVerdicts.js'

// GET  /api/week/options?week_start=YYYY-MM-DD
//        what the Sunday session needs to plan the week: each publishing
//        series' mandate, the options already written for that week, what is
//        in flight or scheduled, the judges' best ready pieces, and the ideas
//        Krish dropped in during the last fortnight. `scheduled` is every
//        piece of the series scheduled inside that week (Monday to Sunday)
//        in any picked state, published included: the publish watcher marks
//        a piece published once its Substack post is live, and the day still
//        holds it while Krish posts the rest (the week's publish board reads
//        each day's piece from here; Control Center's weekPlan counts the
//        same states as picked).
// GET  /api/week/options?week_start=YYYY-MM-DD&include=sources
//        adds `sources`: Sunday's idea pool from every source (his, his inspo
//        folder, the engine's research), each idea ranked his first, then near
//        something he liked, then its ladder score, with the evidence of his
//        taste beside it (_weekSources.ts), and `sources.inspiration`: what his
//        Inspiration House holds (cards he routed, answered or has not seen,
//        content-watcher readings, creator moves, taste claims) with the ids the
//        Ideas tab must cover (_inspirationSources.ts), and `sources.cues`: his
//        feedback cues (future pieces owed, wider pieces by theme, topics
//        tracked, briefs waiting, not for us) that the Inspiration House files
//        from his words (_feedbackCues.ts), and `sources.outcomes`: his answers on
//        the ideas boards of the eight weeks before (the ideas gate, idea_outcomes):
//        the ideas he filed for later, rejected with his reason, saved as a
//        trend and improved with his note, each the cue the next ideas run reads;
//        a missing table is said in `empty`, never a failure. An idea whose latest answer is Reject leaves the pool
//        the moment he presses (`skipped.rejected`) and joins his Drops for the near-drop check; `unvetoed` is every
//        refused subject he gave back with his press (queue/veto-<subject>), and `house_rules` the live rules the
//        ideas are held to as the judges and writers read them (BIG_PICTURE, STORY_ARC; the ideas quality plan,
//        Wave 1), and `audience`: what his audience did with each piece published in the eight weeks before, sign-ups
//        and visits on its posts' own utm_content, counts only, unknown never zero (readAudience). Evidence only: no
//        model, no write, and the judges never read it.
// POST /api/week/options  { week_start, series, options: [{ id, rank, pitch, why_now, recommended, covers?, inspiration_action? }] }
//        (inspiration_action: an idea made from an Inspiration card Krish ticked names his tick, and comes on top of the
//        day's four, one a day; Ruling, Krish, 2026-11-12)
//        writes meta.week_option on each option's row (and its series, when
//        the row has none), keeps each option alive through its week (a seed's
//        own expiry can fall before the purge that would delete it), and
//        clears week_option from rows this day no longer offers. An option's
//        covers (the must_cover ids its board idea answers) are added to the
//        row's meta.covers under its week_start and never cleared, so the
//        Inspiration card a piece picked that week became is known for good
//        (inspiration_card_pieces).
//
// Krish, 2026-10-11: planning is one Sunday decision for the week. The week
// page in Control Center reads these options live from the rows. Nothing here
// picks, schedules, sends or spends; the pick is his press.

const LIVE_STATES = ['seeded', 'researching', 'drafting', 'review', 'approved']
/** A pick holds its day in these states (Control Center's weekPlan, PICKED_STATES). */
export const PICKED_STATES = ['drafting', 'review', 'approved', 'published']

/** The Sunday that ends the week starting on that Monday, YYYY-MM-DD. */
export function weekEnd(monday: string): string {
  const d = new Date(`${monday}T00:00:00Z`)
  d.setUTCDate(d.getUTCDate() + 6)
  return d.toISOString().slice(0, 10)
}

export default async function handler(req: VercelRequest, res: VercelResponse) {
  if (guardEngine(req, res, ['GET', 'POST'])) return
  res.setHeader('Cache-Control', 'no-store')

  if (req.method === 'GET') {
    const week = String(req.query.week_start || '')
    if (!isMonday(week)) return res.status(400).json({ ok: false, error: 'week_start must be a Monday, YYYY-MM-DD' })
    const audienceRead = recentAudience(week)
    const [formats, rows, dropped, held] = await Promise.all([
      supabase.from('venture_formats').select('slug,label,cadence_label,mandate').eq('venture_slug', 'publication').eq('kind', 'subchannel').eq('active', true),
      supabase.from('content_ideas').select('id,idea,thesis,state,lane_slot,scheduled_for,meta,created_at,updated_at').in('state', LIVE_STATES).is('buried_at', null).is('library_at', null).limit(1500),
      supabase.from('content_ideas').select('id,idea,state,lane_slot,source_url,created_at').eq('source_type', 'manual').gte('created_at', new Date(Date.now() - 14 * 86_400_000).toISOString()).limit(50),
      supabase.from('content_ideas').select('id,idea,state,lane_slot,scheduled_for').in('state', PICKED_STATES).is('buried_at', null).gte('scheduled_for', week).lte('scheduled_for', weekEnd(week)).limit(100),
    ])
    if (formats.error || rows.error || held.error) return res.status(500).json({ ok: false, error: (formats.error || rows.error || held.error)!.message })
    const all = (rows.data || []) as Array<Record<string, any>>
    const scheduledRows = (held.data || []) as Array<Record<string, any>>
    // The title of record (content_ideas.title, 20261120090000_content_ideas_title.sql); none until that migration runs.
    const titled = scheduledRows.length ? await supabase.from('content_ideas').select('id,title').in('id', scheduledRows.map(r => r.id)) : null
    const titleOf = new Map(((titled && !titled.error && titled.data) || []).map((r: Record<string, any>) => [r.id, r.title || null]))
    const audience = await audienceRead
    const series = ((formats.data || []) as Array<Record<string, any>>).map(f => {
      const mine = all.filter(r => r.lane_slot === f.slug)
      const score = (r: Record<string, any>) => Number(r.meta?.ladder?.final?.score ?? r.meta?.ladder?.score ?? -1)
      return {
        slug: f.slug, label: f.label, cadence: f.cadence_label, mandate: f.mandate ? mandateWithoutCall(f.mandate) : f.mandate,
        options: all.filter(r => r.meta?.week_option?.week_start === week && r.meta?.week_option?.series === f.slug)
          .map(r => ({ id: r.id, idea: r.idea, state: r.state, ...r.meta.week_option,
            story_feedback: storyFeedback({ ...r.meta.week_option, idea: r.idea, id: r.id }, f.slug, audience.block) })).sort((a, b) => a.rank - b.rank),
        in_flight: mine.filter(r => ['drafting', 'review', 'approved'].includes(r.state)).map(r => ({ id: r.id, idea: r.idea, state: r.state, scheduled_for: r.scheduled_for })),
        scheduled: scheduledRows.filter(r => r.lane_slot === f.slug)
          .map(r => ({ id: r.id, idea: r.idea, title: titleOf.get(r.id) ?? null, state: r.state, scheduled_for: r.scheduled_for }))
          .sort((a, b) => String(a.scheduled_for).localeCompare(String(b.scheduled_for)) || String(a.id).localeCompare(String(b.id))),
        judged_best: mine.filter(r => (r.state === 'seeded' || r.state === 'researching') && score(r) >= 0)
          .sort((a, b) => score(b) - score(a)).slice(0, 8)
          .map(r => ({ id: r.id, idea: r.idea, thesis: r.thesis, state: r.state, score: score(r), band: r.meta?.ladder?.final?.band ?? null })),
      }
    })
    const out: Record<string, unknown> = { ok: true, week_start: week, series, dropped_by_krish: dropped.data || [] }
    if (String(req.query.include || '').split(',').includes('sources')) {
      try {
        out.sources = await readSources(week, series.map(s => String(s.slug)))
      } catch (e) {
        return res.status(500).json({ ok: false, error: `sources: ${(e as Error).message}` })
      }
    }
    return res.status(200).json(out)
  }

  const { week_start, series, options, problems } = parseOptions(req.body)
  if (problems.length) return res.status(400).json({ ok: false, error: 'bad_options', problems })
  const fmt = await supabase.from('venture_formats').select('slug,kind,active').eq('slug', series).maybeSingle()
  if (fmt.error) return res.status(500).json({ ok: false, error: fmt.error.message })
  const f = fmt.data as { kind?: string; active?: boolean } | null
  if (!f || f.kind !== 'subchannel' || f.active === false) return res.status(400).json({ ok: false, error: 'series_not_live', problems: [`"${series}" is not a series that publishes`] })

  const by = operatorBearerAllowed(req) ? 'Claude Code' : 'Krish'
  const at = new Date().toISOString()
  // The curation mix the options were made under, stamped on each (meta.week_option.curation_version; Ruling, Krish,
  // 2026-12-04: one curation mix, set by him and versioned, steers every stage). Null when it cannot be read: the
  // options are still written, unstamped, and the board then shows the version in force.
  const curationVersion = await mixVersionInForce(supabase)
  const ids = options.map(o => o.id)
  const [chosen, previous] = await Promise.all([
    ids.length ? supabase.from('content_ideas').select('id,state,lane_slot,meta,expires_at,updated_at').in('id', ids) : Promise.resolve({ data: [], error: null }),
    supabase.from('content_ideas').select('id,meta').eq('meta->week_option->>week_start', week_start).eq('meta->week_option->>series', series),
  ])
  if (chosen.error || previous.error) return res.status(500).json({ ok: false, error: (chosen.error || previous.error)!.message })
  const found = new Map(((chosen.data || []) as Array<Record<string, any>>).map(r => [r.id, r]))
  const missing = ids.filter(id => !found.has(id))
  if (missing.length) return res.status(404).json({ ok: false, error: 'piece_not_found', problems: missing.map(id => `no piece ${id}`) })
  const dead = [...found.values()].filter(r => !LIVE_STATES.includes(r.state))
  if (dead.length) return res.status(409).json({ ok: false, error: 'not_offerable', problems: dead.map(r => `${r.id} is ${r.state}`) })

  const written: string[] = []
  for (const o of options) {
    const row = found.get(o.id)!
    const meta = row.meta && typeof row.meta === 'object' ? row.meta : {}
    const option: WeekOptionMeta = stampOption({ week_start, series, rank: o.rank, pitch: o.pitch, why_now: o.why_now, recommended: Boolean(o.recommended), by, at,
      ...(o.inspiration_action ? { inspiration_action: o.inspiration_action } : {}) }, curationVersion)
    const covers = mergeCovers(meta.covers, week_start, o.covers)
    const patch: Record<string, unknown> = { meta: { ...meta, week_option: option, ...(covers ? { covers } : {}) }, updated_at: at }
    // A row with no series takes the day's (the judges' ladder fills an empty slot the same way); a stored series is never overwritten.
    if (!row.lane_slot) patch.lane_slot = series
    const keep = keepThroughWeek(row.expires_at, week_start)
    if (keep) patch.expires_at = keep
    const up = await supabase.from('content_ideas').update(patch).eq('id', o.id).eq('updated_at', row.updated_at).select('id')
    if (up.error) return res.status(500).json({ ok: false, error: up.error.message, written })
    if (!up.data?.length) return res.status(409).json({ ok: false, error: 'changed_retry', problems: [`${o.id} changed while this was saving; send it again`], written })
    written.push(o.id)
  }
  const cleared: string[] = []
  for (const r of (previous.data || []) as Array<Record<string, any>>) {
    if (ids.includes(r.id)) continue
    const { week_option: _gone, ...rest } = r.meta || {}
    const up = await supabase.from('content_ideas').update({ meta: rest, updated_at: at }).eq('id', r.id)
    if (!up.error) cleared.push(r.id)
  }
  return res.status(200).json({ ok: true, week_start, series, written, cleared, curation_version: curationVersion })
}

const SOURCE_COLS = 'id,idea,thesis,state,lane_slot,source_type,source_url,source_ref,source_snippet,origin,created_at,scheduled_for,published_at,buried_at,library_at,queued_at,embedding,meta'
const TASTE_COLS = 'id,idea,state,scheduled_for,embedding,meta'

/** The reads behind `sources`: candidates from the last fifteen days, the rows that may carry his marks, and the
 *  open board items holding his relayed words. Read-only. */
async function readSources(week: string, slugs: string[]) {
  const win = windows(week)
  const since90 = new Date(Date.parse(`${week}T00:00:00Z`) - 90 * 86_400_000).toISOString().slice(0, 10)
  const [rows, marked, picked, chosen, relayed] = await Promise.all([
    supabase.from('content_ideas').select(SOURCE_COLS).gte('created_at', win.pool_since).order('created_at', { ascending: false }).limit(600),
    supabase.from('content_ideas').select(TASTE_COLS).not('meta->queue', 'is', null).limit(500),
    supabase.from('content_ideas').select(TASTE_COLS).not('scheduled_for', 'is', null).gte('scheduled_for', since90).limit(200),
    supabase.from('content_ideas').select(TASTE_COLS).eq('meta->week_option->>by', 'Krish').limit(200),
    supabase.from('work_board_items').select('id,title,detail,created_at,lane,closed_by')
      .or('id.like.krish-ideas-%,id.like.said-%').is('closed_by', null).not('lane', 'in', '(done,archived)').limit(50),
  ])
  const failed = rows.error || marked.error || picked.error || chosen.error || relayed.error
  if (failed) throw new Error(failed.message)
  // His answers first: an idea he rejected leaves the pool when he presses, not at the next clean-up sweep, and its row
  // joins his Drops so a near copy is flagged (near_drop).
  const outcomes = await readOutcomes(week)
  const rejectedIds = outcomes.block.rejected.map(r => String(r.idea_id || '')).filter(id => UUID.test(id))
  const refusedRows = rejectedIds.length
    ? await supabase.from('content_ideas').select(TASTE_COLS).in('id', rejectedIds).limit(200)
    : { data: [], error: null }
  const refusedData = (refusedRows.error ? [] : refusedRows.data || []) as Array<Record<string, any>>
  const tasteRows = [...(marked.data || []), ...(picked.data || []), ...(chosen.data || [])] as Array<Record<string, any>>
  const sources = buildSources({ weekStart: week, series: slugs, rows: (rows.data || []) as Array<Record<string, any>>, tasteRows, relayed: (relayed.data || []) as Array<Record<string, any>>,
    rejected: outcomes.block.rejected.map(r => ({ id: String(r.idea_id || ''), said: (r.said as string | null) ?? null, at: (r.at as string | null) ?? null })), rejectedRows: refusedData })
  // A said idea is a manual content idea and an inspiration card at once (20261118093200_inspiration_said_cards.sql);
  // the idea already read here is the one Sunday counts, so its card is not counted again.
  const listed = ((rows.data || []) as Array<Record<string, any>>).map(r => String(r.id))
  const [inspiration, cues, offday, unvetoed, ticks, rules, audience] = await Promise.all([readInspiration(week, listed), readCues(), readOffdayVerdicts(week), readUnvetoed(week),
    readInstructions(), readTasteRules(), recentAudience(week)])
  // His ticked cards (Ruling, Krish, 2026-11-12: a ticked inspiration card is an instruction that jumps the queue): a
  // Content tick its own run has not turned into an idea yet is owed a place on the board like a routed card.
  const owed = new Set((inspiration.must_cover || []).map((m: { id: string }) => m.id))
  for (const t of ticks.list) {
    if (t.kind !== 'make_piece' || t.state !== 'open' || !t.card || owed.has(t.card)) continue
    owed.add(t.card)
    inspiration.must_cover.push({ id: t.card, what: 'Inspiration card you ticked "Act on this": make it into a piece now', his_words: t.words, endorsed: null, instruction: t.id } as never)
  }
  // The words of the idea each answer was on, so a refusal keys on the subject he saw (idea_checks.py subjects_of).
  const answered = [...new Set(Object.values(outcomes.block).flat().map(r => String(r.idea_id || '')).filter(id => UUID.test(id)))]
  const texts = answered.length ? await supabase.from('content_ideas').select('id,idea').in('id', answered).limit(500) : { data: [], error: null }
  const textOf = new Map(((texts.error ? [] : texts.data) || []).map((r: Record<string, any>) => [String(r.id), String(r.idea || '')]))
  for (const list of Object.values(outcomes.block)) for (const r of list) r.idea = textOf.get(String(r.idea_id || '')) ?? null
  const empty = [...sources.empty, ...(cues.empty ? [cues.empty] : []), ...(offday.empty ? [offday.empty] : []), ...(outcomes.empty ? [outcomes.empty] : []),
    ...(unvetoed.empty ? [unvetoed.empty] : []), ...(ticks.empty ? [ticks.empty] : []), ...(rules.empty ? [rules.empty] : []), ...(audience.empty ? [audience.empty] : [])]
  return { ...sources, empty, inspiration, cues: cues.cues, offday_verdicts: offday.block, outcomes: outcomes.block, unvetoed: unvetoed.list,
    instructions: ticks.list, taste_rules: rules.list, audience: audience.block,
    story_feedback: feedbackIndex((rows.data || []) as Array<Record<string, any>>, audience.block),
    house_rules: IDEA_RULES.map(id => HOUSE_RULES.find(r => r.id === id)).filter(r => r && r.status === 'live').map(r => ({ id: r!.id, name: r!.name, text: r!.text, on: r!.on })) }
}

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i

/** His ticked Inspiration cards that still stand (control-center inspiration_actions; Ruling, Krish, 2026-11-12: a ticked
 *  card is an instruction that jumps the queue: Content means make it into a piece now, Production means use the style
 *  within a week): each with its kind, his words, when it is due, the card and what its own run did. The Sunday run reads
 *  them beside everything else, so an instruction whose run failed or never ran still reaches the board. Never fails the
 *  gather: a table it cannot read is said in `empty`. */
export async function readInstructions(db: { from: typeof supabase.from } = supabase) {
  try {
    const r = await db.from('inspiration_actions').select('id,item_id,kind,words,due_at,state,piece_id,job_state,job_error,created_at')
      .in('state', ['open', 'drafted', 'in_use']).order('created_at', { ascending: false }).limit(50)
    if (r.error) return { list: [] as Instruction[], empty: `instructions: his ticked cards could not be read (${r.error.message})` }
    return { list: ((r.data || []) as Array<Record<string, any>>).map(instructionOf).filter((x): x is Instruction => Boolean(x)), empty: null }
  } catch (e) { return { list: [] as Instruction[], empty: `instructions: his ticked cards could not be read (${(e as Error).message})` } }
}
export interface Instruction { id: string; kind: string; card: string | null; words: string | null; due_at: string | null; state: string; idea: string | null; job: string | null; job_error: string | null; at: string | null }
export function instructionOf(a: Record<string, any>): Instruction | null {
  if (!a || typeof a.id !== 'string' || !UUID.test(a.id)) return null
  const words = typeof a.words === 'string' && a.words.trim() ? a.words.trim().replace(/\s+/g, ' ').slice(0, 600) : null
  return { id: a.id.toLowerCase(), kind: String(a.kind || ''), card: typeof a.item_id === 'string' && UUID.test(a.item_id) ? a.item_id.toLowerCase() : null, words,
    due_at: typeof a.due_at === 'string' ? a.due_at : null, state: String(a.state || ''), idea: typeof a.piece_id === 'string' ? a.piece_id.toLowerCase() : null,
    job: typeof a.job_state === 'string' ? a.job_state : null, job_error: typeof a.job_error === 'string' ? a.job_error.slice(0, 300) : null, at: typeof a.created_at === 'string' ? a.created_at : null }
}

/** The taste rules he approved, Make Your Mind Up's only (taste_profile_form, as _taste.ts reads them for the writers):
 *  form only, how an idea is told and made, never what it is about (the anti-echo rule). The Sunday run writes its ideas
 *  to them; nothing ranks or judges by them. Never fails the gather. */
export async function readTasteRules(db: { from: typeof supabase.from } = supabase) {
  try {
    const r = await db.from('taste_profile_form').select('statement,means,layer,lane,confidence').eq('venture', TASTE_VENTURE).order('confidence', { ascending: false }).limit(40)
    if (r.error) return { list: [] as Array<Record<string, unknown>>, empty: `taste_rules: his approved rules could not be read (${r.error.message})` }
    return { list: ((r.data || []) as Array<Record<string, any>>).filter(x => typeof x.statement === 'string' && x.statement.trim())
      .map(x => ({ statement: String(x.statement).trim(), means: typeof x.means === 'string' ? x.means : null, layer: x.layer ?? null, lane: x.lane ?? null })), empty: null }
  } catch (e) { return { list: [] as Array<Record<string, unknown>>, empty: `taste_rules: his approved rules could not be read (${(e as Error).message})` } }
}

/** What his audience did with each piece published in the eight weeks before the week (F2, 2026-11-29): until now the
 *  Sunday run learnt only from his presses. Counts only, from the GA4 rows Control Center already writes to the shared
 *  database (web_analytics_daily, property mymu, dim_type utm_content, "<content>|<source>|<event>"; its
 *  api/growth/snapshot.ts) and judged as growth-makeyourmindup judges a post (Ruling, Krish, 2026-11-12: posts are
 *  judged by subscribers): sign_up sessions on the post's own utm_content (invariants/ga4.json verified sign_up on
 *  2026-11-12, not a key event, so a sign-up counts the sessions it fired in). A piece's posts carry
 *  utm_content = <piece id>-<cut>-<channel> (docs/GROWTH-HANDOFF.md, "One subscribe route"), so a row belongs to the
 *  piece whose exact id it carries. Scheduled posts use piece-<id>-<channel>. Each piece is counted over its first AUDIENCE_DAYS days from its publish day (UTC).
 *  Unknown is never zero: a piece whose days are not all read, or with no visit recorded on its links (an untracked
 *  post looks the same), carries null and the reason. Never a name, an address or a message. Never fails the gather. */
export const AUDIENCE_WEEKS = 8
export const AUDIENCE_DAYS = 7
export const AUDIENCE_SIGN_UP = 'sign_up'
export interface AudienceCount { sessions: number; sign_ups: number }
export interface AudiencePiece { distributed_on?: string[]; channels?: ChannelEvidence[]; returns?: ReturnEvidence[]; article_visits?: number; id: string; idea: string | null; series: string | null; published_on: string; sessions: number | null; sign_ups: number | null;
  posts: Array<{ post: string } & AudienceCount>; reason: string | null }
export interface AudienceBlock { basis: string; since: string; per_post_rows: { first: string; last: string } | null; pieces: AudiencePiece[];
  counts: { pieces: number; measured: number; unmeasured: number } }
const AUDIENCE_BASIS = `GA4 ${AUDIENCE_SIGN_UP} sessions on each post's own utm_content (<piece id>-<cut>-<channel>) over the piece's first `
  + `${AUDIENCE_DAYS} days, from Control Center's web_analytics_daily (property mymu), as growth-makeyourmindup judges a post by subscribers`

function shiftDay(day: string, days: number): string {
  return new Date(Date.parse(`${day}T00:00:00Z`) + days * 86_400_000).toISOString().slice(0, 10)
}

/** Pure: the audience block from the published pieces, their GA4 rows and the first and last day of per-post rows. */
export function buildAudience(input: { since: string; pieces: Array<Record<string, any>>; rows: Array<Record<string, any>> | null;
  span: { first: string; last: string } | null; rowsError?: string | null }): AudienceBlock {
  const pieces: AudiencePiece[] = []
  for (const p of input.pieces) {
    const id = typeof p.id === 'string' && UUID.test(p.id) ? p.id.toLowerCase() : null
    const day = typeof p.published_at === 'string' ? p.published_at.slice(0, 10) : null
    if (!id || !day || !/^\d{4}-\d{2}-\d{2}$/.test(day)) continue
    const end = shiftDay(day, AUDIENCE_DAYS - 1)
    const base = { id, idea: typeof p.idea === 'string' ? p.idea.trim().replace(/\s+/g, ' ').slice(0, 200) : null,
      series: typeof p.lane_slot === 'string' ? p.lane_slot : null, published_on: day }
    const unknown = (reason: string) => pieces.push({ ...base, sessions: null, sign_ups: null, posts: [], reason })
    if (input.rows === null) { unknown(`the GA4 rows could not be read${input.rowsError ? ` (${input.rowsError})` : ''}`); continue }
    if (!input.span) { unknown('Control Center holds no per-post GA4 rows yet'); continue }
    if (input.span.first > day) { unknown(`the per-post GA4 rows start on ${input.span.first}, after it went out`); continue }
    if (input.span.last < end) { unknown(`its ${AUDIENCE_DAYS} days run to ${end} and the GA4 rows end on ${input.span.last}`); continue }
    // Sessions as growth counts them (ga4.post_window): one figure per day, source and post, the largest of its event rows.
    const sessionsBy = new Map<string, number>(), posts = new Map<string, AudienceCount>()
    let signUps = 0
    for (const r of input.rows) {
      const value = typeof r.dim_value === 'string' ? r.dim_value : ''
      const date = typeof r.metric_date === 'string' ? r.metric_date.slice(0, 10) : ''
      const first = value.indexOf('|'), last = value.lastIndexOf('|')
      if (first < 0 || first === last || date < day || date > end) continue
      const content = value.slice(0, first).toLowerCase(), source = value.slice(first + 1, last), event = value.slice(last + 1)
      const post = postKey(content, id)
      if (!post) continue
      const sessions = Number(r.sessions) || 0
      const mine = posts.get(post) || { sessions: 0, sign_ups: 0 }
      const key = `${date}|${source}|${content}`
      const had = sessionsBy.get(key) ?? 0
      if (sessions > had) { mine.sessions += sessions - had; sessionsBy.set(key, sessions) }
      if (event === AUDIENCE_SIGN_UP) { mine.sign_ups += sessions; signUps += sessions }
      posts.set(post, mine)
    }
    if (![...posts.values()].some(p => p.sessions > 0)) { unknown(`no visit was recorded on its links in its ${AUDIENCE_DAYS} days (an untracked post looks the same)`); continue }
    const list = [...posts.entries()].map(([post, c]) => ({ post, ...c })).sort((a, b) => b.sign_ups - a.sign_ups || b.sessions - a.sessions || a.post.localeCompare(b.post))
    pieces.push({ ...base, sessions: list.reduce((n, x) => n + x.sessions, 0), sign_ups: signUps, posts: list, reason: null })
  }
  pieces.sort((a, b) => (b.sign_ups ?? -1) - (a.sign_ups ?? -1) || b.published_on.localeCompare(a.published_on) || a.id.localeCompare(b.id))
  const measured = pieces.filter(p => p.sign_ups !== null).length
  return { basis: AUDIENCE_BASIS, since: input.since, per_post_rows: input.span, pieces, counts: { pieces: pieces.length, measured, unmeasured: pieces.length - measured } }
}

/** The reads behind `audience`. Never fails the gather: a read that fails is said in `empty`. */
// Share reads across overlapping widget, planning and Home requests. Keep only the last week in memory.
let recent: { week: string; until: number; read: ReturnType<typeof readAudience> } | undefined
function recentAudience(week: string) {
  if (recent?.week === week && recent.until > Date.now()) return recent.read
  const read = readAudience(week)
  recent = { week, read, until: Date.now() + 300_000 }
  void read.then(r => {
    if (recent?.read === read && r.empty && !r.block.pieces.some(p => p.article_visits !== undefined)) recent = undefined
  })
  return read
}

export async function readAudience(week: string, db: { from: typeof supabase.from } = supabase) {
  const since = shiftDay(week, -AUDIENCE_WEEKS * 7)
  const blank = buildAudience({ since, pieces: [], rows: [], span: null })
  try {
    const published = await db.from('content_ideas').select('id,idea,lane_slot,published_at,published_url,scheduled_for,channels:meta->making->channels').not('published_at', 'is', null).is('buried_at', null)
      .gte('published_at', since).lt('published_at', week).order('published_at', { ascending: false }).limit(100)
    if (published.error) return { block: blank, empty: `audience: the published pieces could not be read (${published.error.message})` }
    const list = ((published.data || []) as Array<Record<string, any>>).filter(p => typeof p.id === 'string' && UUID.test(p.id))
    if (!list.length) return { block: blank, empty: `audience: no piece was published in the ${AUDIENCE_WEEKS} weeks before ${week}` }
    if (list.length >= 100) return { block: blank, empty: 'audience: publication history truncated, ranking held neutral' }
    const hasPages = list.some(p => articlePath(p.published_url))
    const perPost = () => db.from('web_analytics_daily').select('metric_date').eq('property', 'mymu').eq('dim_type', 'utm_content')
    const [oldest, newest, rows, articles, daily, cover, returns] = await Promise.all([
      perPost().order('metric_date', { ascending: true }).limit(1),
      perPost().order('metric_date', { ascending: false }).limit(1),
      db.from('web_analytics_daily').select('metric_date,dim_value,sessions').eq('property', 'mymu').eq('dim_type', 'utm_content')
        .gte('metric_date', since).lt('metric_date', week).limit(1000),
      hasPages ? db.from('web_analytics_daily').select('metric_date,dim_value,sessions').eq('property', 'mymu')
        .eq('dim_type', 'landing_page').gte('metric_date', since).lt('metric_date', week).limit(1000) : null,
      hasPages ? db.from('growth_metrics').select('metric_date').eq('metric_key', 'mymu_sessions_1d').eq('source', 'ga4')
        .gte('metric_date', since).lt('metric_date', week).limit(100) : null,
      db.from('mym_site_counts').select('day,event,from_door,src,n').gte('day', since).lt('day', week).limit(1000),
      db.from('web_analytics_daily').select('metric_date,dim_value,sessions,users,captured_at').eq('property','mymu')
        .eq('dim_type','story_return').gte('metric_date', since).lt('metric_date', week).limit(1000),
    ])
    const failed = oldest.error || newest.error || rows.error || ((rows.data || []).length >= 1000 ? { message: 'incomplete post history' } : null)
    const firstDay = (oldest.data as Array<Record<string, any>> | null)?.[0]?.metric_date, lastDay = (newest.data as Array<Record<string, any>> | null)?.[0]?.metric_date
    const span = !failed && typeof firstDay === 'string' && typeof lastDay === 'string' ? { first: firstDay.slice(0, 10), last: lastDay.slice(0, 10) } : null
    const block = buildAudience({ since, pieces: list, rows: failed ? null : (rows.data || []) as Array<Record<string, any>>, span, rowsError: failed ? failed.message : null })
    if (articles && daily && !articles.error && !daily.error && articles.data && daily.data && articles.data.length < 1000) {
      attachLandings(block, list, articles.data, daily.data)
    }
    const complete = (r: { data: unknown[] | null; error: unknown } | undefined) =>
      r && !r.error && Array.isArray(r.data) && r.data.length < 1000 ? r.data as Array<Record<string, any>> : []
    attachChannels(block, list, complete(cover), complete(returns))
    const incomplete = [cover, returns].some(r => r?.error || (r?.data?.length ?? 0) >= 1000)
    const empty = failed ? `audience: the GA4 rows could not be read (${failed.message}); per-post sign-ups are unknown this week`
      : !span ? 'audience: Control Center holds no per-post GA4 rows for makeyourmindup yet; per-post sign-ups are unknown'
        : incomplete ? 'audience: cover or return evidence incomplete' : hasPages && (articles?.error || daily?.error || (articles?.data?.length ?? 0) >= 1000) ? 'audience: article visits incomplete' : null
    return { block, empty }
  } catch (e) {
    return { block: blank, empty: `audience: could not be read (${String((e as Error).message || 'unknown error').slice(0, 160)})` }
  }
}

/** The live house rules the ideas are held to, read by the Sunday run as the judges and writers read them: BIG_PICTURE
 *  (a week's headline is evidence inside the bigger story, never the story) and STORY_ARC (open on one clear question,
 *  in plain words). Both are his rules already (the ideas quality plan, item 7). */
export const IDEA_RULES = ['BIG_PICTURE', 'STORY_ARC'] as const

/** The refused subjects he gave back (a veto line's "Offer it again" press, queue/veto-<subject>, his alone): the
 *  latest press on each, from this week's board and the eight before. Never fails the gather. */
export async function readUnvetoed(week: string, db: { from: typeof supabase.from } = supabase) {
  try {
    const weeks = [week, ...offdayWeeksBefore(week)]
    const res = await db.from('board_documents').select('week,doc_id,body,updated_by,updated_at').eq('collection', 'queue').like('doc_id', 'veto-%')
      .in('week', weeks).limit(500)
    if (res.error) throw new Error(res.error.message)
    const list = ((res.data || []) as Array<Record<string, any>>)
      .filter(r => r.updated_by === 'Krish' && r.body && typeof r.body.unveto === 'string' && r.body.unveto.trim())
      .map(r => ({ subject: String(r.body.unveto).trim(), at: String(r.body.at || r.updated_at || ''), week: String(r.week).slice(0, 10) }))
      .sort((a, b) => b.at.localeCompare(a.at))
    return { list, empty: null }
  } catch (e) {
    return { list: [] as Array<{ subject: string; at: string; week: string }>, empty: `the subjects he gave back could not be read (${String((e as Error).message || 'unknown error').slice(0, 160)}); every refusal stands this week` }
  }
}

/** His answers on the ideas boards of the eight weeks before this one (the ideas gate, idea_outcomes; Krish,
 *  2026-11-11: "filed away for later, rejected and learnt from, saved as a trend for a wider piece, improved for a future
 *  piece cue"): the latest answer on each idea, grouped by outcome, his words verbatim. The next ideas run offers a
 *  filed idea again where it fits, never offers a rejected one again and learns from his reason, gathers trends by the
 *  name he gave them, and carries an improve note into that idea's pitch. Approvals are the publish board's, not here.
 *  Never fails the gather: a table not applied yet, or a failed read, is said in `empty`. */
export async function readOutcomes(week: string, db: { from: typeof supabase.from } = supabase) {
  const since = new Date(Date.parse(`${week}T00:00:00Z`) - 56 * 86_400_000).toISOString().slice(0, 10)
  const block: Record<'filed' | 'rejected' | 'trend' | 'improved', Array<Record<string, unknown>>> = { filed: [], rejected: [], trend: [], improved: [] }
  try {
    const res = await db.from('idea_outcomes').select('week,day,date,idea_id,option_ref,doc,outcome,words,shown,decided_at,id')
      .gte('week', since).lt('week', week).order('decided_at', { ascending: false }).order('id', { ascending: false }).limit(2000)
    if (res.error) throw new Error(res.error.message)
    const seen = new Set<string>()
    for (const r of (res.data || []) as Array<Record<string, unknown>>) {
      const key = `${String(r.week).slice(0, 10)}/${r.doc}`
      if (seen.has(key)) continue
      seen.add(key)
      const o = String(r.outcome)
      if (o === 'filed' || o === 'rejected' || o === 'trend' || o === 'improved') {
        // doc and shown: which press on which board, and the off-day words he answered, so the next run can tell a
        // return and the subject he refused (idea_checks.py).
        block[o].push({ week: String(r.week).slice(0, 10), day: r.day, idea_id: r.idea_id, option: r.option_ref ?? null, said: r.words ?? null, at: r.decided_at,
          doc: r.doc ?? null, shown: r.shown ?? null })
      }
    }
    return { block, empty: null }
  } catch (e) {
    return { block, empty: `his answers on the ideas board could not be read (${String((e as Error).message || 'unknown error').slice(0, 160)}); this slate is made without them` }
  }
}

/** His verdicts on the last weeks' off-day options (_offdayVerdicts.ts): what Sunday learns from. Never fails the
 *  gather: a failed read is said in `empty`. */
async function readOffdayVerdicts(week: string) {
  try {
    const res = await supabase.from('board_documents').select('week,doc_id,body').eq('collection', 'queue').like('doc_id', 'off-%')
      .in('week', offdayWeeksBefore(week)).limit(2000)
    if (res.error) throw new Error(res.error.message)
    return { block: buildOffdayVerdicts((res.data || []) as Array<Record<string, unknown>>), empty: null }
  } catch (e) {
    return { block: buildOffdayVerdicts([]), empty: `his off-day verdicts could not be read (${String((e as Error).message || 'unknown error').slice(0, 160)}); Sunday's off-day options are made without them` }
  }
}

/** His open feedback cues (_feedbackCues.ts), Make Your Mind Up's only (TASTE_VENTURE): a cue another venture's
 *  session filed is that venture's. Never fails the gather: a table not applied yet, or a failed read, is said in
 *  `empty` and Sunday carries on. */
async function readCues() {
  try {
    const res = await supabase.from('feedback_cues').select(CUE_COLS).eq('venture', TASTE_VENTURE).eq('status', 'open').order('said_at', { ascending: true }).limit(1000)
    return cuesFrom({ data: (res.data || null) as Array<Record<string, any>> | null, error: res.error })
  } catch (e) {
    return cuesFrom({ data: null, error: { message: (e as Error).message } })
  }
}

const INSPO_COLS = 'id,name,folder,lane,kind,facets,why_here,route,routes,why_like,why_like_source,would_do,note_for_claude,answered_at,answered_by,dismissed_at,created_at,piece_id,auto_tags,confirmed_tags,transcript'

/** Inspiration House and content-watcher (_inspirationSources.ts). A table that cannot be read fails the gather
 *  loudly: Sunday must never look complete while his routed cards are missing (Krish, 2026-10-24). */
async function readInspiration(week: string, listed: string[] = []) {
  const recentSince = new Date(Date.parse(`${week}T00:00:00Z`) - RECENT_DAYS * 86_400_000).toISOString().slice(0, 10)
  const feedSince = new Date(Date.parse(`${week}T00:00:00Z`) - (FEED_DAYS + 9) * 86_400_000).toISOString()
  const lookalikeSince = new Date(Date.parse(`${week}T00:00:00Z`) - (LOOKALIKE_FEED_DAYS + 9) * 86_400_000).toISOString()
  const correctionsSince = new Date(Date.parse(`${week}T00:00:00Z`) - (CORRECTION_DAYS + 9) * 86_400_000).toISOString()
  const [items, routed, asked, recent, waiting, reads, moves, claims, feed, corrections, hindsight] = await Promise.all([
    // The newest 500 loose cards: a reference set's files (facets.collection, a bulk study of thumbnails) are for making,
    // not story sources, and would crowd the window. A file in one he wrote on still arrives through `asked` below.
    supabase.from('inspiration_items').select(INSPO_COLS).is('facets->collection', null).order('created_at', { ascending: false }).limit(500),
    // Every card he routed to Make a piece, however old: the newest 500 above could leave one out of must_cover.
    supabase.from('inspiration_items').select(INSPO_COLS).or('route.eq.make_piece,routes.cs.{make_piece}').is('piece_id', null).limit(1000),
    // Every card he typed words on, dismissed or routed included (asks, Krish 2026-10-31); buildAsks keeps the ASK_DAYS window.
    supabase.from('inspiration_items').select(INSPO_COLS).or('why_here.not.is.null,why_like_source.eq.typed,would_do.not.is.null')
      .order('created_at', { ascending: false }).limit(1000),
    // Pieces scheduled in the RECENT_DAYS before the week, for the no-repeat check (board_feed.py cover).
    supabase.from('content_ideas').select('id,idea,state,lane_slot,scheduled_for,published_at,meta').in('state', PICKED_STATES).is('buried_at', null)
      .gte('scheduled_for', recentSince).lt('scheduled_for', week).limit(200),
    // And every piece he recorded that has not gone out, however long ago (buildRecent marks it `waiting`).
    supabase.from('content_ideas').select('id,idea,state,lane_slot,scheduled_for,published_at,meta').in('state', PICKED_STATES).is('buried_at', null)
      .not('meta->takes_in', 'is', null).is('published_at', null).lt('scheduled_for', week).limit(200),
    supabase.from('content_reads').select('id,sha256,source_url,platform,shape,read_md,created_at').order('created_at', { ascending: false }).limit(60),
    supabase.from('creator_moves').select('id,creator_slug,post_url,why_it_works,krish_angle,content_idea_id,created_at').order('created_at', { ascending: false }).limit(20),
    // The ledger's claims and the answers they quote are Make Your Mind Up's only (TASTE_VENTURE).
    supabase.from('taste_claims').select('id,layer,kind,status,statement,krish,krish_source_id,support_n').eq('venture', TASTE_VENTURE)
      .in('status', ['candidate', 'proposed']).order('updated_at', { ascending: false }).limit(100),
    // The ideas quality plan, item 9: the feed's posts (the run is a week before its Monday, so FEED_DAYS back from the
    // run), his corrections from sessions, and his hindsight scores. Each is help, never a gate: a failed read is said.
    // One read of the feed covers LOOKALIKE_FEED_DAYS, the lookalike step's fallback (Krish, 2026-11-16); splitFeed
    // keeps `feed` to FEED_DAYS as before.
    supabase.from('taste_evidence').select('title,excerpt,meta,occurred_at').eq('venture', TASTE_VENTURE).eq('source', 'drive_cold')
      .like('source_ref', 'instagram:%').gte('occurred_at', lookalikeSince).order('occurred_at', { ascending: false }).limit(600),
    supabase.from('taste_evidence').select('title,excerpt,meta,occurred_at,withdrawn_at').eq('venture', TASTE_VENTURE).eq('source', 'session_report')
      .gte('occurred_at', correctionsSince).order('occurred_at', { ascending: false }).limit(200),
    supabase.from('piece_scores_current').select('piece_id,basis,narrative,production,note,scored_at').eq('basis', 'hindsight')
      .order('scored_at', { ascending: false }).limit(60),
  ])
  const failed = items.error || routed.error || asked.error || recent.error || waiting.error || reads.error || moves.error || claims.error
  if (failed) throw new Error(`inspiration: ${failed.message}`)
  const split = feed.error ? { feed: [], lookalike: [] } : splitFeed((feed.data || []) as Array<Record<string, any>>, feedSince)
  const extra = {
    feed: split.feed,
    lookalike_feed: split.lookalike,
    corrections: corrections.error ? [] : buildCorrections((corrections.data || []) as Array<Record<string, any>>),
    hindsight: hindsight.error ? [] : buildHindsight((hindsight.data || []) as Array<Record<string, any>>),
    unread: [feed.error && 'feed', corrections.error && 'corrections', hindsight.error && 'hindsight'].filter(Boolean),
  }
  // A claim keeps its quote while the answer it quotes is withdrawn; it is his words only while that answer stands.
  const quoted = [...new Set((claims.data || []).map((c: Record<string, any>) => c.krish_source_id).filter(Boolean))] as string[]
  const standing = quoted.length
    ? await supabase.from('taste_evidence').select('id').eq('venture', TASTE_VENTURE).in('id', quoted).is('withdrawn_at', null)
    : { data: [], error: null }
  if (standing.error) throw new Error(`inspiration: ${standing.error.message}`)
  const seen = new Set((items.data || []).map((r: Record<string, any>) => r.id))
  const all = [...(items.data || [])] as Array<Record<string, any>>
  for (const r of [...(routed.data || []), ...(asked.data || [])] as Array<Record<string, any>>) if (!seen.has(r.id)) { seen.add(r.id); all.push(r) }
  const block = buildInspiration({ weekStart: week, items: all as Array<Record<string, any>>,
    reads: (reads.data || []) as Array<Record<string, any>>, moves: (moves.data || []) as Array<Record<string, any>>,
    claims: (claims.data || []) as Array<Record<string, any>>, listedIdeas: listed, recentPieces: [...(recent.data || []), ...(waiting.data || [])] as Array<Record<string, any>>,
    quotesStanding: (standing.data || []).map((r: Record<string, any>) => String(r.id)) })
  return { ...block, ...extra, counts: { ...block.counts, feed: extra.feed.length, lookalike_feed: extra.lookalike_feed.length, corrections: extra.corrections.length, hindsight: extra.hindsight.length } }
}
