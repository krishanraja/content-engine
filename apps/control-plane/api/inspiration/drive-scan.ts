import type { VercelRequest, VercelResponse } from '@vercel/node'
import { guardCronRoute } from '../_auth.js'
import { supabase } from '../_supabase.js'
import { withContentRun } from '../_runs.js'
import { loadConfig, callClaudeBlocks } from '../_content.js'
import { driveListFolder, driveProbeFolder, driveDownloadFile, googleConfigured } from '../_google.js'
import { postHash, verbatimCheck } from '../_creatorFingerprint.js'
import { buildSystemPrompt, buildUserContent, type Pillar, type CreatorRow, type YieldRow, type ReadableDoc, type ReadableBinary } from './_prompt.js'
import {
  toCandidates, sortUnreadable, selectWithinBudget, parseSeedResponse, extractionOutcome, filterSeeds,
  fileHash, artifactKey, storyUrl, handleKey, creatorMatches, artifactInputKind,
  TEXT_MIMES, IMAGE_MIMES, PDF_MIME, TRANSIENT_SKIPS,
  RETRY_AFTER_MINUTES, MAX_DOWNLOAD_ATTEMPTS,
  DEFAULT_LOOKBACK_DAYS, DEFAULT_MAX_IMAGES, DEFAULT_MAX_IMAGE_BYTES,
  type Candidate, type Seed,
} from './_scan.js'
import { processDrops } from './_drops.js'
import { dropKind } from './_markdown.js'
import { INSTAGRAM_SHEET_ID } from './instagram-sheet.js'

// The screenshot lane, in the engine.
//
//   GET  /api/inspiration/drive-scan   cron, every two hours
//   POST /api/inspiration/drive-scan   "Scan now" from the Supply drawer
//
// Krish screenshots a LinkedIn post on his phone, drops it in a Drive folder,
// and expects an idea to be waiting. That worked twice a day in n8n. Three
// things it could not do, and this route does:
//
//   Run when he asks. Twice a day means a screenshot taken at 09:05 is invisible
//   until the evening. POST scans now.
//
//   Recognise the story rather than the file. The old lane set source_url to the
//   Drive link, so the same post screenshotted on two devices was two ideas.
//   The model is now asked to read the post's own URL out of the image, and the
//   content hash stands in when there is none.
//
//   Keep what it read. Every downloaded file becomes a row in
//   content_inspiration_artifacts with its bytes in a private bucket, so a card
//   can show the screenshot and a re-extraction never re-downloads.
//
// Failure posture: nothing here throws away work. A file that fails to download
// is scheduled for retry rather than marked processed; a file cut by the request
// budget is named in the response rather than silently dropped; a model call
// that is refused, cut off, empty or unparseable fails the run and puts its
// files back on the retry budget, so the next scan tries again and a lasting
// failure shows as given up instead of as "read, nothing in it".

const BUCKET = 'inspiration-artifacts'
const MAX_DOC_CHARS = 8000
const MAX_EXCERPT = 400

interface LedgerRow { file_key: string; skip_reason: string | null; retry_after: string | null; attempts: number | null }

/** A file the scan should not pick up again right now: it read fine, or it
 *  failed in a way that will not change, or its retry is not due yet. */
function settledKeys(rows: LedgerRow[], now: Date): Set<string> {
  const out = new Set<string>()
  for (const r of rows) {
    if (!r.skip_reason) { out.add(r.file_key); continue }
    if (!TRANSIENT_SKIPS.has(r.skip_reason)) { out.add(r.file_key); continue }
    if ((r.attempts || 0) >= MAX_DOWNLOAD_ATTEMPTS) { out.add(r.file_key); continue }
    if (r.retry_after && new Date(r.retry_after) > now) out.add(r.file_key)
  }
  return out
}

async function markLedger(c: Candidate, skipReason: string | null, attempts: number, runRef: string) {
  const transient = skipReason !== null && TRANSIENT_SKIPS.has(skipReason)
  const exhausted = attempts >= MAX_DOWNLOAD_ATTEMPTS
  const { error } = await supabase.from('inspiration_drive_files').upsert({
    file_key: c.file_key,
    file_id: c.id,
    name: c.name,
    mime_type: c.mime_type,
    size_bytes: c.size_bytes,
    modified_at: c.modified || null,
    run_ref: runRef,
    processed_at: new Date().toISOString(),
    skip_reason: skipReason,
    attempts,
    // Null means settled. A transient failure that has not run out of attempts
    // is the only case that comes back.
    retry_after: transient && !exhausted
      ? new Date(Date.now() + RETRY_AFTER_MINUTES * 60_000).toISOString()
      : null,
  }, { onConflict: 'file_key' })
  if (error) throw new Error('drive_ledger_write_failed')
}

interface ReadFile { hash: string; candidate: Candidate; mime: string; bytes: number }

/** Keep what was read, in the artifact store that already existed.
 *
 *  canonical_key is the table's own unique column, so keying it by the content
 *  hash means the same screenshot saved twice is one artifact rather than a
 *  second copy of the bytes. analysis carries a bounded extraction: the poster,
 *  the url the model claims it read, and one line each of idea and reason.
 *  Never the whole response, and never an unbounded transcription.
 *
 *  Every file the model read gets a row, seed or not: `outcome` says which.
 *  Until 2026-10-22 only a file whose seed survived the floors got one, so 40
 *  files were ledgered as read while this table stayed empty. Returns the
 *  write's error instead of dropping it. */
async function writeArtifact(
  file: ReadFile,
  seed: Seed | null,
  storyRef: string,
  model: string,
  ideaId: string | null,
): Promise<string | null> {
  const { error } = await supabase.from('content_inspiration_artifacts').upsert({
    canonical_key: `drive:${file.hash}`,
    // These three are CHECK-constrained on the table. The first draft of this
    // route used 'screenshot', 'analyzed' and 'content', none of which are
    // allowed values, and every write would have failed in production only. The
    // permitted sets are pinned in _scan.ts against the live constraints.
    input_kind: artifactInputKind(file.mime),
    status: 'complete',
    scope: 'everything',
    source_url: storyRef,
    source_label: file.candidate.name,
    // Only images and PDFs are uploaded; a text document's row points at its
    // Drive link instead of at bytes that were never stored.
    storage_bucket: TEXT_MIMES.has(file.mime) ? null : BUCKET,
    storage_path: TEXT_MIMES.has(file.mime) ? null : artifactKey(file.hash, file.mime),
    content_hash: file.hash,
    source_meta: {
      drive_file_id: file.candidate.id,
      file_key: file.candidate.file_key,
      mime: file.mime,
      bytes: file.bytes,
      modified_at: file.candidate.modified || null,
    },
    analysis: seed
      ? {
          model,
          outcome: 'seed',
          poster_name: seed.poster_name ?? null,
          poster_handle: seed.poster_handle ?? null,
          source_url_if_visible: typeof seed.source_url === 'string' ? seed.source_url : null,
          the_idea: String(seed.idea || '').slice(0, 300),
          why_saved: String(seed.thesis || '').slice(0, 300),
        }
      : { model, outcome: 'no_surviving_seed' },
    analyzed_at: new Date().toISOString(),
    content_idea_id: ideaId,
  }, { onConflict: 'canonical_key' })
  return error ? String(error.message || 'unknown').slice(0, 200) : null
}

/** Sheets kept in this folder that the engine reads by id elsewhere, so a refresh of one is not a new drop. */
const STANDING_FEEDS: ReadonlySet<string> = new Set([INSTAGRAM_SHEET_ID])

async function handler(req: VercelRequest, res: VercelResponse) {
  if (guardCronRoute(req, res)) return

  const now = new Date()
  const runRef = `drive-scan-${now.toISOString().slice(0, 16)}`

  if (!googleConfigured()) {
    return res.status(200).json({ ok: false, error: 'google_service_account_not_configured' })
  }

  const cfg = await loadConfig([
    'cleo_inspiration_folder_id',
    'cleo_inspiration_drive_lookback_days',
    'cleo_inspiration_max_images_per_run',
    'cleo_inspiration_max_image_bytes',
    'cleo_inspiration_min_brand_fit',
  ])
  const folderId = String(cfg['cleo_inspiration_folder_id'] || '').trim()
  if (!folderId) return res.status(200).json({ ok: false, error: 'no_inspiration_folder_configured' })

  const lookbackDays = Number(cfg['cleo_inspiration_drive_lookback_days']) || DEFAULT_LOOKBACK_DAYS
  const maxImages = Number(cfg['cleo_inspiration_max_images_per_run']) || DEFAULT_MAX_IMAGES
  const maxImageBytes = Number(cfg['cleo_inspiration_max_image_bytes']) || DEFAULT_MAX_IMAGE_BYTES
  const minBrandFit = Number(cfg['cleo_inspiration_min_brand_fit']) || 6

  const listing = await driveListFolder(folderId, lookbackDays)
  if (!listing.ok) return res.status(200).json({ ok: false, error: 'drive_list_failed', reason: listing.reason })

  const drops = await processDrops(listing.files, now, true)
  const failures = drops.filter(f => f.status === 'failed')
  const imported = drops.filter(f => f.items && f.status === 'settled')
  const other = sortUnreadable(listing.files.filter(f => !dropKind(f)), now, STANDING_FEEDS)
  const { candidates, listed, unreadable } = toCandidates(other.files)
  const besides = listing.files.some(f => STANDING_FEEDS.has(f.id)) ? ' but the standing Instagram sheet' : ''
  // Every answer from here carries what the scan could not read, and a new file nothing reads fails the run by its type.
  const answer = (body: Record<string, unknown>) => res.status(200).json({
    ...body,
    ...(drops.length ? {
      mymu_files: drops.length, mymu_processed: imported.length, mymu_failed: failures.length,
      mymu_inserted: drops.reduce((sum, r) => sum + (r.inserted || 0), 0),
      mymu_existing: drops.reduce((sum, r) => sum + (r.existing || 0), 0),
      mymu_pointers: imported.reduce((sum, r) => sum + (r.pointers || 0), 0),
    } : {}),
    ...(imported.length && body.skipped === 'nothing_new_to_read' ? { skipped: undefined } : {}),
    ...(failures.length ? { ok: false, error: 'mymu_' + failures[0].error } : {}),
    ...(unreadable ? { unreadable_types: other.types, for_content_watcher: other.watcher, unhandled: other.unhandled } : {}),
    ...(other.fresh && body.ok === true
      ? { ok: false, error: `${other.fresh} new file(s) in the inspiration folder are of a type neither this scan nor content-watcher reads (${other.types}). Save a document as a PDF, a sheet as a Google Sheet, or a page as a picture, and drop that instead.` }
      : {}),
  })
  if (!candidates.length) {
    // Two very different things both list zero, and the previous message named
    // both in one sentence, which let whoever read it pick the comfortable one.
    // A quiet fortnight and an unshared folder are not the same event: the
    // first is fine and the second is the lane being dead. So ask a question
    // that separates them instead of guessing, by listing the folder again
    // with no date filter.
    //
    // This also gives a re-share a moment to show up. Sharing a folder does
    // not touch any file's modifiedTime, so a fixed grant stays invisible to
    // the filtered list until somebody edits a file, and the job would have
    // gone on printing the same ambiguous line over a folder it could now read.
    if (listed === 0 && drops.length) return answer({ ok: true, listed: drops.length, ...(!imported.length ? { skipped: 'nothing_new_to_read' } : {}) })
    if (listed === 0) {
      const probe = await driveProbeFolder(folderId)
      if (!probe.reachable) {
        return answer({
          ok: false,
          error: 'inspiration_folder_unreachable',
          reason: `the inspiration folder cannot be read, so this lane is dead rather than quiet. ${probe.reason || ''}`.trim(),
          fix: 'share the folder with the service account address in GOOGLE_SERVICE_ACCOUNT_EMAIL, as Viewer. Re-running before that changes nothing.',
          listed: 0, lookback_days: lookbackDays,
        })
      }
      return answer({
        ok: true,
        skipped: probe.total === 0
          ? 'the folder is readable and empty. Nothing to do, and nothing wrong.'
          : `the folder is readable and holds ${probe.total} file(s), none modified in the last ${lookbackDays} days${besides}${probe.newestModified ? ` (newest ${probe.newestModified.slice(0, 10)})` : ''}. Quiet, not broken.`,
        folder_reachable: true,
        files_in_folder: probe.total,
        newest_modified: probe.newestModified ?? null,
        listed: 0, unreadable, lookback_days: lookbackDays,
      })
    }
    return answer({
      ok: true,
      skipped: `${listed} file(s) were modified in the last ${lookbackDays} days and none is a type this scan reads (${other.types}). ${other.watcher} of them content-watcher reads from the same folder. This scan reads Docs, Sheets, plain text, Markdown, JPEG, PNG, WebP, GIF and PDF.`,
      listed, unreadable, lookback_days: lookbackDays,
    })
  }

  const priorRows: LedgerRow[] = []
  for (let i = 0; i < candidates.length; i += 50) {
    const { data, error } = await supabase.from('inspiration_drive_files')
      .select('file_key, skip_reason, retry_after, attempts')
      .in('file_key', candidates.slice(i, i + 50).map(c => c.file_key))
    if (error || !data) return answer({ ok: false, error: 'drive_ledger_read_failed' })
    priorRows.push(...data)
  }
  const exhausted = priorRows.filter(r => r.skip_reason && TRANSIENT_SKIPS.has(r.skip_reason) && (r.attempts || 0) >= MAX_DOWNLOAD_ATTEMPTS)
  const selection = selectWithinBudget({
    candidates,
    settled: settledKeys(priorRows, now),
    maxImages,
    maxImageBytes,
  })

  if (!selection.selected.length) {
    return answer({
      ok: true,
      ...(exhausted.length ? { ok: false, error: 'drive_files_exhausted', exhausted: exhausted.length } : { skipped: 'nothing_new_to_read' }),
      listed, unreadable,
      seen_before: selection.seen_before,
      deferred: selection.deferred.length,
      deferred_files: selection.deferred.map(d => d.name),
    })
  }

  // ── Download ──────────────────────────────────────────────────────────────
  const docs: ReadableDoc[] = []
  const images: ReadableBinary[] = []
  const pdfs: ReadableBinary[] = []
  const readOk: Candidate[] = []
  const fileByName = new Map<string, ReadFile>()
  let downloadFailed = 0
  let storeFailed = 0

  for (const c of selection.selected) {
    const bytes = await driveDownloadFile(c.id, c.mime_type)
    if (!bytes) {
      const prior = priorRows.find(r => r.file_key === c.file_key)
      await markLedger(c, 'download_failed', (prior?.attempts || 0) + 1, runRef)
      downloadFailed++
      continue
    }
    const hash = fileHash(bytes)
    const driveUrl = `https://drive.google.com/file/d/${c.id}/view`

    if (TEXT_MIMES.has(c.mime_type)) {
      const body = Buffer.from(bytes).toString('utf-8').replace(/\u0000/g, '').slice(0, MAX_DOC_CHARS)
      if (body.length < 80) { await markLedger(c, 'empty_or_too_short', 0, runRef); continue }
      docs.push({ name: c.name, body, url: driveUrl })
      readOk.push(c)
      fileByName.set(c.name, { hash, candidate: c, mime: c.mime_type, bytes: bytes.length })
      continue
    }

    if (!IMAGE_MIMES.has(c.mime_type) && c.mime_type !== PDF_MIME) {
      await markLedger(c, 'unhandled_mime', 0, runRef)
      continue
    }

    const entry: ReadableBinary = { name: c.name, mime_type: c.mime_type, base64: Buffer.from(bytes).toString('base64'), url: driveUrl }
    if (c.mime_type === PDF_MIME) pdfs.push(entry)
    else images.push(entry)
    readOk.push(c)
    fileByName.set(c.name, { hash, candidate: c, mime: c.mime_type, bytes: bytes.length })

    // The bytes are kept before the model is asked anything, so a run that
    // fails at the model still leaves the artifact behind.
    const { error: storeError } = await supabase.storage.from(BUCKET).upload(artifactKey(hash, c.mime_type), Buffer.from(bytes), {
      contentType: c.mime_type,
      upsert: false,
    })
    // The same screenshot read twice is already stored; anything else is a
    // write that failed and is counted.
    if (storeError && !/already exists|duplicate/i.test(String(storeError.message || ''))) storeFailed++
  }

  if (!docs.length && !images.length && !pdfs.length) {
    return answer({
      ok: !downloadFailed,
      skipped: downloadFailed ? 'every_selected_file_failed_to_download' : 'nothing_readable_downloaded',
      listed, unreadable, selected: selection.selected.length, download_failed: downloadFailed,
    })
  }

  // ── Read ──────────────────────────────────────────────────────────────────
  const [pillarsRes, briefRes, creatorsRes, anglesRes, yieldRes] = await Promise.all([
    supabase.from('content_pillars').select('id,name,description,good_looks_like,anti_patterns,evidence_required').eq('active', true).order('id'),
    supabase.from('agents').select('brief_content').eq('id', 'cleo').maybeSingle(),
    supabase.from('content_creators').select('id,slug,name,linkedin_slug,why,posts_seen').eq('active', true).order('name'),
    supabase.from('content_ideas').select('idea').gte('created_at', new Date(Date.now() - 60 * 86_400_000).toISOString()).order('created_at', { ascending: false }).limit(120),
    supabase.from('newsletter_source_yield').select('newsletter_key,seeds,advanced,buried,recurrences').limit(60),
  ])

  const creators = (creatorsRes.data || []) as Array<CreatorRow & { id: string; slug: string | null; posts_seen: number | null }>
  const system = buildSystemPrompt({
    brief: String((briefRes.data as Record<string, unknown> | null)?.brief_content || ''),
    pillars: (pillarsRes.data || []) as unknown as Pillar[],
    creators: creators.map(c => ({ name: c.name, linkedin_slug: c.linkedin_slug, why: c.why })),
    recentAngles: (anglesRes.data || []).map(r => String((r as { idea?: string }).idea || '').slice(0, 120)).filter(Boolean),
    sourceYield: ((yieldRes.data || []) as unknown as YieldRow[]).filter(r => r.newsletter_key && r.newsletter_key !== 'unlabelled'),
    minBrandFit,
    imageCount: images.length,
    pdfCount: pdfs.length,
    docCount: docs.length,
  })

  let raw = ''
  let model = ''
  let stopReason: string | null = null
  try {
    const reply = await callClaudeBlocks(system, buildUserContent(docs, images, pdfs), { agent: 'inspiration_scan', maxTokens: 8000 })
    raw = reply.text
    model = reply.model
    stopReason = reply.stopReason
  } catch (e) {
    for (const c of readOk) {
      const prior = priorRows.find(r => r.file_key === c.file_key)
      await markLedger(c, 'extraction_failed', (prior?.attempts || 0) + 1, runRef)
    }
    return answer({ ok: false, error: 'extraction_failed', reason: (e as Error)?.message?.slice(0, 200) })
  }

  const { seeds: parsed, shape } = parseSeedResponse(raw)
  const outcome = extractionOutcome(stopReason, shape)
  if (!outcome.settle) {
    // A read that did not finish is not a read. Each file goes back on the
    // transient budget (MAX_DOWNLOAD_ATTEMPTS, RETRY_AFTER_MINUTES), so a
    // persistent failure stops costing vision calls and shows as given up.
    for (const c of readOk) {
      const prior = priorRows.find(r => r.file_key === c.file_key)
      await markLedger(c, 'extraction_failed', (prior?.attempts || 0) + 1, runRef)
    }
    return answer({
      ok: false,
      error: outcome.error,
      stop_reason: stopReason,
      answer_chars: raw.length,
      parse_shape: shape,
      read: readOk.length,
      store_failed: storeFailed,
    })
  }
  const { survivors, rejected, reasons, raw_count } = filterSeeds(parsed, minBrandFit)

  // ── Keep ──────────────────────────────────────────────────────────────────
  let ideaFailures = 0
  let inserted = 0
  let recurrence = 0
  const creatorHits: string[] = []
  // Counted rather than hidden: a lane that keeps producing near-copies is
  // something Krish should see, not something the engine quietly filters.
  let verbatimRejects = 0
  // Files with an artifact row written this run, seed or not.
  const withArtifact = new Set<string>()
  const artifactErrors: string[] = []

  for (const seed of survivors as Seed[]) {
    const file = typeof seed.image_source === 'string' ? fileByName.get(seed.image_source) : undefined
    const hash = file?.hash || null
    const url = storyUrl(seed.source_url, hash)
    if (!url) { reasons['no_identifiable_source'] = (reasons['no_identifiable_source'] || 0) + 1; continue }

    const { data: rpc, error: rpcError } = await supabase.rpc('upsert_inspiration_seed', {
      p: {
        idea: seed.idea,
        thesis: seed.thesis,
        pillar_id: seed.pillar_id,
        distribution: seed.distribution ?? ['linkedin'],
        brand_fit_score: seed.brand_fit_score,
        confidence: seed.confidence,
        quality_score: seed.quality_score,
        temporal_class: seed.temporal_class,
        expires_in_days: seed.expires_in_days,
        source_label: seed.source_label,
        source_url: url,
        source_excerpt: String(seed.source_excerpt || '').slice(0, MAX_EXCERPT),
        source_ref: runRef,
        evidence_present: seed.evidence_present,
        image_source: seed.image_source ?? null,
        poster_name: seed.poster_name ?? null,
        poster_handle: seed.poster_handle ?? null,
        drive_file_id: file?.candidate.id ?? null,
      },
    })
    const action = (rpc as { action?: string } | null)?.action
    const ideaId = (rpc as { id?: string } | null)?.id || null
    if (rpcError || !ideaId || (action !== 'inserted' && action !== 'recurrence')) {
      ideaFailures++
      continue
    }
    if (action === 'inserted') inserted++
    else if (action === 'recurrence') recurrence++

    if (file) {
      const err = await writeArtifact(file, seed, url, model, ideaId)
      if (err) artifactErrors.push(err)
      else withArtifact.add(file.candidate.file_key)
    }

    // The creator join. A screenshot of a curated creator's post is the same
    // event the Tuesday scout would have found, so it counts on the same
    // register rather than in a second private tally.
    const handle = handleKey(seed.poster_handle) || handleKey(seed.poster_name)
    if (handle) {
      const match = creators.find(c => creatorMatches(c, seed))
      if (match) {
        await supabase.from('content_creators')
          .update({ posts_seen: (match.posts_seen || 0) + 1, last_post_url: url, last_post_at: new Date().toISOString() })
          .eq('id', match.id)
        creatorHits.push(match.name)

        // The same record the Tuesday scout writes, keyed by the post. If the
        // scout already found this post, the upsert lands on its row and Krish
        // saving a screenshot of it is one move rather than a second idea.
        const excerpt = String(seed.source_excerpt || '').slice(0, MAX_EXCERPT)
        const lift = verbatimCheck(`${seed.idea} ${seed.thesis}`, excerpt)
        if (!lift.ok) verbatimRejects++
        await supabase.from('creator_moves').upsert({
          creator_id: match.id,
          creator_slug: match.slug || handleKey(match.linkedin_slug) || handle,
          post_url: url,
          post_hash: postHash(excerpt),
          move: {},
          krish_angle: lift.ok ? String(seed.thesis || '').slice(0, 600) : null,
          excerpt,
          seen_via: 'screenshot',
          content_idea_id: ideaId,
        }, { onConflict: 'post_hash' })
      }
    }
  }

  // A file that produced no surviving seed is still read, and says so in its
  // own artifact row, so "read with nothing in it" is a recorded outcome rather
  // than an empty table that looks the same as a broken one.
  for (const f of fileByName.values()) {
    if (withArtifact.has(f.candidate.file_key)) continue
    const err = await writeArtifact(f, null, `https://drive.google.com/file/d/${f.candidate.id}/view`, model, null)
    if (err) artifactErrors.push(err)
    else withArtifact.add(f.candidate.file_key)
  }

  // A partial write cannot settle a batch. The bounded retry also covers an unattributed model result.
  const writesFailed = artifactErrors.length + storeFailed + ideaFailures
  for (const c of readOk) {
    const prior = priorRows.find(r => r.file_key === c.file_key)
    await markLedger(c, writesFailed ? 'write_failed' : null, writesFailed ? (prior?.attempts || 0) + 1 : 0, runRef)
  }
  return answer({
    // A run whose writes failed is a failed run, whatever else it did.
    ok: writesFailed === 0 && downloadFailed === 0,
    idea_write_failed: ideaFailures,
    ...(downloadFailed ? { error: 'download_failed' } : {}),
    ...(writesFailed ? { error: ideaFailures ? 'idea_write_failed' : 'artifact_write_failed' } : {}),
    stop_reason: stopReason,
    parse_shape: shape,
    artifacts_written: withArtifact.size,
    artifact_write_failed: artifactErrors.length,
    store_failed: storeFailed,
    listed,
    unreadable,
    seen_before: selection.seen_before,
    selected: selection.selected.length,
    deferred: selection.deferred.length,
    deferred_files: selection.deferred.map(d => d.name),
    download_failed: downloadFailed,
    read: readOk.length,
    seeds_returned: raw_count,
    survivors: survivors.length,
    rejected,
    rejected_reasons: reasons,
    inserted,
    recurrence,
    creator_matches: creatorHits,
    verbatim_rejects: verbatimRejects,
  })
}

export default withContentRun('inspiration_scan', handler)
