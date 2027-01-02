import type { VercelRequest, VercelResponse } from '@vercel/node'
import { supabase } from '../_supabase.js'
import {
  callClaude, corpusForChannel, loadCorpus, loadVoiceBlock, robustJson, sanitizeVoice, slug,
} from '../_content.js'
import { webResearch } from '../_enrich.js'
import { canonicalUrl, titleNorm, contentHash } from '../_text.js'
import { UTILITY_MODEL } from '../_models.js'
import { guardEngine, operatorBearerAllowed } from '../_auth.js'
import { WORKING_SET_MAX } from '../_pieceStore.js'
import { notPrivate } from '../_workingSet.js'

// POST /api/content-ideas/research-topic
//   body: { topic, format?: 'paid'|'built', angle?: string, web?: boolean,
//           materials?: [{title,content,url}] }
//
// "Go and research this, then come back with something I can work on."
//
// ── THE GAP THIS FILLS ───────────────────────────────────────────────────
// Every other way an idea entered the system was something the machine found
// on its own: inspiration_sweep, lane_sourcing, pool_headline,
// synthesis_hypothesis, a zara_signal. Quick capture existed, but it either
// handed the text to the n8n capture workflow or fell back to storing the raw
// line at state 'seeded'. Nothing anywhere took a topic Krish named and went
// and researched it. dive-deeper researches a sub-question of an idea that
// already exists, which is the step after this one, not this one.
//
// It also accepts research Krish brings himself. Pasted material is attached to
// the piece as durable materials (the same meta.materials[] the composer and
// revise already read) AND folded into the synthesis, so "research this for me"
// and "here is my own research on this" land in exactly the same place and go
// through exactly the same steps afterwards: transform to a format, cut for a
// channel, push to Cleo.

interface Synth {
  title?: string
  thesis?: string
  body?: string
  why_non_obvious?: string
  falsifiable_test?: string
  named_entities?: string[]
  gaps?: string
}

/** The live venture that owns every subchannel. Matches what synthesize writes. */
const PUBLICATION = 'publication'

/**
 * Accept a live subchannel slug or a retired spelling; return the live one.
 *
 * The authority is `venture_formats` plus `format_aliases` in Mindmaker OS, and
 * control-center reads it properly through `src/lib/formats.ts`. This repo has
 * no such reader yet, so this is a deliberately small second copy: three live
 * slugs and the aliases that can still arrive over the wire, and nothing else.
 * It is listed here rather than hidden in a condition so the day a fourth
 * subchannel exists, the thing to change is obvious.
 *
 * Widening it is not the real fix. The real fix is one shared formats contract
 * both repos read, which is a bigger change than this endpoint.
 */
const LIVE_FORMATS = new Set(['follow_the_money', 'mind_the_gap', 'under_the_hood'])
const FORMAT_ALIASES: Record<string, string> = {
  // The two research stances the picker sends, and the format names they were.
  paid: 'follow_the_money',
  money_of_ai: 'follow_the_money',
  built: 'under_the_hood',
  built_with_ai: 'under_the_hood',
}
function liveFormat(value?: string | null): string | null {
  const v = String(value || '').trim()
  if (!v) return null
  if (LIVE_FORMATS.has(v)) return v
  return FORMAT_ALIASES[v] ?? null
}

export default async function handler(req: VercelRequest, res: VercelResponse) {
  if (guardEngine(req, res)) return

  const b = (req.body || {}) as {
    topic?: string
    format?: string
    angle?: string
    materials?: { title?: string; content?: string; url?: string }[]
    /** Search the web as well. Omit to keep the original behaviour, where
     *  supplying your own material means you did not want a search. */
    web?: boolean
  }
  const topic = String(b.topic || '').trim()
  if (topic.length < 8) {
    return res.status(400).json({ ok: false, error: 'topic required (at least 8 characters)' })
  }
  // The caller may name a live subchannel or one of the two research stances
  // the Control Center picker still sends over the wire ('paid' / 'built').
  // Whichever arrives, what gets STORED is the live slug.
  //
  // Until 2026-09-20 this accepted only 'paid' and 'built' and wrote them
  // straight onto the row, together with lane: 'mindmaker_live'. All three of
  // those spellings retired, so the single most-used way into the engine was
  // minting new rows in dead vocabulary. Reads survived it, because
  // resolveFormat consults the alias ledger first, but the house rule is that
  // an unknown slug fails the write rather than degrading, and a new row in a
  // retired spelling is that rule inverted: the degrade happening at write
  // time and being paid for on every read afterwards.
  const format = liveFormat(b.format)
  if (b.format && !format) {
    return res.status(400).json({ ok: false, error: `unknown format: ${String(b.format).slice(0, 40)}` })
  }
  if (!process.env.ANTHROPIC_API_KEY) {
    return res.status(500).json({ ok: false, error: 'ANTHROPIC_API_KEY not configured' })
  }

  // Krish's own material, when he brought some. Stored in the SAME shape
  // /materials writes, so the composer surfaces it and revise grounds on it
  // without any special casing for "research that came from Krish". Private words
  // ground nothing and join no piece (_workingSet.ts), and a text too long for a
  // piece is refused as /materials refuses it, because a cut copy of a private
  // document is no longer its words.
  const given = (b.materials || []).filter(m => (m?.content || m?.url)).slice(0, 8)
  if (given.some(m => String(m.content || '').length > WORKING_SET_MAX)) {
    return res.status(413).json({ ok: false, error: 'material_too_large', hint: 'Each material may hold up to 400,000 characters.' })
  }
  const open = await notPrivate(supabase, given).catch(() => null)
  if (!open) return res.status(503).json({ ok: false, error: 'board_store_unavailable' })
  const ownMaterials = open
    .map(m => ({
      id: `mat_${slug(String(m.title || m.url || 'material')).slice(0, 24)}_${Math.abs(hash(String(m.content || m.url || ''))).toString(36)}`,
      kind: m.content ? 'paste' : 'link',
      title: String(m.title || m.url || 'Pasted research').slice(0, 200),
      content: String(m.content || ''),
      url: m.url ? String(m.url).slice(0, 2000) : null,
      added_at: new Date().toISOString(),
    }))

  // Three angles on the same topic, so the research is not one query deep.
  // Skipped entirely when Krish supplied his own material and asked for no
  // extra digging, which is the "ingest my own research" path.
  // Bringing your own research used to silently mean "and do not search",
  // which is right for an ingest and wrong when you have one source and want
  // it checked against the record. `web` makes it a choice; without it the
  // original behaviour stands, so existing callers are unaffected.
  const wantWeb = typeof b.web === 'boolean'
    ? b.web
    : (b.materials?.length ? ownMaterials.length === 0 : true)
  // The second query is the format's OWN question, so the research comes back
  // on-mandate instead of generic.
  //
  // This was a binary on `format === 'paid'`, which had two problems once the
  // names changed. `format` is a live slug now, so that test could never be
  // true again and every piece would have taken the else branch: a money piece
  // researched as if it were a teardown, silently. And a binary cannot express
  // three formats at all, so mind.the.gap, the hero, had no question of its own.
  const digForFormat: Record<string, string> = {
    follow_the_money: `${topic}. Who is paying, who is collecting, and what it does to pricing, margin and unit economics. Name the parties.`,
    mind_the_gap: `${topic}. What is actually happening here, measured against what is being claimed about it. Name who claimed what and when, and what the record since shows.`,
    under_the_hood: `${topic}. Who has actually built or shipped something here, and what specifically they built.`,
  }
  const queries = [
    `${topic}. What actually happened, with named companies, real numbers and dates.`,
    (format ? digForFormat[format] : null)
      ?? `${topic}. Who has actually built or shipped something here, and what specifically they built.`,
    `${topic}. The strongest counterargument, and what the evidence does NOT yet show.`,
  ]

  const findings: { query: string; text: string; sources: string[] }[] = []
  if (wantWeb) {
    const results = await Promise.all(queries.map(q => webResearch(q).catch(() => ({ text: '', sources: [] }))))
    results.forEach((r, i) => { if (r.text) findings.push({ query: queries[i], text: r.text, sources: r.sources }) })
  }

  if (!findings.length && !ownMaterials.length) {
    // Refuse rather than write a confident-sounding idea with nothing under it.
    return res.status(502).json({
      ok: false,
      error: 'no_research',
      hint: 'No web research came back and no material was supplied. Check PERPLEXITY_API_KEY / EXA_API_KEY / BRAVE_API_KEY, or paste your own research in the materials field.',
    })
  }

  const citations = [...new Set(findings.flatMap(f => f.sources).filter(Boolean))].slice(0, 20)
  const [voice, corpus] = await Promise.all([loadVoiceBlock(), loadCorpus()])
  const formatCorpus = format ? corpusForChannel(corpus, format) : ''

  const system = [
    voice,
    formatCorpus ? `\n\nFORMAT PLAYBOOK (write toward THIS format's mandate and evidence bar):\n${formatCorpus}` : '',
    '\n\nYou are turning research into one publishable idea with a real argument. ' +
    'Ground every claim in the findings supplied. Never invent a company, a number or a date. ' +
    'Where the evidence is thin or contradictory, say so in "gaps" rather than papering over it, and keep it out of the body. ' +
    'No em dashes.',
  ].filter(Boolean).join('')

  const researchBlock = [
    ...findings.map(f => `FINDING (${f.query}):\n${f.text}`),
    ...ownMaterials.map(m => `KRISH'S OWN MATERIAL (${m.title}):\n${(m.content || m.url || '').slice(0, 6000)}`),
  ].join('\n\n')

  let text: string
  try {
    text = await callClaude({
      agent: 'cleo-research-topic',
      model: UTILITY_MODEL,
      system,
      user:
        `TOPIC KRISH ASKED FOR: ${topic}\n` +
        `${format ? `FORMAT: ${format}\n` : ''}` +
        `${b.angle ? `HIS STEER ON THE ANGLE: ${b.angle}\n` : ''}` +
        `\nRESEARCH:\n${researchBlock.slice(0, 24_000)}\n\n` +
        'Return ONLY a single JSON object: ' +
        '{"title":string,"thesis":string,"body":string,"why_non_obvious":string,' +
        '"falsifiable_test":string,"named_entities":[string],"gaps":string|null}. ' +
        'body is 500-900 words, the argument written out with its evidence. ' +
        'falsifiable_test is the thing that would have to be true for this to be wrong.',
      maxTokens: 5000,
      temperature: 0.55,
      timeoutMs: 120_000,
    })
  } catch (e) {
    return res.status(502).json({ ok: false, error: String((e as Error)?.message || e).slice(0, 200) })
  }

  const s = (robustJson(text) || {}) as Synth
  const title = sanitizeVoice(String(s.title || topic)).slice(0, 300)
  const body = sanitizeVoice(String(s.body || '')).trim()
  if (!body) return res.status(502).json({ ok: false, error: 'empty_generation' })

  const row = {
    idea: title,
    thesis: s.thesis ? sanitizeVoice(String(s.thesis)).slice(0, 2000) : null,
    body,
    // Researched with a real argument written out, so it is genuinely at
    // 'drafting'. Calling this 'seeded' would put a finished draft behind two
    // more clicks for no reason; calling it 'review' would cross a human gate
    // the machine is not allowed to cross.
    state: 'drafting',
    source_type: 'requested_research',
    source_url: citations[0] || null,
    source_snippet: sanitizeVoice(String(s.thesis || topic)).slice(0, 500),
    source_captured_at: new Date().toISOString(),
    // 'mindmaker_live' was a venture slug that retired into `general`; the live
    // venture is `publication`, which is what synthesize writes too.
    lane: format ? PUBLICATION : null,
    lane_slot: format,
    origin: 'user',
    distribution: [],
    meta: {
      research: citations,
      sources: citations,
      requested_topic: topic,
      // Who asked: Krish through Control Center's "Start from research" (his cookie), or a session holding the
      // operator key. Only a topic he asked for is his idea on Sunday's board (_weekSources.ts).
      requested_by: operatorBearerAllowed(req) ? 'Claude Code' : 'Krish',
      angle_hint: b.angle || null,
      why_non_obvious: s.why_non_obvious || null,
      falsifiable_test: s.falsifiable_test || null,
      named_entities: Array.isArray(s.named_entities) ? s.named_entities.slice(0, 20) : [],
      research_gaps: s.gaps || null,
      generated_by: 'research-topic',
      deep_dives: findings.map(f => ({
        query: f.query,
        findings: f.text.slice(0, 4000),
        citations: f.sources,
        at: new Date().toISOString(),
      })),
      materials: ownMaterials,
    },
    canonical_url: canonicalUrl(citations[0] || null),
    title_norm: titleNorm(title),
    content_hash: contentHash(body.slice(0, 280)),
    concept_id: `concept:content:requested:${slug(title)}`,
  }

  const { data: ins, error } = await supabase
    .from('content_ideas').insert(row).select('id,idea,state,lane,lane_slot').single()
  if (error) return res.status(500).json({ ok: false, error: error.message })

  return res.status(200).json({
    ok: true,
    idea: ins,
    citations: citations.length,
    queriesRun: findings.length,
    materialsAttached: ownMaterials.length,
    gaps: s.gaps || null,
  })
}

/** Small stable hash for material ids. Not security relevant. */
function hash(s: string): number {
  let h = 0
  for (let i = 0; i < s.length; i++) { h = ((h << 5) - h + s.charCodeAt(i)) | 0 }
  return h
}

// Three web-research calls plus a long synthesis.
export const config = { maxDuration: 300 }
