import type { VercelRequest, VercelResponse } from '@vercel/node'
import { guardOperatorOrCron } from '../../api/_auth.js'
import { supabase } from '../../api/_supabase.js'
import { salvage, snapshotFaults } from './snapshot.js'
import { latest, discover, markets, pieces, save } from './store.js'
import { writeEdition, MIN_ITEMS, MAX_ITEMS } from './editorial.js'
import { carryForward } from './carry.js'
import { recordHub, type HubLedger } from './observe.js'
import { announceEdition } from './announce.js'
import { buildMarkets } from './markets.js'
import { chooseImage, wikiClient } from './wiki.js'
import { isoDay, sectors, optional, type Attention, type Snapshot } from './types.js'
import { pieceQuestions } from './pieceQuestions.js'
import { weekCards } from './weekCards.js'
import { pieceVoices, storyVoices } from './voices.js'
import { meterScope, OWN_ALLOWANCES } from '../../api/_meter.js'
import { RADAR_LANE, radarLane, readRadarMoves } from '../radar.js'

type Mode = 'daily' | 'prices'

export async function refresh(mode: Mode, now: number) {
  const date = isoDay(now)
  const stored = await latest()
  const previous = stored?.snapshot
  if (mode === 'daily' && previous?.edition_date === date) return { skipped: 'already published' }
  if (mode === 'prices' && !previous) throw Error('edition_missing')
  const claim = await supabase.rpc('hub_claim_run',{ run_day: date, run_mode: mode })
  if (claim.error) throw Error('lease_unavailable')
  if (!claim.data) {
    const state = await supabase.from('hub_runs').select('complete,attempts,lease_until').eq('day',date).eq('mode',mode).single()
    if (state.error || (!state.data.complete && Date.parse(state.data.lease_until) <= now)) throw Error('attempts_exhausted')
    return { skipped: state.data.complete ? 'already complete' : 'run in progress' }
  }

  const readMarket = () => optional('market stage',null,() => markets(now,previous?.ticker))
  const generated_at = new Date(now).toISOString()
  let stages: Record<string, number> | undefined
  let ledger: HubLedger | undefined
  let snapshot: Snapshot
  if (mode === 'prices') {
    const market = await readMarket()
    if (!market?.fresh) throw Error('prices_unavailable')
    // What people are saying: the afternoon run fills any story or piece still without quotes (voices.ts), so an
    // edition made before a video drew comments picks them up the same day.
    const scope = { pieceId: null, runId: (OWN_ALLOWANCES.hub?.run_prefix ?? 'hub-edition-') + date }
    const voicedItems = await optional('voices', previous.items, () => meterScope(scope, () => storyVoices(previous.items)))
    const piece_voices = await optional('piece voices', previous.piece_voices ?? {}, () => meterScope(scope, () => pieceVoices(previous.piece_voices)))
    snapshot = { ...previous, generated_at, ticker: market.ticker, items: voicedItems, piece_voices,
      subsectors: previous.subsectors.map(s => ({ ...s, index: market.indexes[s.key] })) }
  } else {
    const [market, catalogue, edition] = await Promise.all([
      readMarket(), optional('catalogue',previous?.pieces || [],pieces),
      optional('editorial stage',{ drafts: [], trends: [] },() => discover(now).then(rows => writeEdition(rows,now)),['editorial_budget_unavailable']),
    ])
    const { drafts } = edition
    // Big tech moves (Ruling, Krish, 2026-12-17): the AI observatory's radar fills its own lane, primary sources only,
    // the source's own words, no model (lib/radar.ts). An unread radar leaves the lane out, never the edition.
    const moves = await optional('radar lane', null, () => readRadarMoves(supabase,
      new Date(now - RADAR_LANE.hours * 3_600_000).toISOString(), new Date(now).toISOString(), RADAR_LANE.max_tier).then(m => radarLane(m, date)))
    const trends = moves ? [...edition.trends, moves] : edition.trends
    const funnel = 'funnel' in edition ? edition.funnel : undefined
    ledger = 'ledger' in edition ? edition.ledger : undefined
    // A thin day still refreshes: the week's stories carry forward to fill each industry and reach MIN_ITEMS (carry.ts;
    // Ruling, Krish, 2026-12-04). A day with no fresh story at all keeps the previous edition.
    const carried = drafts.length ? carryForward(previous?.items ?? [], drafts.map(d => d.item), date, MAX_ITEMS - drafts.length) : []
    if (!drafts.length || drafts.length + carried.length < MIN_ITEMS) {
      // Nothing is printed, so nothing on the record is surfaced: every candidate is kept, withdrawn (observe.ts).
      const record = ledger ? await recordHub(ledger, date, { withdraw: 'edition_thin' }) : null
      throw Object.assign(Error('insufficient_verified_stories'), { funnel: funnel && record ? { ...funnel, ...record } : funnel })
    }
    stages = funnel
    const wiki = wikiClient(now + 580_000)
    const pictured = [...await Promise.all(drafts.map(async (d,i) => ({ ...d.item, image: await chooseImage(d,i,wiki.image) }))), ...carried]
    // What people are saying: public comments on each story, word for word, picked by number (voices.ts).
    const items = await optional('voices', pictured,
      () => meterScope({ pieceId: null, runId: (OWN_ALLOWANCES.hub?.run_prefix ?? 'hub-edition-') + date }, () => storyVoices(pictured)))
    const entities = new Map(drafts.flatMap(d => [...d.people,...d.organisations]).map(e => [e.wiki_title.replace(/_/g,' ').toLowerCase(),e]))
    const attention: Attention[] = []
    for (const entity of entities.values()) {
      const current = await optional('pageviews ' + entity.wiki_title,null,() => wiki.attention(entity,now))
      const entry = current || previous?.attention.find(a => a.wiki_title === entity.wiki_title)
      if (entry) attention.push(entry)
      else console.warn('hub pageviews missing',entity.wiki_title)
    }
    // Each of the publication's own pieces carries a question to sit with, written once and carried forward.
    const piece_questions = await optional('piece questions', previous?.piece_questions ?? {},
      () => meterScope({ pieceId: null, runId: (OWN_ALLOWANCES.hub?.run_prefix ?? 'hub-edition-') + date }, () => pieceQuestions(previous?.piece_questions)))
    // What this week means for you: a card per industry, carried forward and rewritten only when a story with more to
    // do with money replaces it (weekCards.ts; Krish, 2026-12-03).
    const week_cards = await optional('week cards', previous?.week_cards ?? [],
      () => meterScope({ pieceId: null, runId: (OWN_ALLOWANCES.hub?.run_prefix ?? 'hub-edition-') + date }, () => weekCards(items, previous?.week_cards, date)))
    const piece_voices = await optional('piece voices', previous?.piece_voices ?? {},
      () => meterScope({ pieceId: null, runId: (OWN_ALLOWANCES.hub?.run_prefix ?? 'hub-edition-') + date }, () => pieceVoices(previous?.piece_voices)))
    const fallback = buildMarkets(now,[],{})
    snapshot = { ok: true, version: 1, generated_at, edition_date: date, items, attention, pieces: catalogue, trends, piece_questions, piece_voices, week_cards,
      ticker: market?.ticker ?? previous?.ticker ?? fallback.ticker,
      subsectors: sectors.map(({ key,label,line }) => ({ key,label,line,story_count: items.filter(i => i.subsector === key).length,
        index: market?.indexes[key] ?? previous?.subsectors.find(s => s.key === key)?.index ?? fallback.indexes[key] })) }
  }

  snapshot = salvage(snapshot)
  const faults = snapshotFaults(snapshot)
  if (faults) throw Object.assign(Error('invalid_snapshot'), { faults })
  await save(snapshot,mode === 'prices' ? stored.revision : undefined)
  // The edition went out, so its record can say what was printed. It never fails the run; a failure is a count.
  if (ledger) stages = { ...(stages || {}), ...await recordHub(ledger, date) }
  const finished = await supabase.from('hub_runs').update({ complete: true }).eq('day',date).eq('mode',mode)
  if (finished.error) throw Error('run_record_failed')
  const summary = { edition_date: snapshot.edition_date, items: snapshot.items.length, stocks: Object.keys(snapshot.ticker.stocks).length }
  return mode === 'daily' ? { ...stages, ...summary, indexnow: await announceEdition() } : summary
}

export function cron(mode: Mode) {
  return async (req: VercelRequest, res: VercelResponse) => {
    if (guardOperatorOrCron(req,res,['GET'])) return
    try { return res.status(200).json({ ok: true, ...await refresh(mode,Date.now()) }) }
    catch (err) {
      const reason = err instanceof Error && /^[a-z_]+$/.test(err.message) ? err.message : 'hub_stage_failed'
      console.error('hub',mode,reason)
      // The stage counts ride on the failure too, so the run record says where a thin day thinned.
      const funnel = (err as { funnel?: Record<string, number> } | null)?.funnel
      const faults = (err as { faults?: string } | null)?.faults
      return res.status(503).json({ ok: false, error: faults ? `${reason} at ${faults}` : reason, ...(funnel || {}) })
    }
  }
}
