import type { VercelRequest, VercelResponse } from '@vercel/node'
import { guardBearerExport } from '../_auth.js'
import { callClaude, corpusForChannel, loadCorpus, loadVoiceBlock, robustJson } from '../_content.js'
import {
  EDITORIAL_RADAR_GENERATOR_REVISION,
  buildEditorialLensSystemPrompt,
  buildEditorialLensUserPrompt,
  editorialSignalHash,
  isUnjudged,
  parseEditorialLensResponse,
  unjudged,
  type EditorialSeries,
  type EditorialSignalV2,
} from '../_editorialRadar.js'
import { SYNTHESIS_MODEL } from '../_models.js'
import { supabase } from '../_supabase.js'
import { buildSignalSummary, forbiddenTermsFor, buildProductFor, type BuildMeta } from '../_buildSignals.js'
import { aeoSignalSummary, isEditorialAeoSubject, type AeoSignalRow } from '../_aeo.js'
import { withContentRun } from '../_runs.js'
import { inBatches } from './_batches.js'

type JsonRecord = Record<string, unknown>

interface PoolIdeaRow {
  id: string
  idea: string
  thesis: string | null
  source_type: string
  source_url: string | null
  source_captured_at: string | null
  created_at: string
  updated_at: string
  meta: JsonRecord | null
}

const MAX_SIGNALS = 20

// How many signals go into one lens call, and what that call is allowed to
// spend answering.
//
// One call for all 20 was the bug. Each opportunity is roughly twenty fields,
// several of them free text, plus a nine-field growth object: call it 450
// output tokens each, so 20 of them need about 9,000 before adaptive thinking
// takes its share of the same budget. max_tokens was 8,000. Every response
// truncated mid-JSON, robustJson returned null, and all 20 signals fell through
// to a fabricated rejection. It never once succeeded, on either lens.
//
// Five per call fits inside 12,000 with room for thinking. It costs four calls
// per lens where there was one, which is the correct trade against a job that
// cost two calls and produced nothing usable.
const LENS_BATCH = 5
const LENS_MAX_TOKENS = 12_000
const LOOKBACK_HOURS = 96
const REUSE_HOURS = 20
/** The neutral source types the radar judges. A pool headline is the news
 *  corpus; a build signal is one of Krish's own build weeks
 *  (api/discover-build-signals.ts); an AEO signal is one article the weekly
 *  answer-engine research recommends (api/aeo/ingest.ts), carrying its target
 *  query and evidence in meta.aeo. All get the same two independent readings;
 *  only the build carries extra rules, see api/_editorialRadar.ts. */
const RADAR_SOURCE_TYPES = ['pool_headline', 'build_signal', 'aeo_signal'] as const
/** Build rows are few and live 21 days (SIGNAL_TTL_DAYS in
 *  api/_buildSignals.ts), so they stay judgeable for longer than a rolling
 *  headline: the Saturday ingest must still be in view for every refresh
 *  until it expires. */
const BUILD_LOOKBACK_HOURS = 24 * 21

function asRecord(value: unknown): JsonRecord {
  return value && typeof value === 'object' && !Array.isArray(value) ? value as JsonRecord : {}
}

function sourceUrls(row: PoolIdeaRow): string[] {
  const pool = asRecord(asRecord(row.meta).pool)
  const candidates = [row.source_url, ...(Array.isArray(pool.source_urls) ? pool.source_urls : [])]
  return [...new Set(candidates.filter((value): value is string => {
    if (typeof value !== 'string') return false
    try {
      const url = new URL(value)
      return url.protocol === 'https:' || url.protocol === 'http:'
    } catch { return false }
  }))]
}

function buildMetaOf(row: PoolIdeaRow): BuildMeta | null {
  if (row.source_type !== 'build_signal') return null
  const meta = asRecord(row.meta)
  const build = asRecord(meta.build)
  return typeof build.repo === 'string' && typeof build.public_name === 'string' ? build as unknown as BuildMeta : null
}

function aeoMetaOf(row: PoolIdeaRow): AeoSignalRow['meta']['aeo'] | null {
  if (row.source_type !== 'aeo_signal') return null
  const meta = asRecord(row.meta)
  const aeo = asRecord(meta.aeo)
  return typeof aeo.target_query === 'string' && typeof aeo.subject_slug === 'string' ? aeo as unknown as AeoSignalRow['meta']['aeo'] : null
}

function toSignal(row: PoolIdeaRow): EditorialSignalV2 {
  const aeo = aeoMetaOf(row)
  if (aeo) {
    // An AEO recommendation: the piece is written to win one question. The
    // lens reads the question, the angle and the measured evidence; there
    // are no source URLs because the evidence is the engines' own answers.
    return {
      id: row.id,
      title: row.idea,
      summary: aeoSignalSummary(aeo, row.thesis || row.idea),
      occurred_at: row.source_captured_at || row.created_at,
      source_urls: [],
      corroboration: Math.max(1, aeo.evidence.length),
      category: 'aeo_research',
    }
  }
  const build = buildMetaOf(row)
  if (build) {
    const product = buildProductFor(build.repo)
    const urls = [row.source_url, ...build.prs.map(p => p.url)].filter((u): u is string => typeof u === 'string' && /^https?:\/\//.test(u))
    return {
      id: row.id,
      title: row.idea,
      summary: buildSignalSummary(build),
      occurred_at: row.source_captured_at || row.created_at,
      source_urls: [...new Set(urls)],
      corroboration: Math.max(1, build.commit_count || 0),
      category: 'mindmake_build',
      build: {
        public_name: product.public_name,
        role: product.role,
        mode: product.mode,
        never_reveal: product.never_reveal,
        forbidden_terms: forbiddenTermsFor(product),
      },
    }
  }
  const pool = asRecord(asRecord(row.meta).pool)
  return {
    id: row.id,
    title: row.idea,
    summary: row.thesis || row.idea,
    occurred_at: row.source_captured_at || row.created_at,
    source_urls: sourceUrls(row),
    corroboration: Number.isFinite(pool.source_count) ? Math.max(0, Math.round(Number(pool.source_count))) : sourceUrls(row).length,
    category: typeof pool.category === 'string' ? pool.category : 'ai_native',
  }
}

function needsRefresh(row: PoolIdeaRow, signal: EditorialSignalV2, now: Date): boolean {
  const radar = asRecord(asRecord(row.meta).editorial_radar)
  if (radar.generator_revision !== EDITORIAL_RADAR_GENERATOR_REVISION) return true
  if (radar.source_hash !== editorialSignalHash(signal)) return true
  // A lens that did not answer is not a result to reuse. Without this the 20
  // hour window cached the failure, so a signal the model never saw stayed
  // marked as judged until its source hash changed, which for a headline is
  // never. That is how 35 ideas came to be permanently no_angle on both lenses.
  const lenses = asRecord(radar.lenses)
  if (isUnjudged(lenses.money_of_ai) || isUnjudged(lenses.built_with_ai)) return true
  const generated = typeof radar.generated_at === 'string' ? Date.parse(radar.generated_at) : Number.NaN
  return !Number.isFinite(generated) || now.getTime() - generated >= REUSE_HOURS * 3_600_000
}

type LensAnswer = ReturnType<typeof parseEditorialLensResponse>

/** One lens over one batch of at most LENS_BATCH signals. */
async function runLens(series: EditorialSeries, signals: EditorialSignalV2[], voice: string, corpus: string, timeoutMs: number): Promise<LensAnswer> {
  const hasBuild = signals.some((signal) => Boolean(signal.build))
  try {
    const raw = await callClaude({
      agent: `editorial-radar-${series}`,
      model: SYNTHESIS_MODEL,
      maxTokens: LENS_MAX_TOKENS,
      think: true,
      timeoutMs,
      system: buildEditorialLensSystemPrompt(series, voice, corpusForChannel(corpus, series), hasBuild),
      user: buildEditorialLensUserPrompt(signals),
    })
    return parseEditorialLensResponse(robustJson(raw), series, signals)
  } catch (error) {
    // One bad batch must not cost the other three. The signals in it come
    // back as unjudged, which the next run retries, rather than as
    // rejections nobody would ever revisit.
    console.error(`editorial radar batch failed (${series})`, error)
    return signals.map((signal) => unjudged(signal, series, `The lens call failed: ${String((error as Error)?.message || error).slice(0, 200)}`))
  }
}

async function handler(req: VercelRequest, res: VercelResponse) {
  if (guardBearerExport(req, res, 'CRON_SECRET', ['GET'])) return
  const now = new Date()
  const since = new Date(now.getTime() - LOOKBACK_HOURS * 3_600_000).toISOString()
  const buildSince = new Date(now.getTime() - BUILD_LOOKBACK_HOURS * 3_600_000).toISOString()
  try {
    // Two reads, not one: a single ordered read capped at N would let a busy
    // news week push last Saturday's build rows, or Sunday's AEO rows, past
    // the cap. Both owned sources are few and live 21 days.
    const [headlines, builds] = await Promise.all([
      supabase
        .from('content_ideas')
        .select('id,idea,thesis,source_type,source_url,source_captured_at,created_at,updated_at,meta')
        .eq('source_type', RADAR_SOURCE_TYPES[0])
        .gte('source_captured_at', since)
        .order('source_captured_at', { ascending: false, nullsFirst: false })
        .limit(50),
      supabase
        .from('content_ideas')
        .select('id,idea,thesis,source_type,source_url,source_captured_at,created_at,updated_at,meta')
        .in('source_type', [RADAR_SOURCE_TYPES[1], RADAR_SOURCE_TYPES[2]])
        .is('parent_idea_id', null)
        .is('buried_at', null)
        .gte('source_captured_at', buildSince)
        .order('source_captured_at', { ascending: false, nullsFirst: false })
        .limit(16),
    ])
    if (headlines.error) throw new Error(`content_opportunity_read_failed:${headlines.error.message}`)
    if (builds.error) throw new Error(`content_opportunity_read_failed:${builds.error.message}`)

    // Builds first: they are few, owned, and the reason the solo variant exists.
    //
    // AEO rows are filtered by subject on the way in. `aeo_signal` is a radar
    // source type, so before this every venture's answer-engine copy was judged
    // for The Money of AI and Built with AI: the editorial review queue filled
    // with fractional-exec directory recommendations. A subject qualifies only
    // by appearing on EDITORIAL_AEO_SUBJECTS, which is empty until Krish puts
    // something in it. Historic rows written before the lane fix are caught by
    // the same check, so this does not depend on a backfill.
    const rows = [...((builds.data || []) as PoolIdeaRow[]), ...((headlines.data || []) as PoolIdeaRow[])]
      .filter((row) => {
        if (row.source_type !== 'aeo_signal') return true
        const aeo = asRecord(asRecord(row.meta).aeo)
        return isEditorialAeoSubject(typeof aeo.subject_slug === 'string' ? aeo.subject_slug : null)
      })
    const selected = rows
      .map((row) => ({ row, signal: toSignal(row) }))
      .filter(({ row, signal }) => needsRefresh(row, signal, now))
      .slice(0, MAX_SIGNALS)
    if (!selected.length) return res.status(200).json({ ok: true, refreshed: 0, skipped: rows.length, reason: 'all_current' })

    const [voice, corpus] = await Promise.all([loadVoiceBlock(), loadCorpus()])
    const money: LensAnswer = []
    const built: LensAnswer = []
    let refreshed = 0
    let conflicted = 0
    const { deferred } = await inBatches(selected, {
      size: LENS_BATCH,
      startedAt: now.getTime(),
      judge: async (batch, timeoutMs) => {
        const signals = batch.map(({ signal }) => signal)
        const [moneyBatch, builtBatch] = await Promise.all([
          runLens('money_of_ai', signals, voice, corpus, timeoutMs),
          runLens('built_with_ai', signals, voice, corpus, timeoutMs),
        ])
        return { moneyBatch, builtBatch }
      },
      save: async (batch, { moneyBatch, builtBatch }) => {
        money.push(...moneyBatch)
        built.push(...builtBatch)
        for (const { row, signal } of batch) {
          const nextMeta = {
            ...asRecord(row.meta),
            editorial_radar: {
              schema_version: 2,
              generator_revision: EDITORIAL_RADAR_GENERATOR_REVISION,
              generated_at: now.toISOString(),
              source_hash: editorialSignalHash(signal),
              lenses: {
                money_of_ai: moneyBatch.find((item) => item.signal_id === signal.id),
                built_with_ai: builtBatch.find((item) => item.signal_id === signal.id),
              },
            },
          }
          const update = await supabase.from('content_ideas').update({ meta: nextMeta }).eq('id', row.id).eq('updated_at', row.updated_at).select('id')
          if (update.error) throw new Error(`content_opportunity_write_failed:${update.error.message}`)
          if ((update.data || []).length === 1) refreshed += 1
          else conflicted += 1
        }
      },
    })

    return res.status(200).json({
      ok: true,
      schema_version: 2,
      generated_at: now.toISOString(),
      considered: rows.length,
      refreshed,
      conflicted,
      // Signals the clock left for the next run: never judged, never paid for.
      deferred: deferred.length,
      eligible: {
        money_of_ai: money.filter((item) => item.status === 'eligible').length,
        built_with_ai: built.filter((item) => item.status === 'eligible').length,
      },
      near_miss: {
        money_of_ai: money.filter((item) => item.status === 'near_miss').length,
        built_with_ai: built.filter((item) => item.status === 'near_miss').length,
      },
      // Surfaced deliberately. A lens that answers for nothing used to look
      // identical in this payload to a lens that rejected everything, so the
      // job reported ok while writing fabricated rejections for months.
      unjudged: {
        money_of_ai: money.filter((item) => item.status === 'unjudged').length,
        built_with_ai: built.filter((item) => item.status === 'unjudged').length,
      },
      ...(money.every((item) => item.status === 'unjudged') || built.every((item) => item.status === 'unjudged')
        ? { alarm: 'a lens answered for no signal at all: check max_tokens against the batch size before trusting any verdict from this run' }
        : {}),
    })
  } catch (error) {
    console.error('content opportunity refresh failed', error)
    return res.status(500).json({ ok: false, error: 'content_opportunity_refresh_failed' })
  }
}

// Every run lands in content_engine_runs so the Content tab can say when this
// job last succeeded. See api/_runs.ts.
export default withContentRun('editorial_radar', handler)
