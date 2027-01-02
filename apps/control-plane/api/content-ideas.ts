import { gateStatus } from './_factGate.js'
import { publishChecks, publishStatus } from './_publishChecks.js'
import { LIVE_SUBCHANNELS } from './_subchannels.js'
import type { VercelRequest, VercelResponse } from '@vercel/node'
import { supabase } from './_supabase.js'
import { callClaude, isUnregisteredSource, robustJson, sanitizeVoice } from './_content.js'
import { checkDuplicate, recordDuplicateSource } from './_dedup.js'
import { embed, vectorLiteral } from './_embeddings.js'
import { canonicalUrl, titleNorm, contentHash } from './_text.js'
import { classifyRelevance, relevanceReasonCode } from './_relevance.js'
import { classify as curationTag, metaTag } from './_curationMix.js'
import { SYNTHESIS_MODEL } from './_models.js'
import { recordShip } from './_ships.js'
import { randomUUID } from 'node:crypto'
import { contentRevisionHash, createProductionApproval, jsonRecord, readProductionApproval } from './_productionBrief.js'
import { operatorAttribution, sha256 } from './_editEvents.js'
import { guardEngine } from './_auth.js'
import { askVoiceCheck } from './_controlCenter.js'
import { readWorkingSets } from './_workingSet.js'

// Content ideas inbox endpoint.
//
//   GET    ?id=<uuid>: one piece as it stands (id, state, lane_slot, idea,
//            thesis, body and updated_at), behind the same gate as the rest.
//            Until 2026-09-28 nothing an agent session could reach returned a
//            body, and a walk confirmed the live text with SQL (walk log F32).
//   POST   — quick-capture: Krish types an idea (⌘+I modal). We FIRST run the
//            tiered dedup check (canonical URL → title_norm → content_hash →
//            embedding similarity) so the same story arriving via Gmail sweep,
//            signal agents, and Cleo chat collapses to one row instead of
//            three. On a hit we append provenance to meta.duplicate_sources
//            and return the existing id. On a miss we enrich in-process
//            (thesis, distribution, confidence) and insert once.
//   PATCH  — state transitions (seeded → drafting → published, etc.) and
//            inline edits to idea/thesis/distribution/draft_link.
//
// Every POST names its source. A missing or unknown source_type is refused
// with 400 source_type_unknown, and the allowed values are in detail
// (2026-10-13; until then it was stored as 'manual', which reads as Krish's
// own words).
//
// 'manual' means his words and nothing else (step 3 of the design entropy
// session, PR 6). Only Control Center's filer writes it, for an idea he said,
// and it names the part he said as source_ref 'said:<said_parts id>'. A
// manual POST without that ref is refused with 400 manual_needs_his_words.
// The database holds the same rule for new rows
// (20261021100000_manual_is_his_words.sql), so a direct insert is refused too.

// The live distribution channels, mirroring media_channels where active=true
// and MEDIA_CHANNELS in src/lib/contentEngine.ts. TikTok joined the standing set
// on 2026-10-11 (Krish: "I always want to repost to YouTube and then Shorts,
// TikTok, and Instagram").
const CAPTURE_CHANNELS = ['substack', 'linkedin', 'instagram', 'tiktok', 'youtube', 'podcast', 'signal_noise']

const ALLOWED_STATE = new Set([
  'seeded',
  'researching',
  'drafting',
  'review',
  'approved',
  'published',
  'dropped',
])

// The source types POST accepts. Anything else is refused with 400
// source_type_unknown, never stored as 'manual': GET /api/week/options reports
// manual rows as ideas Krish dropped in, so 'manual' must mean his words. An
// agent's own sourcing is listed under its own name: 'week_research' is the
// Sunday planning session's finds (.agents/skills/plan-week). Every value must
// be a row in intake_sources, which content_ideas.source_type references
// (migration 20261011200000 adds week_research; 20261021080000 adds
// shift_write and pilot_build). 'shift_write' and 'pilot_build' write the
// table directly today; they are listed so the same names are valid here.
// 'lens_radar' was dropped on 2026-10-13: it has no intake_sources row, so a
// write of it already failed the foreign key. The test
// tests/control-plane/honest-sources.test.ts holds this list to the rows.
export const ALLOWED_SOURCE = new Set([
  'signal_inbox',
  'cleo_chat',
  'agatha_chat',
  'openclaw_workspace',
  'zara_signal',
  'customer_voice',
  'crm_opportunity',
  'manual',
  'creator_move',
  'aeo_signal',
  'week_research',
  'shift_write',
  'pilot_build',
  // An anonymised pattern from a finished Mindmake Sprint (Ruling, Krish,
  // 2026-12-17: "Allow Sprint patterns"; migration 20270101090500). It must
  // carry source_ref story:S-<nn> and never name a product or Krish.
  'sprint_pattern',
  'build_signal',
])

/** The ref a Sprint pattern carries: an opaque story id that names nobody. */
export const STORY_REF = /^story:S-\d{2,3}$/

/** Words a Sprint pattern may never say: makeyourmindup editorial never names
 *  Mindmake or CTRL (kill list, product_in_editorial) nor Krish (personal_name).
 *  Whole words, any case. The client's own name is screened upstream, in
 *  mindmake's story loop, from the private record this repository never sees. */
export const SPRINT_PATTERN_NEVER = /(^|[^\p{L}\p{N}])(mindmake|mindmaker|mind\/make|ctrl|krish)($|[^\p{L}\p{N}])/iu

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i

/** The ref a manual idea carries: the said_parts row of his words. The
 *  database CHECK content_ideas_manual_is_his_words uses the same pattern. */
export const SAID_REF = /^said:[0-9a-f-]{36}$/

/** The columns a read of one piece returns. */
export const PIECE_COLUMNS = 'id,state,lane_slot,scheduled_for,idea,thesis,body,updated_at'

export default async function handler(req: VercelRequest, res: VercelResponse) {
  if (guardEngine(req, res, ['GET', 'POST', 'PATCH'])) return

  if (req.method === 'GET') {
    const raw = req.query?.id
    const id = String((Array.isArray(raw) ? raw[0] : raw) || '').trim()
    if (!UUID.test(id)) return res.status(400).json({ ok: false, error: 'id is required, as a uuid' })
    const { data, error } = await supabase.from('content_ideas').select(PIECE_COLUMNS).eq('id', id).maybeSingle()
    if (error) return res.status(500).json({ ok: false, error: 'read_failed' })
    if (!data) return res.status(404).json({ ok: false, error: 'not_found' })
    return res.status(200).json({ ok: true, piece: data })
  }

  if (req.method === 'POST') {
    const body = (req.body || {}) as {
      raw_text?: string
      source_type?: string
      source_ref?: string
      source_url?: string
      source_snippet?: string
    }

    const rawText = (body.raw_text || '').trim()
    if (!rawText) return res.status(400).json({ ok: false, error: 'raw_text is required' })

    const sourceType = typeof body.source_type === 'string' ? body.source_type.trim() : ''
    if (!ALLOWED_SOURCE.has(sourceType)) {
      return res.status(400).json({
        ok: false,
        error: 'source_type_unknown',
        detail: { allowed: [...ALLOWED_SOURCE] },
      })
    }
    if (sourceType === 'manual' && !(typeof body.source_ref === 'string' && SAID_REF.test(body.source_ref))) {
      return res.status(400).json({
        ok: false,
        error: 'manual_needs_his_words',
        detail: 'manual is only for words Krish said. Send source_ref "said:<said_parts id>", or name your own source.',
      })
    }
    if (sourceType === 'sprint_pattern') {
      if (!(typeof body.source_ref === 'string' && STORY_REF.test(body.source_ref))) {
        return res.status(400).json({
          ok: false,
          error: 'sprint_pattern_needs_story_ref',
          detail: 'A Sprint pattern carries source_ref "story:S-<nn>", the opaque story id from the story loop.',
        })
      }
      if (SPRINT_PATTERN_NEVER.test(rawText) || /[\u2013\u2014]/.test(rawText)) {
        return res.status(400).json({
          ok: false,
          error: 'sprint_pattern_not_anonymous',
          detail: 'A Sprint pattern never names Mindmake, CTRL or Krish, and carries no dashes.',
        })
      }
    }

    // ── Dedup gate ──────────────────────────────────────────────────────────
    // Single tiered check against canonical_url / title_norm / content_hash /
    // embedding similarity. Runs BEFORE enrichment so duplicates never
    // reach a model call. On a hit we attach the new source as provenance
    // to the matched row and short-circuit with that id.
    try {
      const dedup = await checkDuplicate('content_ideas', {
        url: body.source_url || null,
        title: rawText.slice(0, 200),
        text: body.source_snippet || rawText.slice(0, 2000),
      })
      if (dedup.is_duplicate && dedup.match_id) {
        await recordDuplicateSource('content_ideas', dedup.match_id, {
          source_type: sourceType,
          source_ref: body.source_ref || null,
          source_url: body.source_url || null,
        })
        return res.json({
          ok: true,
          via: 'dedup',
          id: dedup.match_id,
          duplicate: { reason: dedup.match_reason, similarity: dedup.similarity },
        })
      }
    } catch (e) {
      // Dedup failures are non-fatal — log and continue to the normal path.
      await supabase.from('audit_log').insert({
        event_type: 'idea_capture_dedup_failure',
        actor: 'control_center_api',
        target: 'api/content-ideas',
        details: JSON.stringify({ error: String(e), raw_text_preview: rawText.slice(0, 100) }),
      })
    }

    // ── Relevance gate ─────────────────────────────────────────────────────
    // Agent-sourced cards only (Krish's own ⌘+I captures never get auto-dropped
    // at ingest). If the card classifies as off-vertical (muted vertical on its
    // own terms, no AI angle) or too-technical (low-level infra/devops with no
    // strategic angle) at high confidence, we land it already at state='dropped'
    // and write the matching feedback_queue −1 vote so Vera clusters the
    // pattern next aggregation. The dedup gate already ran above, so we won't
    // re-classify the same story on every re-ingest.
    //
    // Only off_vertical and too_technical drop here. not_interesting is the
    // buyer test, recorded and never enforced (config/beat.json
    // reader.buyer_test.enforced is false; _relevance.ts), and its topic is
    // never a reason: Ruling (Krish, 2026-12-04): sliders replace the bans; the
    // reader is business leaders broadly, and one curation mix of bucket shares,
    // set by him and versioned, steers every stage. Until then this gate dropped
    // on any non-keep verdict, so a not_interesting call deleted a card the
    // classifier's own contract says to keep. Every row is tagged with its
    // curation bucket at insert (meta.curation), kept or dropped.
    if (sourceType !== 'manual' && process.env.ANTHROPIC_API_KEY) {
      try {
        const verdicts = await classifyRelevance(
          [{ id: 'incoming', title: rawText.slice(0, 200), text: body.source_snippet || rawText.slice(0, 800) }],
          { apiKey: process.env.ANTHROPIC_API_KEY, surface: 'content' },
        )
        const v = verdicts[0]
        if (v && (v.verdict === 'off_vertical' || v.verdict === 'too_technical') && v.confidence >= 0.85) {
          const ideaText = sanitizeVoice(rawText.slice(0, 500))
          const snippetText = sanitizeVoice(body.source_snippet || rawText.slice(0, 280))
          const reasonCode = relevanceReasonCode('content', v.verdict)
          const { data: dropped, error: dropErr } = await supabase
            .from('content_ideas')
            .insert({
              idea: ideaText,
              source_type: sourceType,
              source_ref: body.source_ref || null,
              source_url: body.source_url || null,
              source_snippet: snippetText,
              source_captured_at: new Date().toISOString(),
              state: 'dropped',
              origin: 'agent',
              canonical_url: canonicalUrl(body.source_url || null),
              title_norm: titleNorm(ideaText),
              content_hash: contentHash(snippetText),
              meta: {
                auto_swept: true,
                sweep: 'ingest_gate',
                verdict: v.verdict,
                vertical: v.vertical,
                confidence: v.confidence,
                rationale: v.rationale,
                curation: metaTag(curationTag({ title: ideaText, body: snippetText })),
              },
            })
            .select('id')
            .single()
          if (!dropErr && dropped?.id) {
            await supabase.from('feedback_queue').insert({
              source_table: 'content_ideas',
              source_id: dropped.id,
              agent_id: 'cleo',
              original_agent: 'cleo',
              original_item_id: dropped.id,
              vote: -1,
              reason_code: reasonCode,
              reason_text: v.rationale || null,
              meta: { auto_swept: true, sweep: 'ingest_gate', verdict: v.verdict, vertical: v.vertical, confidence: v.confidence },
              status: 'pending',
            })
            return res.json({
              ok: true,
              via: 'ingest_gate',
              id: dropped.id,
              auto_dropped: { reason_code: reasonCode, verdict: v.verdict, vertical: v.vertical, confidence: v.confidence },
            })
          }
        }
      } catch (e) {
        // Classifier failures are non-fatal — log and continue (fail-open: the
        // card lands on the deck for human triage instead of being auto-dropped).
        await supabase.from('audit_log').insert({
          event_type: 'idea_capture_relevance_failure',
          actor: 'control_center_api',
          target: 'api/content-ideas',
          details: JSON.stringify({ error: String(e), raw_text_preview: rawText.slice(0, 100) }),
        })
      }
    }

    // Enrich HERE, in one pass, then insert once.
    //
    // This used to POST to the `Cleo | Content Idea Capture` n8n workflow and
    // fall back to a plain insert when that failed. It always failed. The
    // workflow's extraction node is an OpenAI node pinned to gpt-5-nano with
    // temperature 0.2, which that model rejects outright; once that was fixed
    // its "Shape row" node then blew up on JSON.parse of an empty completion,
    // because a reasoning model spent the 800-token cap before emitting any
    // content. It had been switched off since 2026-08-12 and returned 200 with
    // an empty body before that, so the API logged a silent_failure and fell
    // through on every single capture.
    //
    // Keeping it would mean maintaining the channel vocabulary in two places
    // (its prompt still listed builder-economy-pod and x, neither of which the
    // app recognises, so any distribution it produced was silently discarded on
    // read) and keeping a webhook hop that added a failure mode and no value.
    // The fallback below already computes the dedup fingerprints the workflow
    // never did. So enrichment moves in here and the hop is gone.
    let enriched: { thesis?: string; distribution?: string[]; confidence?: number } = {}
    if (process.env.ANTHROPIC_API_KEY) {
      try {
        const raw = await callClaude({
          agent: 'cleo',
          model: SYNTHESIS_MODEL,
          system:
            'You extract a structured content idea from raw text. Return JSON only.\n' +
            '- thesis: 1-2 sentences on why this is interesting, true or useful right now.\n' +
            '- distribution: the channels this best suits, from exactly this list and no other: ' +
            `${CAPTURE_CHANNELS.join(', ')}.\n` +
            '- confidence: 0.0-1.0. Low for a vague seed, high for an already-developed one.\n' +
            'Never invent a fact that is not in the text.',
          user: `${rawText.slice(0, 4000)}\n\nReply ONLY with {"thesis":string,"distribution":[string],"confidence":number}.`,
          maxTokens: 500,
          temperature: 0.3,
          timeoutMs: 20_000,
        })
        const j = robustJson(raw) as typeof enriched | null
        if (j) {
          enriched = {
            thesis: typeof j.thesis === 'string' ? sanitizeVoice(j.thesis).slice(0, 2000) : undefined,
            distribution: Array.isArray(j.distribution)
              ? j.distribution.filter((c): c is string => typeof c === 'string' && CAPTURE_CHANNELS.includes(c))
              : undefined,
            confidence: typeof j.confidence === 'number' ? Math.max(0, Math.min(1, j.confidence)) : undefined,
          }
        }
      } catch {
        // Enrichment is a bonus, never a gate. A captured idea with no thesis
        // is still captured; losing the capture because a model call timed out
        // would be strictly worse than a thin row.
      }
    }

    // The one insert. State stays 'seeded': a captured line is a seed even when
    // the enrichment above produced a thesis, and only a real draft may move it
    // past that (see canEnterState in src/lib/contentEngine.ts).
    //
    // We populate the dedup fingerprint columns here so subsequent ingests
    // can match against this row. We deliberately re-derive the keys (rather
    // than reusing the ones from the gate above) because the gate runs on a
    // 200-char title prefix; the row stores the full normalization.
    const ideaText = sanitizeVoice(rawText.slice(0, 500))
    const snippetText = sanitizeVoice(body.source_snippet || rawText.slice(0, 280))
    const canonical_url = canonicalUrl(body.source_url || null)
    const title_norm = titleNorm(ideaText)
    const content_hash = contentHash(snippetText)

    let embedding: string | null = null
    try {
      const vec = await embed({ title: ideaText, body: snippetText })
      if (vec) embedding = vectorLiteral(vec)
    } catch { /* non-fatal */ }

    const { data, error } = await supabase
      .from('content_ideas')
      .insert({
        idea: ideaText,
        source_type: sourceType,
        source_ref: body.source_ref || null,
        source_url: body.source_url || null,
        source_snippet: snippetText,
        source_captured_at: new Date().toISOString(),
        state: 'seeded',
        thesis: enriched.thesis ?? null,
        distribution: enriched.distribution ?? [],
        confidence: enriched.confidence ?? 0,
        origin: sourceType === 'manual' ? 'user' : 'agent',
        canonical_url,
        title_norm,
        content_hash,
        ...(embedding ? { embedding } : {}),
        // Tagged once, at insert, with the one classifier (_curation.ts): the
        // board, the off days and the edition fill each bucket to Krish's share.
        meta: { curation: metaTag(curationTag({ title: ideaText, body: [snippetText, enriched.thesis].filter(Boolean).join('\n') })) },
      })
      .select()
      .single()

    // An allowed source whose intake_sources row live does not have yet (its
    // migration not applied) is the caller's to wait on, not a server fault.
    if (isUnregisteredSource(error)) {
      return res.status(400).json({ ok: false, error: 'source_type_not_registered', detail: { source_type: sourceType } })
    }
    if (error) return res.status(500).json({ ok: false, error: error.message })
    return res.json({ ok: true, via: enriched.thesis ? 'enriched' : 'raw', idea: data })
  }

  if (req.method === 'PATCH') {
    const body = (req.body || {}) as Record<string, unknown>
    const id = typeof body.id === 'string' ? body.id : ''
    if (!id) return res.status(400).json({ ok: false, error: 'id is required' })

    const updates: Record<string, unknown> = {}
    if (typeof body.idea === 'string') updates.idea = body.idea
    if (typeof body.thesis === 'string') updates.thesis = body.thesis
    if (typeof body.body === 'string') updates.body = sanitizeVoice(body.body)
    if (Array.isArray(body.distribution)) updates.distribution = body.distribution
    if (typeof body.draft_link === 'string') updates.draft_link = body.draft_link
    if (typeof body.assigned_to === 'string') updates.assigned_to = body.assigned_to
    if (typeof body.state === 'string') {
      if (!ALLOWED_STATE.has(body.state)) {
        return res.status(400).json({ ok: false, error: `invalid state: ${body.state}` })
      }
      updates.state = body.state
      // Closing the loop: stamp the publish time so the piece lands on the
      // calendar's "live" track and drops out of the publish follow-up.
      if (body.state === 'published') updates.published_at = new Date().toISOString()
    }
    if (typeof body.published_url === 'string') updates.published_url = body.published_url
    // A piece's series (lane_slot) is Krish's call, so it moves only to a live
    // subchannel and only from him: his browser, or a session relaying his
    // exact words (decided_by: 'Krish' and said). The move is kept on the
    // piece (meta.series_changes). Krish, 2026-10-29: "move what was recorded
    // on 30th to 2nd (it is kind of a follow the money piece)".
    const said = typeof body.said === 'string' ? body.said.trim().slice(0, 1600) : ''
    if (body.lane_slot !== undefined) {
      if (!(LIVE_SUBCHANNELS as readonly unknown[]).includes(body.lane_slot)) {
        return res.status(400).json({ ok: false, error: 'lane_slot_invalid', detail: `A series is one of ${LIVE_SUBCHANNELS.join(', ')}.` })
      }
      updates.lane_slot = body.lane_slot
    }
    // Content Engine v2 (spec §5): rescuing a Feed item before the Monday purge
    // converts it into an evergreen Library candidate (fate 3, R10).
    if (body.rescue === true) {
      updates.horizon = 'evergreen'
      updates.expires_at = null
      updates.library_at = new Date().toISOString()
    }

    if (Object.keys(updates).length === 0) {
      return res.status(400).json({ ok: false, error: 'no updatable fields supplied' })
    }

    // Approve, drop and publish are Krish's decisions and each one settles the
    // panel in judge_calibration. An operator session may relay one he made in
    // words (decided_by: 'Krish'); it may not take one. See operatorAttribution.
    const operator = operatorAttribution(req.headers.authorization, body)
    if (operator?.observation && ['approved', 'dropped', 'published'].includes(String(updates.state))) {
      return res.status(403).json({ ok: false, error: 'a_decision_needs_krish', detail: "Relay Krish's own decision with decided_by: 'Krish'." })
    }
    if (updates.lane_slot !== undefined && operator && (operator.observation || !said)) {
      return res.status(403).json({ ok: false, error: 'series_is_his_call', detail: "Relay Krish's own words with decided_by: 'Krish' and said." })
    }

    const changesApprovedContent = ['idea', 'thesis', 'body'].some((key) => Object.prototype.hasOwnProperty.call(updates, key))
    let current: {
      idea: string
      thesis: string | null
      body: string | null
      lane: string | null
      lane_slot: string | null
      state: string
      meta: Record<string, unknown> | null
      transformed_outputs: Record<string, unknown> | null
      updated_at: string
    } | null = null
    if (changesApprovedContent || updates.lane_slot !== undefined || updates.state === 'review' || updates.state === 'approved' || updates.state === 'published') {
      const read = await readWorkingSets(supabase, supabase
        .from('content_ideas')
        .select('idea,thesis,body,lane,lane_slot,state,meta,transformed_outputs,updated_at')
        .eq('id', id)
        .single())
      if (read.error || !read.data) return res.status(404).json({ ok: false, error: 'idea_not_found' })
      current = read.data as typeof current
    }

    // ── Honest-state guard (CORE_PROBLEM F-1 / J-01) ─────────────────────────
    // A card may not enter `review`/`approved` without a real body. This is the
    // bug that filled the queue with empty "in review" cards. We resolve the
    // body that WILL exist after this PATCH (incoming body wins, else current
    // row), and check the gate. Returns 409 so the UI can explain, not 500.
    if (updates.state === 'review' || updates.state === 'approved') {
      const incomingBody = typeof updates.body === 'string' ? updates.body : undefined
      let effectiveBody = incomingBody
      let cleoChatLen = 0
      if (effectiveBody === undefined) {
        effectiveBody = current?.body || ''
        const chat = (current?.meta as { cleo_chat?: unknown[] } | null)?.cleo_chat
        cleoChatLen = Array.isArray(chat) ? chat.length : 0
      }
      const hasRealBody = (effectiveBody || '').trim().length >= 200 || cleoChatLen > 0
      if (!hasRealBody) {
        return res.status(409).json({
          ok: false,
          reason: 'state_guard',
          error: updates.state === 'review'
            ? 'A card needs a real draft before it can go to review. Develop it first.'
            : 'Nothing to approve — this card has no draft yet.',
        })
      }
    }

    // ── The fact gate (Krish, 2026-09-25) ──────────────────────────────────
    // A publication piece cannot go to review, be approved or be published
    // until every checkable claim in the exact body being moved has passed the
    // fact check (api/_factGate.ts). Relaying Krish's decision does not skip
    // it: the gate protects his name, so it applies to him too.
    if (current && (updates.state === 'review' || updates.state === 'approved' || updates.state === 'published')
      && (LIVE_SUBCHANNELS as readonly string[]).includes(String(current.lane_slot))) {
      const effective = typeof updates.body === 'string' ? updates.body : (current.body || '')
      const gate = gateStatus(jsonRecord(current.meta), effective)
      if (!gate.ok) return res.status(409).json({ ok: false, reason: 'fact_gate', error: gate.reason })
      // Krish's house rules that a machine can check (api/_publishChecks.ts):
      // before approval or publication, every blocking check must pass. Review
      // is where he reads a piece, so these checks do not block it.
      if (updates.state === 'approved' || updates.state === 'published') {
        const checks = publishChecks(effective, gate, jsonRecord(current.meta).whys)
        const status = publishStatus(checks)
        if (!status.ok) return res.status(409).json({ ok: false, reason: 'publish_gate', error: status.reason, checks: status.failing })
      }
    }

    // The one voice check (Ruling, Krish, 2026-11-09: every word written for Krish, Jonny or the
    // publication passes it). Every lane, not only the live subchannels: a publication piece is
    // checked as the publication's article, any other lane's as his own post. A hard fail blocks
    // approval; publication is Krish's own act by hand and is always recorded as it happened. A check
    // Control Center cannot answer blocks nothing (its own gates above still stand).
    if (current && updates.state === 'approved') {
      const effective = typeof updates.body === 'string' ? updates.body : (current.body || '')
      const channel = (LIVE_SUBCHANNELS as readonly string[]).includes(String(current.lane_slot)) ? 'article' : 'linkedin'
      const voice = effective.trim() ? await askVoiceCheck(effective, channel) : null
      if (voice && voice.hard.length) {
        return res.status(409).json({ ok: false, reason: 'voice_gate', error: `The words break the voice rules: ${[...new Set(voice.hard.map(h => h.message))].slice(0, 3).join(' ')}`, voice: voice.hard })
      }
    }

    // Approval is an exact editorial revision, not a floating state label.
    // Any later title/thesis/body change retires the receipt and returns the
    // piece to review. Re-approving stamps a new hash over the effective values
    // in this same request, so Studio can never start from stale prose.
    if (current) {
      const effectiveRevision = {
        idea: typeof updates.idea === 'string' ? updates.idea : current.idea,
        thesis: typeof updates.thesis === 'string' ? updates.thesis : current.thesis,
        body: typeof updates.body === 'string' ? updates.body : current.body,
        lane: current.lane,
        lane_slot: typeof updates.lane_slot === 'string' ? updates.lane_slot : current.lane_slot,
        // The why-ladder's landing is part of the approved revision (Ruling, Krish, 2026-11-24: the signature format
        // is the 5 Whys). This route never edits meta.whys, so the piece's own stands.
        meta: current.meta,
      }
      const meta = jsonRecord(current.meta)
      const revisionChanged = contentRevisionHash(effectiveRevision) !== contentRevisionHash(current)
      if (updates.state === 'approved') {
        const approvedAt = new Date().toISOString()
        updates.meta = {
          ...meta,
          production_approval: createProductionApproval(effectiveRevision, approvedAt),
        }
      } else if (revisionChanged && readProductionApproval(meta.production_approval)) {
        const outputs = jsonRecord(current.transformed_outputs)
        const briefs = jsonRecord(outputs.production_briefs)
        const retiredBriefs = Object.fromEntries(Object.entries(briefs).map(([briefId, value]) => {
          const envelope = jsonRecord(value)
          const brief = jsonRecord(envelope.brief)
          return [briefId, brief.content_revision_hash === contentRevisionHash(effectiveRevision)
            || !['ready_for_studio', 'leased'].includes(String(envelope.status || ''))
            ? envelope
            : {
                ...envelope,
                status: 'retired_revision_changed',
                retired_at: new Date().toISOString(),
              }]
        }))
        updates.meta = {
          ...meta,
          production_approval: null,
          production_approval_invalidated_at: new Date().toISOString(),
        }
        updates.transformed_outputs = { ...outputs, production_briefs: retiredBriefs }
        if (current.state === 'approved' && updates.state === undefined) updates.state = 'review'
      }
      if (typeof updates.lane_slot === 'string' && updates.lane_slot !== current.lane_slot) {
        const base = jsonRecord(updates.meta ?? current.meta)
        const changes = Array.isArray(base.series_changes) ? base.series_changes.slice(-19) : []
        updates.meta = { ...base, series_changes: [...changes, {
          from: current.lane_slot, to: updates.lane_slot, at: new Date().toISOString(),
          by: operator ? operator.actor : 'Krish', said: said || null,
        }] }
      }
    }

    // A drop reads the row it drops and writes only if no one changed it
    // since. The publish watcher marks a piece published from the live post,
    // a public fact; a drop (a Purge from his list) landing at the same
    // moment must not undo it. A published piece is never dropped (409
    // published_cannot_be_dropped), and a drop that races any other write is
    // refused (409 content_changed_retry) instead of overwriting it.
    let dropGuard: { state: string; updated_at: string } | null = null
    if (updates.state === 'dropped' && !current) {
      const read = await supabase.from('content_ideas').select('state,updated_at').eq('id', id).maybeSingle()
      if (read.error) return res.status(500).json({ ok: false, error: read.error.message })
      if (!read.data) return res.status(404).json({ ok: false, error: 'idea_not_found' })
      dropGuard = read.data as { state: string; updated_at: string }
    }
    if ((dropGuard ?? current)?.state === 'published' && updates.state === 'dropped') {
      return res.status(409).json({
        ok: false,
        error: 'published_cannot_be_dropped',
        detail: 'This piece is already published, so it cannot be dropped. Nothing was changed.',
      })
    }

    let updateQuery = supabase
      .from('content_ideas')
      .update(updates)
      .eq('id', id)
    if (current) updateQuery = updateQuery.eq('updated_at', current.updated_at)
    else if (dropGuard) updateQuery = updateQuery.eq('updated_at', dropGuard.updated_at)
    const seenAt = (current ?? dropGuard)?.updated_at
    const { data, error } = await updateQuery
      .select()
      .single()

    if (error) {
      if (seenAt && /0 rows|no rows|multiple \(or no\) rows/i.test(error.message)) {
        return res.status(409).json({ ok: false, error: 'content_changed_retry' })
      }
      return res.status(500).json({ ok: false, error: error.message })
    }

    // The edit ledger. This PATCH is the single choke point for every manual
    // edit and every state move on a piece, which makes it the one place that
    // can close the product's biggest blind spot: the composer's autosave
    // overwrote body in place with no prior value, so what Krish typed over
    // the machine's output was invisible. `current` is already read and the
    // revision hash is already computed for the approval interlock, so the
    // record costs one insert and no extra work.
    //
    // Best effort, always: his edit has already saved, and losing the write he
    // just made because a ledger insert failed would be the wrong trade.
    if (current) {
      const beforeText = String(current.body ?? '')
      const afterText = typeof updates.body === 'string' ? updates.body : beforeText
      const bodyChanged = typeof updates.body === 'string' && updates.body !== beforeText
      const stateAction = updates.state === 'approved' ? 'approved'
        : updates.state === 'dropped' ? 'binned'
        : updates.state === 'published' ? 'published'
        : null

      const events: Record<string, unknown>[] = []
      // Who did this: Krish in a browser, or an operator session acting as
      // itself unless it is relaying him. An agent's own rows are observations,
      // which the compiler never learns from.
      const surface = operator ? operator.surface
        : typeof body.surface === 'string' && body.surface === 'mobile_deck' ? 'mobile_deck' : 'composer'
      const client = operator ? operator.client
        : typeof body.client === 'string' && body.client === 'mobile' ? 'mobile' : 'desktop'
      const attribution = operator
        ? { actor: operator.actor, ...(operator.observation ? { confirmation_state: 'observation_only' } : {}) }
        : {}
      const panelRunId = typeof body.panel_run_id === 'string' ? body.panel_run_id : null
      // A body that came from an accepted rewrite is not a hand edit. Its
      // verdict is recorded by whoever accepted it (magic_accepted, through
      // /api/content-edits); logging it here as well would teach the compiler
      // that he typed what the machine wrote.
      const fromRewrite = body.edit_source === 'magic'

      if (bodyChanged && !fromRewrite) {
        events.push({
          idempotency_key: randomUUID(),
          subject_table: 'content_ideas', subject_id: id, artifact_kind: 'draft',
          action: 'manual_edit',
          before_hash: sha256(beforeText), after_hash: sha256(afterText),
          chars_before: beforeText.length, chars_after: afterText.length,
          // Bounded and structured: what moved, never the two bodies again.
          delta_features: [{ feature: 'chars', before: beforeText.length, after: afterText.length }],
          surface, client, ...attribution,
        })
      }
      if (stateAction) {
        events.push({
          idempotency_key: randomUUID(),
          subject_table: 'content_ideas', subject_id: id, artifact_kind: 'draft',
          action: stateAction,
          before_hash: sha256(beforeText),
          ...(stateAction === 'published' || stateAction === 'approved' ? { after_hash: sha256(afterText) } : {}),
          // Binds the decision to the panel that preceded it, so calibration is
          // a join and not a guess about which verdict came before which call.
          ...(panelRunId ? { panel_run_id: panelRunId } : {}),
          ...(typeof body.reason_code === 'string' ? { reason_code: body.reason_code } : {}),
          surface, client, ...attribution,
        })
      }
      if (events.length) {
        // The edit is the product and the ledger is the record of it, so this
        // still never throws. But supabase-js returns its errors instead of
        // throwing, so discarding the result made a rejected batch look exactly
        // like a written one. This is the PATCH choke point: the only place
        // that sees what Krish typed over the machine, and the highest-signal
        // input the weekly compiler has.
        try {
          const { error } = await supabase.from('content_edit_events').insert(events)
          if (error) console.warn(`[edit-ledger] ${events.length} manual edit event(s) not recorded: ${error.message || error}`)
        } catch (e) {
          console.warn(`[edit-ledger] manual edit events threw: ${(e as Error)?.message || e}`)
        }
      }
    }

    // A published piece left the machine toward readers: it is a ship on the
    // scorecard (ADR-016). Dedup on the idea id so a second flip to published
    // never double counts. Best effort: the publish already succeeded.
    if (updates.state === 'published') {
      await recordShip({
        channel: 'publish',
        description: `Published: ${String((data as { idea?: string } | null)?.idea || id).slice(0, 120)}`,
        dedup_key: `idea:${id}`,
      })
    }
    // The write has landed. Its answer carries the piece's working set as it may be read, or no meta when that is unknown.
    const shown = await readWorkingSets(supabase, Promise.resolve({ data, error: null }))
    return res.json({ ok: true, idea: shown.error ? { ...data, meta: null } : shown.data })
  }

  return res.status(405).json({ error: 'Method not allowed' })
}
