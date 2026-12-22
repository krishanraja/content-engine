import { atOrAfter } from '../../_checkedTime.js'
import { createHash } from 'node:crypto'
import { currentParent } from '../../board/_manifest.js'
import { checkedParent } from '../../_factGate.js'
import type { VercelRequest, VercelResponse } from '@vercel/node'
import { supabase } from '../../_supabase.js'
import { guardEngine, operatorBearerAllowed } from '../../_auth.js'
import { type Making, makingSteps, mergeMaking, parseMakingPatch, postFolderProblems, boundPostFolder } from '../../_making.js'
import { thumbnailOptionsProblems } from '../../_thumbOptions.js'
import { askChecksForPiece } from '../../_controlCenter.js'
import { MediaQualityError, qualifyMedia, readMediaRef } from '../../_mediaQuality.js'

import { verifiedMaking } from '../../_verifiedMaking.js'
import { followBinding, libraryFolderOk, movedFrom, postsDrive } from '../../_postFolder.js'
import { markPublished } from '../../inspiration/_cards.js'
import { recordIncident } from '../../_incidents.js'
import { cutVerdicts } from '../../board/_cuts.js'
import { mediaQualityEnforced, mediaQualityRollout } from '../../../../../packages/core/src/media-rollout.js'

// GET  /api/content-ideas/:id/making           where this piece is: the record and its steps
// POST /api/content-ideas/:id/making  body: a patch (apps/control-plane/api/_making.ts):
//        { workroom: {url}, publish_manager: {url}, visual_gate: {passed, problems},
//          script_check: {passed, problems, cuts, hashes: {long, short}}, pack: {folder, files, sent_at},
//          recordings: [{cut, path, seconds, script_sha256}], video_assets: [{cut, name, path, url}],
//          channels: {substack: {url}, youtube: null, ...}, session: {url, by},
//          teleprompter: {folder_id, folder_name, cuts: {long|short: {script_id, title, script_sha256,
//            sent_at, error, failed_at}}},
//          thumbnail_options: {set_sha256, options, grid_mock, verdict?} or {set_sha256, verdict | pick},
//          post_folder: {folder} }   binds the piece's post folder when nothing bound it yet; the answer's
//                                    making.post_folder is the one to use either way
//
// A pack under another folder than the one the piece is bound to (meta.making.post_folder, bound by the first pack or
// by a file Krish dropped on the production plan; api/_postFolder.ts) is refused: 409 post_folder_bound with `folder`,
// the bound name, so one piece is never spread across two folders in 3 Posts.
//
// thumbnail_options is the thumbnail-designer's set (scripts/post-pack/making.py thumbnails): a verdict or a pick
// whose files' sha256s are not the set's on the record is refused (409 thumbnail_options_unbound).
//
// teleprompter is where each cut's script is in Krish's teleprompter.com
// account (scripts/post-pack/teleprompter_send.py record, making.py
// teleprompter): one folder per piece, one script per cut, ids in upper case.
// Descript was retired on 2026-10-12 (Krish: "Descript is permanently gone,
// teleprompter.com is permanently in, connected via MCP here"): a descript
// patch is refused, and the descript field records written before then still
// hold is kept as it is and read by nothing.
//
// The GET answer also carries his Yes or Not this on each rendered cut
// (cut_verdicts, oldest first; board/_cuts.ts), which making.py show prints
// for the session making the next cut, and the piece's lane_slot, its series,
// so making.py scripts can pass it to the story check. The series line is
// retired since 2026-10-21 (house rule SERIES_OPENER): nothing is checked
// for it, and the series is only passed on.
//
// Every write lands on content_ideas.meta.making, so Control Center's realtime
// subscription on content_ideas shows it within a second. A Claude Code
// session writes with the engine key (scripts/post-pack/making.py); Krish's
// cookie writes when he ticks a channel off in Control Center. Nothing here
// sends, posts, spends or deletes: it records what was done, and by whom.
//
// The write is guarded on the row's updated_at (docs/CADENCE.md, "The row
// changes under a write"): when another write lands between this read and
// this write, nothing is written and the answer is 409 stale_row, so the
// caller sends its patch again and it is merged onto the fresh record.
// making.py retries once by itself.
//
// A step that lands closes nothing here. The engine asks Control Center's
// done-check sweep to look at the piece's open board items now
// (_controlCenter.ts), and the sweep closes the ones whose step is done.
// Krish, 2026-10-11: "I am happy to Clear(complete)/Bump/Purge things off my
// lists as I go but the rest should be automatically done." The answer's
// `closed` stays empty for one release, for callers that still read it, and
// `looked` names the items the sweep was asked to look at.
//
// A second round (the failure loop; Krish, 2026-11-04): when `rounds` rises to 2 or more, one engine_incidents row
// (kind second_round, stage cut) records it with the piece's preflight receipt as it stood. Never blocking.
//
// A posted channel (channels: {<name>: {...}}) also marks every Inspiration card use on this piece published
// (card_uses, api/inspiration/_cards.ts markPublished), so each card knows the cuts it shaped went out. A failed
// mark changes nothing written here and is said in `card_uses_problem`.

export default async function handler(req: VercelRequest, res: VercelResponse) {
  if (guardEngine(req, res, ['GET', 'POST'])) return

  const raw = req.query?.id
  const ideaId = Array.isArray(raw) ? raw[0] : raw
  if (!ideaId) return res.status(400).json({ ok: false, error: 'id required' })

  const readRow = () => supabase.from('content_ideas').select('id, idea, body, state, lane_slot, scheduled_for, meta, buried_at, updated_at').eq('id', ideaId).maybeSingle()
  let { data: row, error } = await readRow()
  if (error) return res.status(500).json({ ok: false, error: error.message })
  if (!row) return res.status(404).json({ ok: false, error: 'idea not found' })
  // A piece that moved after its folder was bound: the folder follows it first (_postFolder.ts followBinding: renamed in
  // Drive by its ID, waiting files moved, then the binding), so every writer reading or binding here gets the folder as
  // it is in Drive. When it cannot follow yet, the answer says so and a writer files nothing (post_folder_held).
  let folderHeld: string | null = null
  {
    const m = ((row as any).meta?.making ?? null) as Making | null
    const b = boundPostFolder(m)
    if (b && movedFrom(b, (row as any).scheduled_for)) {
      const who0 = typeof (req.body as any)?.by === 'string' && (req.body as any).by.trim() ? String((req.body as any).by).trim().slice(0, 60) : operatorBearerAllowed(req) ? 'Claude Code' : 'Krish'
      const f = await followBinding(supabase as never, postsDrive, ideaId, who0)
      if (f.state === 'held') folderHeld = f.why ?? 'the piece moved and its folder could not follow it yet'
      else {
        const again = await readRow()
        if (again.error || !again.data) return res.status(500).json({ ok: false, error: again.error?.message ?? 'idea not found' })
        row = again.data
      }
    }
  }
  const meta = ((row as any).meta && typeof (row as any).meta === 'object' ? (row as any).meta : {}) as Record<string, unknown>
  const prev = (meta.making || null) as Making | null

  const needsArticle = Boolean(meta.fact_check || prev?.pack?.parent_sha256)
  const article = String(row.body ?? '').replace(/\r\n?/g, '\n').trim()
  const retired = row.state === 'dropped' || Boolean(row.buried_at)
  const revision = !retired && needsArticle && article ? checkedParent(meta, String(row.body ?? '')) : null
  const checked = revision ? { parent_sha256: revision, text_sha256: createHash('sha256').update(article).digest('hex') } : null
  if (req.method === 'GET') {
    const current = await verifiedMaking(supabase, ideaId, prev)
    return res.status(200).json({ ok: true, idea_id: ideaId, state: (row as any).state, lane_slot: (row as any).lane_slot ?? null, media_quality_rollout: mediaQualityRollout().status, making: current, steps: makingSteps({ ...row, meta: { ...meta, making: current } } as any),
      // The folder in 3 Posts the piece is bound to now (followed to its day after a move), or null: every writer files
      // there. Held: the piece moved and its folder could not follow it yet, so a writer files nothing.
      // This snapshot lets the library writer refuse a restored or unreported article before any upload.
      ...(needsArticle || retired ? { checked_article: checked } : {}),
      pack_current: !folderHeld && currentParent(row as Record<string, unknown>),
      post_folder: folderHeld ? null : boundPostFolder(current),
      ...(folderHeld ? { post_folder_held: folderHeld } : {}),
      // An off-day piece he records: the option he approved and its exact words, which recording_match.py hears takes against.
      ...(meta.offday && typeof meta.offday === 'object' ? { offday: meta.offday } : {}),
      // His style picks on the board (meta.style, board/_style.ts): ve match reads his template pick (style.recipe) here
      // and keeps it over its own (Ruling, Krish, 2026-12-01: the board shows the matched template and he can override it).
      ...(meta.style && typeof meta.style === 'object' ? { style: meta.style } : {}),
      // His Yes or Not this on each rendered cut (board/_cuts.ts), oldest first: making.py show prints them for the
      // session making the next cut.
      cut_verdicts: cutVerdicts(meta) })
  }

  const now = new Date().toISOString()
  const body = (req.body || {}) as Record<string, unknown>
  const { patch, problems } = parseMakingPatch(body, now)
  if (problems.length) return res.status(400).json({ ok: false, error: 'bad_patch', problems })
  if (!Object.keys(patch).length) return res.status(400).json({ ok: false, error: 'empty_patch', problems: ['nothing to record'] })
  // A thumbnail verdict or pick is kept only on the set it names, with that set's exact files (_thumbOptions.ts).
  const unbound = thumbnailOptionsProblems(prev?.thumbnail_options, patch.thumbnail_options)
  if (unbound.length) return res.status(409).json({ ok: false, error: 'thumbnail_options_unbound', problems: unbound })
  // One piece, one post folder (_making.ts boundPostFolder; a moved piece followed above): the binding as it stands now,
  // its date put right after a move; a pack under any other folder is refused, never a second folder.
  if (patch.post_folder && !libraryFolderOk(patch.post_folder.folder)) {
    return res.status(400).json({ ok: false, error: 'bad_patch', problems: [`the library refuses the post folder "${patch.post_folder.folder}" (a real date and its day, a live series or off.day, and no test or canary title)`] })
  }
  // A writer about to file or pack waits while the folder cannot follow a move, never filing under the old date.
  if (folderHeld && (patch.post_folder || patch.pack)) return res.status(409).json({ ok: false, error: 'post_folder_held', problems: [folderHeld] })
  const bound = boundPostFolder(prev)
  const spread = postFolderProblems(prev, patch)
  if (spread.length) return res.status(409).json({ ok: false, error: 'post_folder_bound', folder: bound, problems: spread })
  // Bind or read, on a piece already bound: nothing to write, and the answer names the folder.
  if (Object.keys(patch).length === 1 && patch.post_folder && bound) {
    return res.status(200).json({ ok: true, idea_id: ideaId, unchanged: true, making: prev, post_folder: bound })
  }

  try {
    const cache = new Map()
    for (const asset of mediaQualityEnforced() ? patch.video_assets || [] : []) {
      if (!asset.sha256 || !asset.quality_receipt) throw new MediaQualityError('video needs exact bytes and an independent quality receipt')
      await qualifyMedia(supabase, { piece_id: ideaId, role: 'video', cut: asset.cut, artifact: { path: asset.path, sha256: asset.sha256 }, receipt: asset.quality_receipt }, cache)
      asset.quality_review = JSON.parse((await readMediaRef(supabase, asset.quality_receipt, cache, true)).text!)
      // Delivery links are immutable. A later working upload at the same path cannot replace them.
      asset.url = `https://content.krishraja.com/api/library/file?path=${encodeURIComponent(asset.path)}&sha256=${asset.sha256}&download=1`
    }
  } catch (e) { return res.status(e instanceof MediaQualityError ? 409 : 503).json({ ok: false, error: 'media_unqualified', problems: [e instanceof MediaQualityError ? e.message : 'review verification unavailable'] }) }

  const who = typeof body.by === 'string' && body.by.trim() ? body.by.trim().slice(0, 60) : operatorBearerAllowed(req) ? 'Claude Code' : 'Krish'
  // Derive the pin on the server. A later send receipt for the same build
  // must never silently re-parent an old pack after an edit.
  const reported = body.pack as Record<string, unknown>
  if (patch.pack && (needsArticle || retired || 'checked_text_sha256' in reported || 'checked_parent_sha256' in reported)) {
    const pack = patch.pack
    const prior = prev?.pack
    const sameBuild = !!prior && !!pack.pack_sha256 && prior.pack_sha256 === pack.pack_sha256
    if (!checked || !pack.pack_sha256 || reported.checked_text_sha256 !== checked.text_sha256
      || reported.checked_parent_sha256 !== checked.parent_sha256 || (pack.sent_at && !sameBuild)
      || !atOrAfter(now, pack.packed_at)
      || (sameBuild && (prior.parent_sha256 !== checked.parent_sha256 || prior.manifest_sha256 !== pack.manifest_sha256
        || prior.packed_at !== pack.packed_at || prior.files !== pack.files))
      || !atOrAfter(pack.packed_at, (meta.fact_check as { ran_at: string }).ran_at)
      || (prior?.pack_sha256 && !atOrAfter(pack.packed_at, prior.packed_at))) {
      return res.status(409).json({ ok: false, error: 'stale_pack', problems: ['Check the current article and rebuild its files before recording the pack.'] })
    }
    // Reporting the same build again cannot erase its first successful filing.
    if (sameBuild && prior.sent_at) pack.sent_at = prior.sent_at
    pack.parent_sha256 = checked.parent_sha256
  }
  const next = mergeMaking(prev, patch, who, now)
  const { data: written, error: upErr } = await supabase
    .from('content_ideas')
    .update({ meta: { ...meta, making: next }, updated_at: now })
    .eq('id', ideaId)
    .eq('updated_at', (row as any).updated_at)
    .select('id')
  if (upErr) return res.status(500).json({ ok: false, error: upErr.message })
  if (!written?.length) return res.status(409).json({ ok: false, error: 'stale_row', problems: ['the piece changed while this was being written; nothing was written, so send it again'] })
  const current = await verifiedMaking(supabase, ideaId, next)
  const after = { ...(row as any), meta: { ...meta, making: current } }
  // The sweep looks at the items waiting on this piece now. The write waits up
  // to 3 s for the ask (_controlCenter.ts, ASK_MS); a failed ask changes nothing.
  const look = await askChecksForPiece(ideaId)
  if (patch.rounds !== undefined && patch.rounds >= 2 && patch.rounds > (Number(prev?.rounds) || 0)) {
    await recordIncident(supabase, {
      kind: 'second_round', stage: 'cut', maker: 've', piece_id: ideaId, session_ref: `making:${who}`.slice(0, 300),
      preflight: Array.isArray(next.preflight) ? next.preflight : null,
      meta: { rounds: patch.rounds, previous_rounds: Number(prev?.rounds) || 0 }, client_ref: `rounds-${ideaId}-${patch.rounds}`,
    }, now)
  }
  const posted = Object.values(patch.channels || {}).some(Boolean)
  const usesProblem = posted ? await markPublished(supabase, ideaId, now) : null
  return res.status(200).json({ ok: true, idea_id: ideaId, media_quality_rollout: mediaQualityRollout().status, making: current, steps: makingSteps(after), closed: [], looked: look.keys,
    post_folder: boundPostFolder(next), ...(usesProblem ? { card_uses_problem: usesProblem } : {}) })
}
