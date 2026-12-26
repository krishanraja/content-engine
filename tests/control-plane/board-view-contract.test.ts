import { createHash } from 'node:crypto'
import { describe, expect, it } from 'vitest'
import { existsSync, readFileSync, writeFileSync } from 'node:fs'
import { approval, approvedAll } from './_approvals'
import { parseManifest, pressesOf, signOffsView } from '../../apps/control-plane/api/board/_signOffs'
import { buildView, type ViewInputs } from '../../apps/control-plane/api/board/_view'
import { JOBS, type JobName } from '../../apps/control-plane/api/board/_run'
import { VIEW_CONTRACT_VERSION, notModified, stableJson, viewEtag } from '../../apps/control-plane/api/board/_viewContract'
import { LIVE_BOARD_URL, liveBoardUrl } from '../../apps/control-plane/api/board/_liveBoard'
import { SCHEMA_PATH, compare, judge, validate } from '../../scripts/check-view-contract'
import { assetsOf, type DriveFile } from '../../apps/control-plane/api/board/_drivePosts'
import { parseDraft } from '../../apps/control-plane/api/board/_manifest'
import { parseEdition, sha256 as editionSha } from '../../apps/control-plane/api/board/_edition'
import { setDigest, THUMB_CHECKS } from '../../apps/control-plane/api/_thumbOptions'

// The Publish Board view's contract (Ruling, Krish, 2026-11-11: "make sure this is built such that when I make other
// updates to the publish board and content engine, they do not regress this work, they just elegantly upgrade the
// publish board in the content tab"). Control Centre's board reads GET /api/board/<Monday>/view; every view this
// engine builds must keep view.schema.json, and a removal or rename of anything in it fails here and in
// check:view-contract. The frozen fixture is what Control Centre pins (control-center tests/fixtures/board-view/).

type Body = Record<string, unknown>
/** Drive file and folder ids for the fixture's week (1.7.0). */
const DRIVE = { long: '1LongCutLongCutLongCut0001', thumb: '1ThumbThumbThumbThumb0001', monPost: '1MonPostMonPostMonPost001', tuePost: '1TuePostTuePostTuePost001',
  cover: '1CoverCoverCoverCover0001', slide: '1SlideSlideSlideSlide000', video: '1VideoVideoVideoVideo0002', videoOld: '1VideoVideoVideoVideo0001', note: '1NoteNoteNoteNoteNote0001' }
const dfile = (id: string, name: string, mimeType: string, modifiedTime: string, ms?: number): DriveFile =>
  ({ id, name, mimeType, modifiedTime, size: '1000', ...(ms ? { videoMediaMetadata: { durationMillis: String(ms), width: 1080, height: 1920 } } : {}) })
const SCHEMA = JSON.parse(readFileSync(SCHEMA_PATH, 'utf8')) as Body
const FIXTURE = 'apps/control-plane/api/board/fixtures/view.json'
const WEEK = '2026-11-16'
const MON = '8287846b-6618-4a19-9fb8-23ad4eca2718', WED = 'db9f9f6a-1092-49be-8024-f335e060305a', FRI = 'b019dbf8-8051-4cab-9b5e-2ad77b3f5118'
const SIGNED = '# Narrative lock\n\nThe arc.\n\nSigned by Krish: "Yes, this is the story", 2026-11-08'
const piece = (id: string, date: string, slot: string, making: Body = {}, meta: Body = {}) =>
  ({ id, idea: `Piece ${id.slice(0, 4)}. It says one thing.`, scheduled_for: date, lane_slot: slot, state: 'drafting', buried_at: null, body: '', updated_at: '2026-11-09T12:00:00Z', meta: { making, ...meta } })
const option = (id: string, extra: Body = {}) => ({ id, format: 'Meme video, 9:16', copy: `Option ${id}`, ...extra })
/** A meme template (1.24.0; Krish, 2026-11-17: "show me those in here? Then I could think of a funny caption for it"). */
const TEMPLATE: Body = { kind: 'meme', hook: 'The dog who cannot stop the doorbell', aim: 'humour', shape: 'story',
  template: { title: 'The dog who cannot stop the doorbell', clip: { url: 'https://v.redd.it/abc123/DASH_720.mp4', page: 'https://www.reddit.com/r/MemeTemplatesOfficial/comments/abc123/x/', poster: 'https://i.redd.it/abc123.jpg', seconds: 12.4 },
    found: { place: 'reddit', label: 'r/MemeTemplatesOfficial, top of the week', url: 'https://www.reddit.com/r/MemeTemplatesOfficial/comments/abc123/x/' },
    credit: 'u/someone on Reddit', what_happens: 'A dog runs to the door every time the bell rings, even when it is the TV.',
    why_it_works: 'Reversal: the helper reacts to every signal, which is what an over-eager AI agent does.', mechanism: ['reversal', 'personification'],
    moment: null, date: '2026-11-25' },
  caption_ideas: ['My AI agent when any email says "urgent"', 'Copilot hearing the word "quick" in a meeting'] }
const verdict = (day: string, id: string, side: Body) => ({ doc_id: `off-${day}-${id}`, updated_by: 'Krish', revision: 2, body: { use: 'offday', pick: `off-${day}-${id}`, day, ...side } })
const run = (job: JobName, state: 'queued' | 'running' | 'done' | 'failed') => ({ job, workflow: JOBS[job].workflow, state, started_at: '2026-11-09T17:00:00Z', updated_at: '2026-11-09T17:05:00Z', url: `https://github.com/krishanraja/content-engine/actions/runs/1`, event: 'repository_dispatch' })
const look = (id: string, name: string) => ({ id, name, pitch: `${name}, pitched.`, status: 'trial' })
const motion = (id: string, fits: string, krish_verdict: string, point_types: string[], formats = ['long_video', 'short_video'], ve_route = ['headline']) =>
  ({ id, name: `The ${id} style`, how: `How ${id} moves.`, rules: [`${id} rule one`, `${id} rule two`], point_types, formats, fits, krish_verdict, ve_route })

/** Monday's why-ladder as research filing keeps it (meta.whys, _whys.ts; 1.34.0). */
const WHYS: Body = {
  checked_at: '2026-11-15T09:30:00Z', material_id: 'm-research',
  ladder: { schema: 'why-ladder/1', question: 'Why did the cheap model get dearer?', series: 'follow_the_money',
    rungs: [1, 2, 3].map(n => ({ n, question: `Why ${n}?`, answer: `Because of cause ${n}.`, strength: n === 3 ? 'open' : 'documented', counter: { text: 'A rival view.' },
      evidence: n === 3 ? [] : [{ url: 'https://sec.gov/a', domain: 'sec.gov', date: '2026-11-01', quote: 'q' }, ...(n === 2 ? [] : [{ url: 'https://reuters.com/b', domain: 'reuters.com', date: '2026-11-02', quote: 'q' }])],
      stop: n === 3 ? 'evidence_exhausted' : null })),
    landing: { shows: 'The price follows who owns the meter.', open_question: 'Which of your tools is metered by someone else?' } },
  problems: [{ rung: 2, problem: 'Why 2 needs a second source' }],
}

/** The week's edition (1.35.0), as the Friday run packages it (content-engine-edition/2: the week's question and the week
 *  in numbers, both kept empty of sources here so the frozen view does not move), cut to one piece and one item. */
const EDITION: Body = {
  schema: 'content-engine-edition/2', edition_date: '2026-11-21', week_of: WEEK, name: 'makeyourmindup weekly',
  subject: 'The cheap model got dearer, and who pays for it', preview_text: 'The week\'s piece, then the creative news, checked.',
  checks: { kill_list: 'pass', sources: 'pass', voice: 'pass', words: 312 },
  sections: [
    { kind: 'opener', text: 'This week we followed one price. Here it is.', signed: false },
    { kind: 'contents', lines: ['Monday: who pays when the cheap model gets dearer.', 'Also: music.'] },
    { kind: 'thread', question: 'Who pays when the cheap model gets dearer?', paragraphs: ['One price moved. Who pays?'], pieces: ['mon'], evidence: [], figure: null },
    { kind: 'piece', day: 'mon', label: 'Monday: who pays', title: 'Piece 8287. It says one thing.', summary: 'A summary.', url: 'https://example.org/p/mon', video_url: null, cover: { url: 'https://example.org/c.png', alt: 'A cover.' } },
    { kind: 'numbers', items: [], counts: { stories: 1, by_industry: [{ industry: 'Music', stories: 1 }] }, card: null },
    { kind: 'news', groups: [{ topic: 'Music', items: [{ text: 'A label licensed its catalogue.', source_name: 'Example Records', source_url: 'https://example.org/records', quote: 'We licensed it.', checked_at: '2026-11-20T15:00:00Z' }] }] },
    { kind: 'pass_it_on', text: 'Forward it to one person.', url: 'https://home.makeyourmindup.ai/subscribe' },
    { kind: 'close', text: 'That is the week.' },
  ],
}

/** Friday's thumbnail options (1.16.0): three options, each file's review copy in Drive, the critic's pick B and C held. */
function thumbSet() {
  const sha = (s: string) => createHash('sha256').update(s).digest('hex')
  const drive = (s: string) => `1Thumb${s}${'x'.repeat(24 - s.length)}`
  const options = (['a', 'b', 'c'] as const).map(id => ({ id, note: `Option ${id}: the proof ${id === 'a' ? 'wide' : id === 'b' ? 'ringed' : 'narrow'}`,
    files: (['wide', 'tall'] as const).map(shape => ({ shape, file: `options/${id}/thumb-${shape}-${shape === 'wide' ? '1280x720' : '1080x1920'}.jpg`, sha256: sha(`${id}${shape}`), drive_id: drive(`${id}${shape}`) })) }))
  const checks = (fail?: string) => Object.fromEntries(THUMB_CHECKS.map(k => [k, k === fail ? 'fail' : 'pass']))
  return {
    set_sha256: setDigest(options), drawn_at: '2026-11-19T18:00:00Z', skin: 'receipt', headline: 'Voters said no to the power bill', options,
    grid_mock: { sha256: sha('mock'), past_read: 5, note: 'Each option in your grid beside the last five posted covers.', drive_id: drive('mock') },
    verdict: { reviewer: 'thumbnail-critic', reviewed_at: '2026-11-19T18:10:00Z', best: 'b', blocking: false, options: options.map(o => ({ id: o.id, files: o.files.map(f => ({ file: f.file, sha256: f.sha256 })),
      checks: checks(o.id === 'a' ? 'readable_at_grid' : o.id === 'c' ? 'logos_named' : undefined), blocking: o.id === 'c',
      findings: o.id === 'a' ? ['fix: readable_at_grid: the second line is small at grid size'] : o.id === 'c' ? ['block: logos_named: a logo the headline does not name'] : [] })) },
    at: '2026-11-19T18:10:00Z', by: 'Claude Code',
  }
}

/** One week with every part of the view in it: media, a run, a path at each step, a revised off-day option, reviews. */
function full(): ViewInputs {
  // 1.7.0: the cut and its thumbnail carry their Drive links (the making record's url), and the piece files into its post.
  const cut = { cut: 'long', path: '3 Posts/mon/long.mp4', sha256: 'a'.repeat(64), at: '2026-11-16T08:00:00Z', seconds: 412, url: `https://drive.google.com/file/d/${DRIVE.long}/view`,
    thumbnail: { path: '3 Posts/mon/long.jpg', url: `https://drive.google.com/file/d/${DRIVE.thumb}/view` } }
  const i: ViewInputs = {
    week: WEEK, now: new Date('2026-11-16T09:00:00Z'),
    pieces: [
      piece('5b726fc3-ac63-4607-9293-3257b4ecc75c', '2026-11-16', 'mind_the_gap'),
      piece(MON, '2026-11-16', 'follow_the_money', { video_assets: [cut], workroom: 'done', draft: 'done', scripts: 'done', pack: { folder: '2026-11-16 Mon follow.the.money - The fixture' } },
        { materials: [{ id: 'm1', title: 'Storyboard: Monday', kind: 'paste', content: 'x', at: '2026-11-15T10:00:00Z' }], look: { production: 'face-with-proof', experiment: null, inspiration: [], at: '2026-11-15T10:00:00Z' },
          // 1.4.0: his motion pick and a "Not this" on a caption style.
          style: { motion: 'ladder', captions: null, rejected: { motion: [], captions: ['beast'] }, by: 'Krish', at: '2026-11-15T11:00:00Z' },
          // 1.6.0: his Not this on the long cut, with his words.
          cut_verdicts: [{ media_id: 'a'.repeat(64), cut: 'long', verdict: 'not_this', words: 'The open drags. Start on the number.', sha256: 'a'.repeat(64), path: '3 Posts/mon/long.mp4', by: 'Krish', at: '2026-11-16T08:40:00Z' }],
          // 1.34.0: the why-ladder read from its research, one rung still short of a second source.
          whys: WHYS }),
      piece(WED, '2026-11-18', 'under_the_hood', {}, { materials: [{ id: 'm2', title: 'WIRED: a source', kind: 'paste', content: 'x', at: '2026-11-14T10:00:00Z' }] }),
      // 1.16.0: Friday's thumbnail options wait on his pick.
      piece(FRI, '2026-11-20', 'mind_the_gap', { thumbnail_options: thumbSet() }),
    ],
    picks: [{ doc_id: 'mon-scripts', updated_by: 'Krish', body: { approved: true, piece_id: MON } }],
    queue: [verdict('tue', 'povteach', { idea: { verdict: 'improve', words: 'Change the caption', sha256: 'a'.repeat(64) } }),
      verdict('thu', 'lookalikes', { idea: { verdict: 'improve', words: 'x', sha256: 'b'.repeat(64) } })],
    history: [{ collection: 'picks', doc_id: 'mon', updated_at: '2026-11-15T10:00:00Z', updated_by: 'Krish' }],
    runs: { 'make-piece': run('make-piece', 'running'), 'offday-revise': run('offday-revise', 'done') },
    north_star: { current: 3, target: 8 },
    ideas: {
      days: { wed: [{ id: WED, so_what: 'Why it matters', story: 'The story', style: { production: 'face-with-proof', script: 'fry-explainer', experiment: { format: 'kinetic-movement', why: 'Because it moves.' } } }] },
      offdays: { tue: [option('povteach', { revised: { side: 'idea', words: 'his words' }, drive: `https://drive.google.com/drive/folders/${DRIVE.tuePost}` })], thu: [option('lookalikes'), option('doorbell', TEMPLATE)],
        sat: [option('goodnews', { weekly: 'good_news', stories_due: '2026-11-19', decided: 'Signed off (Krish, 15 Nov).', stories: [1, 2, 3, 4, 5].map(n => ({
          headline: `Story ${n}`, what: 'What happened.', why: 'Why it helps.', date: '2026-11-18', source: { label: 'The source', url: `https://example.org/${n}` }, media: { kind: 'photo', url: `https://example.org/${n}.jpg` } })) })] },
    },
    locks: { mon: SIGNED, wed: SIGNED, fri: null },
    research_files: { wed: true },
    formats: { script: [look('fry-explainer', 'The Hannah Fry explainer')], production: [look('face-with-proof', 'Face-led'), look('kinetic-movement', 'Everything moves')] },
    // 1.4.0: the bank's motion styles, and Friday's creative direction he signed.
    motion: [motion('ladder', 'often', 'liked', ['number', 'comparison']), motion('data-story', 'often', 'untested', ['number', 'sequence']),
      motion('shape-morph', 'sometimes', 'untested', ['transformation']), motion('full-visual', 'sometimes', 'untested', ['mechanism'], ['short_video']),
      motion('pixel-retro', 'rarely', 'not for us', ['mood']), motion('toy-3d', 'sometimes', 'untested', ['product'], ['long_video', 'short_video'], ['needs_device'])],
    specs: { fri: { schema_version: 2, piece_id: FRI, signed: { by: 'Krish', said: 'Yes, make it', on: '2026-11-15', script_sha256: 'c'.repeat(64) },
      style: { motion: { module: 'data-story', reason: 'one number per beat' }, points: ['number'] }, brand: { caption_theme: 'art-directed' } } },
    inspiration: { cards: [{ id: 'c1', name: 'clip.mp4', words: 'I like how it is lit.', saved: '2026-11-01T00:00:00Z' }], unread: 3 },
    // Two sessions on Monday's piece, two screen grabs and a corpus on it, and a picture on Tuesday with no piece yet (1.1.0).
    overlay: {
      sessions: [
        { session_id: 'board-kxqp', scope: MON, piece_id: MON, day: 'mon', surface: 'claude-code', label: null, by: 'Claude Code', step: 'board', doing: 'Drafting the 90-second script', last_kind: 'progress', state: 'working', started_at: '2026-11-16T08:10:00Z', last_at: '2026-11-16T08:50:00Z', lease_until: '2026-11-16T09:20:00Z', events: 4 },
        { session_id: 'look-tzrw', scope: MON, piece_id: MON, day: 'mon', surface: 'claude-ai', label: null, by: 'claude.ai', step: 'look', doing: 'Filed two frames for the look', last_kind: 'done', state: 'done', started_at: '2026-11-16T07:00:00Z', last_at: '2026-11-16T07:40:00Z', lease_until: '2026-11-16T07:40:00Z', events: 3 },
      ],
      materials: [
        { id: '11111111-2222-4333-8444-555555555555', scope: MON, piece_id: MON, week: WEEK, day: 'mon', key: 'sha:x', version: 1, kind: 'screenshot', role: 'inspiration', title: 'Screen grab one', bytes: 182000, content_type: 'image/png', storage: 'bucket', added_by: 'Krish', at: '2026-11-15T21:00:00Z' },
        { id: '22222222-3333-4444-8555-666666666666', scope: MON, piece_id: MON, week: WEEK, day: 'mon', key: 'sha:y', version: 1, kind: 'screenshot', role: 'inspiration', title: 'Screen grab two', bytes: 201000, content_type: 'image/png', storage: 'bucket', added_by: 'Krish', at: '2026-11-15T21:01:00Z' },
        { id: '33333333-4444-4555-8666-777777777777', scope: MON, piece_id: MON, week: WEEK, day: 'mon', key: 'corpus', version: 2, kind: 'corpus', role: 'research', title: 'Oracle research corpus', bytes: 48000, content_type: null, storage: 'text', added_by: 'Claude Code', at: '2026-11-15T20:00:00Z' },
        { id: '44444444-5555-4666-8777-888888888888', scope: `day:${WEEK}/tue`, piece_id: null, week: WEEK, day: 'tue', key: 'sha:z', version: 1, kind: 'image', role: 'inspiration', title: 'Tuesday reference', bytes: 90000, content_type: 'image/jpeg', storage: 'bucket', added_by: 'Krish', at: '2026-11-15T19:00:00Z' },
        // 1.41.0: research for ideas with no piece yet. Two documents on Tuesday name its idea (one with a hostile title), one
        // on Wednesday names an idea this board does not have, and Thursday's ideas have none (_ideaResearch.ts).
        { id: '55555555-6666-4777-8888-999999999999', scope: `day:${WEEK}/tue`, piece_id: null, week: WEEK, day: 'tue', key: 'sha:r1', version: 1, kind: 'research', role: 'research', title: 'Dossier: the POV that teaches', note: 'idea: off-tue-povteach\n9 sources, 5 of them primary.', sha256: 'd1'.repeat(32), bytes: 41000, content_type: null, storage: 'text', added_by: 'Claude Code', at: '2026-11-15T18:00:00Z' },
        { id: '66666666-7777-4888-8999-aaaaaaaaaaaa', scope: `day:${WEEK}/tue`, piece_id: null, week: WEEK, day: 'tue', key: 'sha:r2', version: 1, kind: 'research', role: 'research', title: 'Fact check: <img src=x onerror=alert(1)> & "the POV"', note: 'idea: off-tue-povteach\n<script>alert(1)</script> Two claims corrected.', sha256: 'd2'.repeat(32), bytes: 6200, content_type: null, storage: 'text', added_by: 'Claude Code', at: '2026-11-15T18:30:00Z' },
        { id: '77777777-8888-4999-8aaa-bbbbbbbbbbbb', scope: `day:${WEEK}/wed`, piece_id: null, week: WEEK, day: 'wed', key: 'sha:r3', version: 1, kind: 'research', role: 'research', title: 'Dossier: an idea that left the board', note: 'idea: off-wed-gone', sha256: 'd3'.repeat(32), bytes: 38000, content_type: null, storage: 'text', added_by: 'Claude Code', at: '2026-11-15T17:00:00Z' },
      ],
    },
    // 1.2.0: his comments, Growth's ticks and the week's change signal; a second piece on Monday; the weekly good news.
    comments: [{ doc_id: 'desk-mon-cut-1', updated_by: 'Krish', updated_at: '2026-11-16T08:30:00Z', body: { thread_id: 'desk-mon-cut-1', anchor: 'desk:mon:cut', text: 'Love the open.', at: '2026-11-16T08:30:00Z' } }],
    ticks: [{ tick_id: 'mon-shorts', updated_by: 'growth', body: { done: true, day: 'mon', step: 'shorts', label: 'YouTube Shorts', at: '2026-11-16T09:00:00Z', posts: [{ url: 'https://www.youtube.com/shorts/x' }] } }],
    revision: 7,
    approvals: [],
    // 1.8.0: Monday's piece's draft manifest, which his Approve for publish binds.
    drafts: { [MON]: parseDraft(Buffer.from(`${JSON.stringify({ schema: 'content-engine-piece-manifest/1', piece_id: MON, qa: { state: 'passed', checked_at: '2026-11-16T07:00:00Z' },
      assets: [{ name: 'short_video', drive_id: DRIVE.long, sha256: '1'.repeat(64), order: 1 }, { name: 'vertical_cover', drive_id: DRIVE.cover, sha256: '2'.repeat(64), order: 2 }],
      channels: { tiktok: { words: 'Synthetic caption.', alt_text: null, assets: ['short_video'], cover: { asset: 'vertical_cover', sha256: '2'.repeat(64), cover_offset_ms: null } } } }, null, 1)}\n`), MON)! },
    // 1.35.0: the week's edition on Saturday, waiting on his Approve for send (_edition.ts).
    edition: (() => {
      const bytes = Buffer.from(`${JSON.stringify(EDITION, null, 2)}\n`)
      return { draft: parseEdition(bytes, '2026-11-21')!, bytes, preview: { object_key: 'files/preview.html', sha256: editionSha('preview') } }
    })(),
    // 1.7.0: the week's posts in Drive: Monday's piece's post, and Tuesday's off-day post with a carousel, a meme video in
    // two versions and its words (_drivePosts.ts).
    drive_posts: [
      { id: DRIVE.monPost, name: '2026-11-16 Mon follow.the.money - The fixture', url: `https://drive.google.com/drive/folders/${DRIVE.monPost}`, date: '2026-11-16',
        assets: assetsOf([{ folder: '3 Video', file: dfile(DRIVE.long, 'The fixture - wide 16x9.mp4', 'video/mp4', '2026-11-16T08:00:00Z', 412000) },
          { folder: '2 Covers and images', file: dfile(DRIVE.cover, 'square-1080x1080.png', 'image/png', '2026-11-16T08:01:00Z') }]) },
      { id: DRIVE.tuePost, name: '2026-11-17 Tue off.day - POV teach', url: `https://drive.google.com/drive/folders/${DRIVE.tuePost}`, date: '2026-11-17',
        assets: assetsOf([
          ...[1, 2, 3].map(n => ({ folder: '4 Social', file: dfile(`${DRIVE.slide}${n}`, `teach-card-${n}.png`, 'image/png', '2026-11-16T10:00:00Z') })),
          { folder: '4 Social', file: dfile(`${DRIVE.slide}9`, 'teach-card-1.png', 'image/png', '2026-11-15T10:00:00Z') },
          { folder: '', file: dfile(DRIVE.video, 'POV teach - tall 9x16 - black v2.mp4', 'video/mp4', '2026-11-16T11:00:00Z', 19000) },
          { folder: '', file: dfile(DRIVE.videoOld, 'POV teach - tall 9x16 - Shorts, Reels.mp4', 'video/mp4', '2026-11-15T11:00:00Z', 19000) },
          { folder: '4 Social', file: dfile(DRIVE.note, 'post-description.txt', 'text/plain', '2026-11-15T11:00:00Z') }]) },
    ],
  }
  // 1.9.0: the one place every off-day item's day lives (offday_items): one of Growth's options, which he moved to
  // Thursday, still scheduled on Instagram for the Wednesday it left; every plan option untouched (a slate item).
  i.items = [{ item: `growth:${WEEK}:aiintern`, source: 'growth', origin_week: WEEK, option_id: 'aiintern',
    option: { id: 'aiintern', format: 'Meme, 1 image, 4:5', copy: 'The AI intern asks for a raise.', source: 'Growth: memes', by: 'growth' },
    state: 'approved', week: WEEK, day: 'thu', date: '2026-11-19', doc: 'queue/off-thu-aiintern', piece_id: null, drive_folder: null,
    // Growth's own record of it (1.9.0): made, and still scheduled on Instagram for the Wednesday it left.
    posts: [{ state: 'made', channel: null, due_at: null, url: null, at: '2026-11-15T12:00:00.000Z', buffer_post_id: null },
      { state: 'scheduled', channel: 'instagram', due_at: '2026-11-18T17:30:00.000Z', url: null, at: '2026-11-15T12:05:00.000Z', buffer_post_id: 'b1' }],
    followed: {}, version: 3, placed_by: 'Krish', placed_at: '2026-11-15T10:00:00Z' }]
  // 1.11.0: the three video sign-off cards, one sound approved and written, one frame he said no to, Gate 2 waiting.
  i.sign_offs = signOffsFixture()
  // The ideas gate (1.3.0): every piece and the weekly good news stand for ones he approved, so the frozen fixture has no
  // held line (Control Centre's pinned copy draws it as is); the states below hold some.
  return { ...i, approvals: [...approvedAll(WEEK, i.pieces), approval(WEEK, 'sat', 'goodnews', { doc: 'queue/off-sat-goodnews' }),
    approval(WEEK, 'thu', 'aiintern', { doc: 'queue/off-thu-aiintern' })] }
}

/** Synthetic sign-off cards (_signOffs.ts): every name, hash and Drive id is invented. */
function signOffsFixture() {
  const sha = (s: string) => createHash('sha256').update(s).digest('hex')
  const file = (n: string) => ({ file_id: `1FixtureDriveFile${n}`, url: `https://drive.google.com/file/d/1FixtureDriveFile${n}/view` })
  const m = parseManifest(JSON.stringify({ schema: 've-sign-offs/1', cards: [
    { id: 'sfx', title: 'Sound effects', ask: 'Approve each sound you would use.', presses: 'each', writes: 'config/sfx-approved.json', items: [
      { id: 'thud', title: 'Impact, thud', kind: 'audio', mime: 'audio/wav', sha256: sha('thud'), drive: file('A'), slot: 'slam', use: 'A card slams in', seconds: 2.1, provider: 'Epidemic Sound', provider_id: 'fixture-1' },
      { id: 'ding', title: 'Desk bell', kind: 'audio', mime: 'audio/wav', sha256: sha('ding'), drive: file('B'), slot: 'count', use: 'A count lands', seconds: 1.2, provider: 'Epidemic Sound', provider_id: 'fixture-2' }] },
    { id: 'golden', title: 'Golden frames', ask: 'Approve the frames that set the bar.', presses: 'each', want: { min: 5, max: 10 }, writes: 'config/ve/golden-frames.json', items: [
      { id: 'mon02-tall-00178', title: 'The quote, its phrase lit', kind: 'image', mime: 'image/jpeg', sha256: sha('g1'), drive: file('C'), piece: 'The fixture', date: '2026-11-02', shape: 'tall 9:16', at: '0:17.9', at_s: 17.87, cut: 'short', cut_sha256: sha('cut') }] },
    { id: 'gate2', title: 'Gate 2: face-with-proof at 16:9', ask: 'One press for the four frames.', presses: 'card', lock: 'face-with-proof@16:9', note: 'A target, not a ve render yet.', items: ['hook', 'face', 'proof', 'close'].map((b, k) => (
      { id: b, beat: b, title: `The ${b} beat`, kind: 'image', mime: 'image/jpeg', sha256: sha(b), drive: file(`G${k}`), at: `0:0${k}.0` })) },
  ] }))
  const presses = pressesOf([
    { doc_id: 'signoff-sfx', updated_by: 'Krish', body: { kind: 'sign_off', card: 'sfx', presses: [{ card: 'sfx', item: 'thud', verdict: 'approve', sha256: sha('thud'), words: null, at: '2026-11-13T10:00:00Z', by: 'Krish' }] } },
    { doc_id: 'signoff-golden', updated_by: 'Krish', body: { kind: 'sign_off', card: 'golden', presses: [{ card: 'golden', item: 'mon02-tall-00178', verdict: 'not_this', sha256: sha('g1'), words: 'Too busy.', at: '2026-11-13T10:01:00Z', by: 'Krish' }] } },
  ])
  return signOffsView(m, presses, { sfx: { approved: [{ id: 'thud', sha256: sha('thud') }] }, golden: { slots: [] }, lock: { formats: {}, drafts: {} } })
}

const states = (): ViewInputs[] => {
  // The ideas gate: one state holds the second Monday piece and the good news (no approval), one cannot read the
  // approvals at all, so every piece is held.
  const f = full()
  return [
    f,
    { ...f, approvals: f.approvals!.filter(a => a.idea_id !== '5b726fc3-ac63-4607-9293-3257b4ecc75c' && a.idea_id !== 'goodnews') },
    { ...f, pieces: [], ideas: null, runs: {}, north_star: null },
    { ...f, runs: { 'make-piece': run('make-piece', 'failed'), 'saturday-goodnews': run('saturday-goodnews', 'queued') } },
    { ...f, ideas: { offdays: { tue: [option('povteach')], thu: [], sat: [option('goodnews')] } }, queue: [] },
    { ...f, queue: [verdict('tue', 'povteach', { idea: { verdict: 'approve', words: null, sha256: 'a'.repeat(64) } })],
      approvals: [...f.approvals!, approval(WEEK, 'tue', 'povteach', { doc: 'queue/off-tue-povteach' })] },
    { ...f, approvals: null },
  ]
}
const served = (i: ViewInputs) => JSON.parse(JSON.stringify({ ok: true, ...buildView(i) })) as Body

/** Long prompts shortened, so the pinned copy stays small; shape and kinds untouched. */
function shorten(v: unknown): unknown {
  if (typeof v === 'string') return v.length > 240 ? `${v.slice(0, 240)}…` : v
  if (Array.isArray(v)) return v.map(shorten)
  if (v && typeof v === 'object') return Object.fromEntries(Object.entries(v).map(([k, x]) => [k, shorten(x)]))
  return v
}

describe('the Publish Board view contract', () => {
  it('carries the schema version on every view', () => {
    expect(SCHEMA['x-contract-version']).toBe(VIEW_CONTRACT_VERSION)
    for (const s of states()) expect(buildView(s).contract_version).toBe(VIEW_CONTRACT_VERSION)
  })

  it('keeps the schema in every state the week can be in', () => {
    for (const s of states()) expect(validate(SCHEMA, served(s))).toEqual([])
    const v = served(full()) as { days: Array<Body> }
    // The full week really carries the optional parts, so the schema has been held against them.
    expect(v.days.some(d => Array.isArray(d.media) && d.media.length === 2)).toBe(true)
    // 1.6.0: every cut carries his Yes and Not this and his latest answer; a thumbnail carries neither.
    const media = v.days.flatMap(d => d.media as Body[])
    for (const m of media) {
      if (m.kind === 'cut') expect([m.presses?.yes?.op, m.presses?.not_this?.op, m.presses?.not_this?.words?.required]).toEqual(['cut-verdict', 'cut-verdict', true])
      else expect([m.presses, m.verdict]).toEqual([undefined, undefined])
    }
    expect(media.find(m => m.kind === 'cut')?.verdict).toEqual({ said: 'not_this', words: 'The open drags. Start on the number.', at: '2026-11-16T08:40:00Z' })
    expect(v.days.some(d => d.run)).toBe(true)
    // 1.16.0: Friday's thumbnail options, each file a same-site Drive path with its sha256, the critic's line, Pick on
    // the two it does not hold, Not this on the set, and Pick the thumbnail as the piece's decision.
    const fri = v.days.find(d => d.day === 'fri') as any
    expect(fri.thumbs.state).toBe('awaits_pick')
    expect(fri.thumbs.options.map((o: any) => [o.id, o.critic.best, o.critic.blocking, o.press?.body?.option ?? null])).toEqual([['a', false, false, 'a'], ['b', true, false, 'b'], ['c', false, true, null]])
    expect(fri.thumbs.options[0].files.map((f: any) => [f.shape, f.src])).toEqual([['tall', `/api/board/${WEEK}/drive/1Thumbatallxxxxxxxxxxxxxxxxxxx`], ['wide', `/api/board/${WEEK}/drive/1Thumbawidexxxxxxxxxxxxxxxxxxx`]])
    expect(fri.thumbs.options[0].critic.line).toBe('Passes 6 of 7 checks. The second line is small at grid size.')
    expect(fri.thumbs.not_this.words).toEqual({ path: 'words', ask: 'What should the new ones do differently? (optional)', required: false })
    const friItem = (served(full()) as any).model.days.find((d: any) => d.day === 'fri').items[0]
    expect([friItem.next.label, friItem.next.op, friItem.decision, friItem.next.choose.options.map((o: any) => o.value)]).toEqual(['Pick the thumbnail', 'thumb-pick', true, ['b', 'a']])
    expect(v.days.filter(d => d.day !== 'fri').every(d => d.thumbs === null)).toBe(true)
    // 1.11.0: the sign-off cards ride on every week, each sample with its preview, its Drive link and his answer.
    const so = (served(full()) as Body).sign_offs as any
    expect(so.cards.map((c: any) => [c.id, c.state])).toEqual([['sfx', 'waiting'], ['golden', 'answered'], ['gate2', 'waiting']])
    expect(so.cards[0].items[0]).toMatchObject({ verdict: { said: 'approve' }, written: true, presses: { approve: { op: 'sign-off' } } })
    expect(so.cards[2].presses.approve.body.item).toBe('*')
    expect(v.days.some(d => Array.isArray(d.reviews) && d.reviews.length)).toBe(true)
    expect(v.days.some(d => d.path)).toBe(true)
    // 1.4.0: every path carries its style choices, each option with its press.
    const styled = v.days.map(d => (d.path as Body | undefined)?.style as Body | undefined).filter(Boolean) as Body[]
    expect(styled.length).toBe(3)
    for (const st of styled) for (const layer of ['motion', 'captions', 'treatment']) expect(((st[layer] as Body).options as Body[]).length).toBeGreaterThan(0)
    // 1.3.0: every approved piece says so, and a state with held lines keeps the schema too.
    expect(v.days.flatMap(d => d.pieces as Body[]).every(p => p.approval && /^Approved by you, /.test(p.approval.label))).toBe(true)
    expect(states().some(st => (served(st).days as Body[]).some(d => (d.held as unknown[]).length > 0))).toBe(true)
    // 1.7.0: every cut and thumbnail carries its Drive link; the day's posts carry every asset with its Drive file, a
    // carousel's slides in order with the older one kept, a video's older version, and the option the post was made for.
    for (const m of media) expect(m.drive).toEqual({ file_id: m.kind === 'cut' ? DRIVE.long : DRIVE.thumb, url: `https://drive.google.com/file/d/${m.kind === 'cut' ? DRIVE.long : DRIVE.thumb}/view` })
    const tue = v.days.find(d => d.day === 'tue')!.posts as Array<Body & { assets: Array<Body & { slides?: Body[]; versions: Body[] }> }>
    expect(tue.map(p => [p.option, p.piece_id])).toEqual([['povteach', null]])
    expect(tue[0]!.assets.map(a => [a.kind, a.title, (a.slides || []).map(x => x.title), a.versions.map(x => x.title)])).toEqual([
      ['video', 'POV teach - tall 9x16 - black v2.mp4', [], ['POV teach - tall 9x16 - Shorts, Reels.mp4']],
      ['carousel', '3 slides', ['teach-card-1.png', 'teach-card-2.png', 'teach-card-3.png'], ['teach-card-1.png']],
      ['note', 'post-description.txt', [], []],
    ])
    expect((v.days.find(d => d.day === 'mon')!.posts as Body[]).map(p => p.piece_id)).toEqual([MON])
    expect((v.days.find(d => d.day === 'tue')!.options as Body[]).find(o => o.id === 'povteach')!.post).toBe(DRIVE.tuePost)
    expect(served({ ...full(), drive_posts: null }).days.map((d: Body) => d.posts)).toEqual([null, null, null, null, null, null])
    expect((served({ ...full(), drive_posts: null }).sources as Body).drive).toBe(false)
    // 1.8.0: Monday's manifest waits on his Approve for publish, its press bound to the draft's sha256, and leads the day.
    const mon = v.days.find(d => d.day === 'mon')!
    const manifest = mon.manifest as Body & { press: Body; assets: Body[] }
    expect([manifest.state, manifest.assets.map(a => a.name), manifest.press.id, (manifest.press.body as Body).manifest_sha256]).toEqual(['waiting', ['short_video', 'vertical_cover'], 'mon-publish', manifest.sha256])
    expect((mon.actions as Body[])[0]).toEqual(manifest.press)
    expect(v.days.filter(d => d.day !== 'mon').every(d => d.manifest === null)).toBe(true)
  })

  it('fails a view that drops or renames anything the schema promises', () => {
    const v = served(full())
    const day = (v.days as Body[])[0]!
    const cases: Array<[string, (x: Body) => void]> = [
      ['week', x => { delete x.week }],
      ['days', x => { (x.days as unknown[]).pop() }],
      ['day.who', x => { delete ((x.days as Body[])[0]!).who }],
      ['day.next renamed', x => { const d = (x.days as Body[])[0]!; d.next_step = d.next; delete d.next }],
      ['day.actions', x => { delete ((x.days as Body[])[2]!).actions }],
      ['action.label', x => { delete (((x.days as Body[])[2]!.actions as Body[])[0]!).label }],
      ['run action job', x => { const a = ((x.days as Body[]).flatMap(d => d.actions as Body[])).find(a => a.kind === 'run')!; delete a.job }],
      ['media.id', x => { delete (((x.days as Body[])[0]!.media as Body[])[0]!).id }],
      ['path.steps', x => { delete ((x.days as Body[])[0]!.path as Body).steps }],
      ['yours.next', x => { delete ((x.yours as Body[])[0]!).next }],
      ['moved.text', x => { delete ((x.moved as Body[])[0]!).text }],
      ['contract_version', x => { delete x.contract_version }],
    ]
    expect(day.day).toBe('mon')
    for (const [name, mutate] of cases) {
      const copy = JSON.parse(JSON.stringify(v)) as Body
      mutate(copy)
      expect(validate(SCHEMA, copy), name).not.toEqual([])
    }
  })

  it('accepts a view with fields and kinds it has never seen: additions never break it', () => {
    const v = served(full()) as Body & { days: Body[] }
    v.extra_week_note = 'new'
    v.days[0]!.checklist = [{ title: 'Captions', text: 'Burned in' }]
    ;(v.days[0]!.actions as Body[]).push({ kind: 'teleprompter', label: 'Send to Teleprompter' })
    ;(v.days[0]!.media as Body[]).push({ id: 'c'.repeat(64), kind: 'mock', cut: 'look', title: 'Look mock', at: null })
    expect(validate(SCHEMA, v, SCHEMA, '$', { open: true })).toEqual([])
    // The engine's own views are held to the declared kinds: a new kind is added to the schema with a minor bump.
    expect(validate(SCHEMA, v).join()).toMatch(/teleprompter/)
  })

  it("shows the piece's why-ladder on its read sheet, each rung ok or what it still needs (1.34.0)", () => {
    const v = buildView(full())
    const mon = v.model!.days.find(d => d.day === 'mon')!.items.find(i => i.piece_id === MON)!
    expect(mon.read.whys).toEqual({
      question: 'Why did the cheap model get dearer?',
      rungs: [
        { n: 1, question: 'Why 1?', strength: 'documented', status: 'ok', problems: [], stop: null },
        { n: 2, question: 'Why 2?', strength: 'documented', status: 'needs_work', problems: ['Why 2 needs a second source'], stop: null },
        { n: 3, question: 'Why 3?', strength: 'open', status: 'ok', problems: [], stop: 'evidence_exhausted' },
      ],
      landing: { shows: 'The price follows who owns the meter.', open_question: 'Which of your tools is metered by someone else?' },
      problems: [], checked_at: '2026-11-15T09:30:00Z',
    })
    const wed = v.model!.days.find(d => d.day === 'wed')!.items.find(i => i.piece_id === WED)
    expect(wed?.read.whys).toBeUndefined()
    expect(validate(SCHEMA, JSON.parse(JSON.stringify({ ok: true, ...v })))).toEqual([])
  })

  it('pins a frozen fixture that keeps the schema (UPDATE_VIEW_FIXTURE=1 writes it again)', () => {
    if (process.env.UPDATE_VIEW_FIXTURE === '1' || !existsSync(FIXTURE)) writeFileSync(FIXTURE, `${JSON.stringify(shorten(served(full())), null, 1)}\n`)
    const frozen = JSON.parse(readFileSync(FIXTURE, 'utf8')) as Body
    expect(validate(SCHEMA, frozen)).toEqual([])
    expect(frozen.contract_version).toBe(VIEW_CONTRACT_VERSION)
    // The fixture is the same shape as a fresh build: every key the build sends is in it.
    const keys = (o: unknown, at = ''): string[] => (o && typeof o === 'object' && !Array.isArray(o)
      ? Object.entries(o).flatMap(([k, x]) => [`${at}.${k}`, ...keys(x, `${at}.${k}`)]) : Array.isArray(o) && o.length ? keys(o[0], `${at}[]`) : [])
    expect(new Set(keys(frozen))).toEqual(new Set(keys(shorten(served(full())))))
  })

  it('shows a meme template and its caption ideas on an off-day option, links https only (1.24.0)', () => {
    const f = full()
    const thuOf = (v: ReturnType<typeof buildView>) => v.days.find(d => d.day === 'thu')!.options!.find(o => o.id === 'doorbell')
    const shown = thuOf(buildView(f))!
    expect(shown.template).toMatchObject({ title: 'The dog who cannot stop the doorbell', clip: { seconds: 12.4 }, found: { place: 'reddit' }, mechanism: ['reversal', 'personification'] })
    expect(shown.caption_ideas).toEqual(TEMPLATE.caption_ideas)
    const messy = { ...TEMPLATE, caption_ideas: ['  one  ', 'two', 'three', 'four', 'five', 7],
      template: { ...(TEMPLATE.template as Body), mechanism: ['reversal', 'made_up'], clip: { url: 'https://v.redd.it/abc123/DASH_720.mp4', page: 'https://www.reddit.com/r/x/comments/abc123/', poster: 'http://insecure.example/p.jpg', seconds: 'long' } } }
    const plan = (o: Body) => ({ ...f, ideas: { ...(f.ideas as Body), offdays: { ...((f.ideas as Body).offdays as Body), thu: [option('doorbell', o)] } } })
    const tidy = thuOf(buildView(plan(messy)))!
    expect(tidy.caption_ideas).toEqual(['one', 'two', 'three', 'four'])
    expect(tidy.template!.mechanism).toEqual(['reversal'])
    expect(tidy.template!.clip).toEqual({ url: 'https://v.redd.it/abc123/DASH_720.mp4', page: 'https://www.reddit.com/r/x/comments/abc123/', poster: null, seconds: null })
    const insecure = { ...TEMPLATE, template: { ...(TEMPLATE.template as Body), clip: { url: 'http://v.redd.it/abc123.mp4', page: 'https://www.reddit.com/r/x/' } } }
    expect(thuOf(buildView(plan(insecure)))!.template).toBeUndefined()
    expect(thuOf(buildView(plan({ ...TEMPLATE, kind: 'explainer' })))!.template).toBeUndefined()
    for (const v of [buildView(plan(messy)), buildView(plan(insecure))]) expect(validate(SCHEMA, JSON.parse(JSON.stringify({ ok: true, ...v })))).toEqual([])
  })

  it('declares whether the pieces, his presses and what was posted were read, so dropping one is noticed', () => {
    const now = JSON.parse(JSON.stringify(served(full()))) as Body
    for (const k of ['pieces', 'presses', 'posted']) {
      const { [k]: _gone, ...left } = now.sources as Body
      expect(validate(SCHEMA, { ...now, sources: left }).join()).toMatch(new RegExp(`sources\\.${k}: missing`))
      expect(validate(SCHEMA, { ...now, sources: { ...left, [k]: 'yes' } })).not.toEqual([])
      const without = JSON.parse(JSON.stringify(SCHEMA)) as Body
      delete (without as any).properties.sources.properties?.[k]
      expect(compare(SCHEMA as never, without as never).breaking.join()).toMatch(new RegExp(`sources\\.${k}: removed or renamed`))
    }
  })

  it('judges a schema change: an addition passes with a bump, a removal needs a major', () => {
    const base = JSON.parse(JSON.stringify(SCHEMA)) as Body
    const next = (f: (s: Body & Record<string, any>) => void, v?: string) => {
      const s = JSON.parse(JSON.stringify(SCHEMA)) as Body & Record<string, any>
      f(s)
      if (v) s['x-contract-version'] = v
      return s
    }
    // The next minor and the next major of whatever version the schema is on now.
    const [ma, mi] = String(SCHEMA['x-contract-version']).split('.').map(Number)
    const minor = `${ma}.${mi + 1}.0`, major = `${ma + 1}.0.0`
    const added = next(s => { s.$defs.day.properties.checklist = { type: 'array' } }, minor)
    expect(compare(base, added).breaking).toEqual([])
    expect(judge(base, added).ok).toBe(true)
    expect(judge(base, next(s => { s.$defs.day.properties.checklist = { type: 'array' } })).ok).toBe(false)
    const removed = next(s => { delete s.$defs.day.properties.next; s.$defs.day.required = s.$defs.day.required.filter((k: string) => k !== 'next') }, minor)
    expect(compare(base, removed).breaking.join()).toMatch(/next: removed or renamed/)
    expect(judge(base, removed).ok).toBe(false)
    expect(judge(base, next(s => { delete s.$defs.day.properties.next }, major)).ok).toBe(true)
    expect(compare(base, next(s => { s.$defs.day.properties.title.type = ['string', 'null'] })).breaking.join()).toMatch(/title: may now be null/)
    expect(compare(base, next(s => { s.$defs.action.properties.kind.enum.push('teleprompter') })).breaking).toEqual([])
    expect(compare(base, next(s => { s.$defs.dayKey.enum.push('sun') })).breaking.join()).toMatch(/sun/)
    expect(compare(base, next(s => { s.$defs.day.required = s.$defs.day.required.filter((k: string) => k !== 'media') })).breaking.join()).toMatch(/media: no longer always sent/)
    expect(compare(base, next(s => { s.$defs.action.allOf[0].then.required = ['job'] })).breaking.join()).toMatch(/input: no longer always sent/)
  })

  it('puts a held off-day option, on a publishing day too, on the ideas board with its own Approve, never on the day (Ruling, Krish, 2026-11-13)', () => {
    const f = full()
    const decided = 'Remade on black (Krish, 12 Nov).'
    const view = buildView({ ...f, ideas: { ...(f.ideas as Body), offdays: { ...((f.ideas as Body).offdays as Body),
      wed: [option('tablefortwo', { decided })], thu: [option('lookalikes'), option('agentnotsetup', { decided })] } } })
    for (const [d, id] of [['wed', 'tablefortwo'], ['thu', 'agentnotsetup']] as const) {
      const day = view.days.find(x => x.day === d)!
      expect(day.options.find(o => o.id === id)?.status).toBe('held')
      expect(day.held.some(h => h.option === `off-${d}-${id}`)).toBe(true)
      // Never a press on the day: the publish board shows only what he approved; its Approve is on the ideas board.
      expect(day.actions.some(a => a.kind === 'press' && a.id === `off-${d}-${id}`)).toBe(false)
      const idea = view.model!.ideas.find(x => x.doc_id === `off-${d}-${id}`)!
      expect(idea.why).toBe('held')
      const press = idea.actions.find(a => /^Approve for /.test(a.label)) as Body | undefined
      expect(((press?.body as Body).idea as Body).verdict).toBe('approve')
      expect(view.model!.days.find(x => x.day === d)!.items.some(it => it.key === `off-${d}-${id}`)).toBe(false)
    }
    // His Approve stands: nothing is held and no extra press is drawn.
    const approved = buildView({ ...f, ideas: { ...(f.ideas as Body), offdays: { ...((f.ideas as Body).offdays as Body), wed: [option('tablefortwo', { decided })] } },
      approvals: [...f.approvals!, approval(WEEK, 'wed', 'tablefortwo', { doc: 'queue/off-wed-tablefortwo' })] })
    const wed = approved.days.find(x => x.day === 'wed')!
    expect(wed.held.some(h => h.option === 'off-wed-tablefortwo')).toBe(false)
    expect(wed.actions.some(a => a.kind === 'press' && a.id === 'off-wed-tablefortwo')).toBe(false)
  })

  it('tags a view by what it says, so a read that finds nothing new is a 304', () => {
    const a = served(full()), b = { ...served(full()), as_of: '2030-01-01T00:00:00Z' }
    expect(viewEtag(a)).toBe(viewEtag(b))
    const c = served({ ...full(), north_star: { current: 4, target: 8 } })
    expect(viewEtag(c)).not.toBe(viewEtag(a))
    expect(notModified(viewEtag(a), viewEtag(b))).toBe(true)
    expect(notModified(`W/${viewEtag(a)}, "x"`, viewEtag(a))).toBe(true)
    expect(notModified(undefined, viewEtag(a))).toBe(false)
  })

  it('gives the same tag whatever order the view\'s keys were filled in, and a new tag for new content', () => {
    const run = (job: string) => ({ job, workflow: `${job}.yml`, state: 'done', started_at: 'a', updated_at: 'b', url: `u/${job}`, event: 'push' })
    const base = served(full())
    const one = { ...base, runs: { 'make-piece': run('make-piece'), 'offday-revise': run('offday-revise') } }
    const two = { ...base, runs: { 'offday-revise': run('offday-revise'), 'make-piece': run('make-piece') } }
    expect(JSON.stringify(one)).not.toBe(JSON.stringify(two))
    expect(viewEtag(one)).toBe(viewEtag(two))
    // Nested key order inside one run does not count either.
    const reordered = { ...base, runs: { 'make-piece': Object.fromEntries(Object.entries(run('make-piece')).reverse()), 'offday-revise': run('offday-revise') } }
    expect(viewEtag(reordered)).toBe(viewEtag(one))
    // A real change does.
    const changed = { ...base, runs: { 'make-piece': { ...run('make-piece'), state: 'failed' }, 'offday-revise': run('offday-revise') } }
    expect(viewEtag(changed)).not.toBe(viewEtag(one))
    // Array order is content and still counts.
    expect(stableJson({ a: [1, 2] })).not.toBe(stableJson({ a: [2, 1] }))
  })

  it('names one live board, the same in config/boards.json, and every link carries the week and the day', () => {
    const boards = JSON.parse(readFileSync('config/boards.json', 'utf8')) as { live_board: { url: string } }
    expect(boards.live_board.url).toBe(LIVE_BOARD_URL)
    expect(liveBoardUrl('2026-11-16', 'wed')).toBe(`${LIVE_BOARD_URL}?week=2026-11-16&day=wed`)
    expect(liveBoardUrl('2026-11-16', 'Monday')).toBe(`${LIVE_BOARD_URL}?week=2026-11-16&day=mon`)
    expect(liveBoardUrl('2026-11-16')).toBe(`${LIVE_BOARD_URL}?week=2026-11-16`)
    expect(liveBoardUrl()).toBe(LIVE_BOARD_URL)
    const prompts = buildView(full()).days.flatMap(d => d.actions).filter(a => a.kind === 'prompt').map(a => (a as { prompt: string }).prompt)
    const live = LIVE_BOARD_URL.replace(/^https:\/\//, '')
    const linked = prompts.filter(p => p.includes(live))
    expect(linked.length).toBeGreaterThan(0)
    for (const p of linked) expect(p).toMatch(new RegExp(`${live.replace(/[.?#/]/g, m => `\\${m}`)}\\?week=${WEEK}&day=(mon|tue|wed|thu|fri|sat)`))
    // Ruling (Krish, 2026-11-13): the old boards are retired for good. No prompt sends a session to one as an archive.
    for (const p of prompts) expect(p).not.toMatch(/content\.krishraja\.com\/board\/\d{4}-\d{2}-\d{2}|is the archive/)
  })
})
