import type { VercelRequest, VercelResponse } from '@vercel/node'
import { guardCronRoute } from '../_auth.js'
import { supabase } from '../_supabase.js'
import { withContentRun } from '../_runs.js'
import { tagPages, type Entity } from './_entities.js'

// Tag observations with the entities they mention.
//
// The nine lanes are a taxonomy of SUBJECTS: model, economics, governance and
// so on. They answer "is agentic orchestration rising" and they cannot answer
// "how is Anthropic's share of coverage moving against OpenAI", because until
// trend_entities there was no company, lab, model or person anywhere in the
// system. Every interesting competitive question is about things that act, and
// the taxonomy has no room for one.
//
// This is the cheap extractor and it is deliberately the first one: curated
// aliases, word-boundary matched, no model call, no API key, fully
// deterministic and reproducible. It will miss a lab nobody has added to the
// registry yet, and that miss is visible and fixable by adding a row, which is
// a far better failure than an LLM quietly inventing an entity or tagging the
// same company three ways.
//
// It writes to trend_observation_entities with extractor='alias'. That table
// is append only and keyed on (observation, entity, extractor), so a smarter
// extractor added later writes ALONGSIDE this one rather than over it, and the
// two stay comparable. Re-running this job is free.
//
//   GET (CRON_SECRET) — daily 02:00 UTC   ·   POST — manual backfill

// Cover both sides of the Observatory’s seven-day comparison.
const LOOKBACK_DAYS = 14

async function handler(req: VercelRequest, res: VercelResponse) {
  res.setHeader('Cache-Control', 'no-store')
  if (guardCronRoute(req, res)) return

  try {
    const { data: entityRows, error: entErr } = await supabase
      .from('trend_entities')
      .select('slug, aliases')
    if (entErr) throw new Error(entErr.message)
    const entities: Entity[] = (entityRows || []).map(r => ({
      slug: r.slug as string,
      aliases: Array.isArray(r.aliases) ? (r.aliases as string[]) : [],
    }))
    // An empty registry means the seed never landed. Tagging nothing and
    // reporting success would leave the series permanently, silently empty.
    if (entities.length === 0) {
      return res.status(500).json({ ok: false, error: 'trend_entities is empty: nothing can be tagged' })
    }

    const since = new Date(Date.now() - LOOKBACK_DAYS * 86_400_000).toISOString().slice(0, 10)
    const totals = await tagPages(entities, async before => {
      let query = supabase.from('trend_observations')
        .select('id,title,snippet,tags:trend_observation_entities(extractor,entity_slug)')
        .gte('observed_on', since)
        .order('id', { ascending: false }).limit(500)
      if (before !== null) query = query.lt('id', before)
      const { data, error } = await query
      if (error || !data) throw new Error(error?.message || 'Missing entity scan page')
      return data
    }, async rows => {
      const { error, count } = await supabase.from('trend_observation_entities')
        .upsert(rows, { onConflict: 'observation_id,entity_slug,extractor', ignoreDuplicates: true, count: 'exact' })
      if (error || count == null) throw new Error(error?.message || 'Missing entity insert count')
      return count
    })
    return res.json({ ok: true, entities: entities.length, since, ...totals })
  } catch (e: any) {
    return res.status(500).json({ ok: false, error: String(e?.message || e) })
  }
}

export default withContentRun('trend_entities', handler)
