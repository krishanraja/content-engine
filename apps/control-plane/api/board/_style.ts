import retirement from '../../../../config/retired-styles.json' with { type: 'json' }
export const retiredStyle = (kind: string, id: unknown) => retirement.some(row => row.kind === kind && row.id === id)
import captionThemes from '../../../../config/caption-themes.json' with { type: 'json' }
import lookConfig from '../../../../config/look.json' with { type: 'json' }
import styleSamples from '../../../../config/ve/style-samples.json' with { type: 'json' }
import pairings from '../../../../config/ve/pairings.json' with { type: 'json' }
import recipeBank from '../../../../config/ve/recipe-bank.json' with { type: 'json' }
import type { SupabaseClient } from '@supabase/supabase-js'
import { patchMeta, StoreError, type StoreDb } from '../_pieceStore.js'
import type { LiveGate } from './_live.js'
import { CAPTION_LINES, LOOK_LINES, MOTION_LINES, TEMPLATE_LINES } from './_styleWords.js'

// The style choices on a piece (view contract 1.4.0, day.path.style; docs/PUBLISH_BOARDS.md, "The style choices"):
// Krish picks the piece's motion style and caption style on the board, beside its treatment (the look, path.look), and
// says "Not this" to any he does not want. Each layer lists every option with its name, one line on what it is, its
// rules, whether the engine recommends it and why, a rendered sample when one exists, and the press that answers it.
//
// - Motion: the bank's motion layer (config/style-references.json, layer "motion"), read with the rest of the bank.
//   Up to three are recommended: each made for every format the piece makes, sharing a point type with the piece when
//   its spec names them (style.points), one ve can draw now (its ve_route has no needs_device, the rule ve styles keeps:
//   needs_device holds a style back until his yes on its test render), never one he called not for us, and never one
//   he said "Not this" to on this piece; those that suit the channel often first, then his liked ones, then the most
//   point types matched.
// - Captions: config/caption-themes.json, one per name in apps/renderer/src/engine/captions/names.ts; the one with a
//   recommended_why (his pick) is recommended unless he said "Not this" to it here.
// - Treatment: the looks (path.look) in the same shape, so the three choices draw alike; its press is the look op.
//
// His press is POST /api/board/<Monday>/style (saveStyle): it writes content_ideas.meta.style beside meta.look, guarded
// on the row's updated_at (patchMeta), so a write landing in between is kept, never overwritten; the content_ideas
// trigger bumps the week's board_signal. It never edits a creative-direction.json: make-piece and ve read meta.style as
// the default for a new spec's style.motion and brand.caption_theme. Picked shows his press first, then his Pick a
// style gate on the making record, then a spec he signed.

type Body = Record<string, unknown>
const isObj = (v: unknown): v is Body => Boolean(v) && typeof v === 'object' && !Array.isArray(v)
const strings = (v: unknown): string[] => (Array.isArray(v) ? v.filter((x): x is string => typeof x === 'string') : [])

export type StyleLayerKey = 'motion' | 'captions'
export const STYLE_LAYERS: readonly StyleLayerKey[] = ['motion', 'captions']
/** The layers a "Not this" is kept for: the two style layers and the treatment (the looks). */
export type RejectLayerKey = StyleLayerKey | 'treatment'
/** A press on an option: POST /api/board/<Monday>/<op> with the body, as a press action with an op does. */
export interface StylePress { label: string; op: 'style' | 'look'; body: Body; done: string }
export interface StyleOption {
  id: string
  name: string
  /** One line on what it is. */
  line: string
  rules: string[]
  /** Motion only: the kinds of point it draws, the formats it is made for, and whether ve can draw it now (false while
   *  its route says needs_device: it waits on a device and his yes on its test render). */
  point_types?: string[]
  formats?: string[]
  ready?: boolean
  recommended: boolean
  /** Why the engine recommends it, in plain words; null when it does not. */
  why: string | null
  /** A rendered sample on this site (config/ve/style-samples.json), or null: a same-site path, since 1.16.0 the Drive
   *  file route GET /api/board/sign-offs?file=<drive id>. */
  sample_url: string | null
  /** Contract 1.16.0: the sample's file in his Drive (config/ve/style-samples.json's drive map), where he opens it; null
   *  when there is no sample. */
  sample_drive: { file_id: string; url: string } | null
  /** Contract 1.17.0: a still of what it looks like (config/ve/style-samples.json's stills map: one frame of the style
   *  lab's render on his house take, or a look's plate), a same-site path like a sample; null while none is recorded.
   *  The pickers show it when he hovers or picks an option (Ruling, Krish, 2026-11-16: "hover over the captions, look,
   *  and motion style and see a templated screenshot of what it might look like"). */
  still_url?: string | null
  /** Contract 1.38.0, motion only: who the style is credited to, when it came from someone else's work (a Creago style,
   *  Krish, 2026-12-03). The pickers show one quiet "Style after <maker>" line for every option that has one, whatever
   *  renders it, so the picker looks the same for every style. */
  credit?: { maker: string; handle: string; url: string }
  /** He said "Not this" to it on this piece, or called it not for us. */
  rejected: boolean
  presses: { yes: StylePress; not_this?: StylePress }
}
export interface StyleLayer {
  options: StyleOption[]
  picked: string | null
  /** Krish (his press on the board or his Pick a style gate), spec (a creative direction he signed), or null. */
  picked_by: 'Krish' | 'spec' | null
  picked_at: string | null
}
export interface DayStyle {
  motion: StyleLayer; captions: StyleLayer; treatment: StyleLayer
  /** Contract 1.36.0: the video template (a ve recipe, config/ve/recipe-bank.json) `ve match` picked for this piece from
   *  its video type and its takes, with its reason, and every other template he rated or approved; his press on another
   *  overrides it (meta.style.recipe), and ve match keeps his pick. Absent while no rated template is listed. */
  recipe?: StyleLayer
  /** Contract 1.27.0: the experiment he ticked for this piece beside his picks (EXPERIMENTS), or null. */
  experiment?: string | null
  /** Contract 1.28.0: his own words on what to experiment with and how, saved with the tick, or null. */
  experiment_idea?: string | null
}

/** The experiments he can tick on any piece beside the look, motion and captions (Krish, 2026-11-18: "add a checkbox on
 *  every future piece that I'm planning, as I do the motion picking and caption picking, etc., that can activate this
 *  skill alongside what I pick ... Make it available as a feature in all"). Each id names the skill the production
 *  session runs (.agents/skills/<id>). */
export const EXPERIMENTS: ReadonlyArray<{ id: string; name: string; line: string }> = [
  { id: 'directed-shoot', name: 'Directed shoot',
    line: 'You act out a short planned scene, and AI changes it afterwards. You could be in space, meet copies of yourself or turn into someone else. You see sample pictures and a price before any money is spent.' },
]
const EXPERIMENT_IDS = new Set(EXPERIMENTS.map(e => e.id))

/** The video templates he rated or approved (config/ve/recipe-bank.json, generated from config/ve/recipes by
 *  `ve match --bank`), in bank order. */
interface BankRecipe { id: string; name: string; line: string; rated: boolean; ready?: boolean; fallback?: boolean }
export const RECIPES: BankRecipe[] = ((recipeBank as { recipes?: unknown }).recipes as unknown[] ?? [])
  .filter((r): r is BankRecipe => isObj(r) && typeof r.id === 'string' && r.rated === true && !retiredStyle('recipe', r.id))
const RECIPE_IDS = new Set(RECIPES.map(r => r.id))
/** The rated templates ve cannot draw yet (their motion waits on a device): shown "not ready yet", never pickable. */
const RECIPE_NOT_READY = new Set(RECIPES.filter(r => r.ready === false).map(r => r.id))

/** One motion style from the bank's motion layer. */
export interface MotionModule { id: string; name: string; how: string; rules: string[]; point_types: string[]; formats: string[]; fits: string; krish_verdict: string; ve_route: string[]; credit?: { maker: string; handle: string; url: string } }

/** A bank entry's credit ({maker, handle, url}, an https link), or undefined. */
function creditOf(c: unknown): { maker: string; handle: string; url: string } | undefined {
  if (!isObj(c) || typeof c.maker !== 'string' || !c.maker.trim() || typeof c.url !== 'string' || !/^https:\/\/[^\s]+$/.test(c.url)) return undefined
  return { maker: c.maker, handle: typeof c.handle === 'string' ? c.handle : '', url: c.url }
}
export interface Look { id: string; name: string; pitch: string; status: string }

interface CaptionTheme { name: string; line: string; rules: string[]; recommended_why?: string; look?: string }
/** The look a piece is drawn in, by scripts/look.py's order for a spec: the look its spec names, v5 when a spec names
 *  none, v5 before the day the default changed, else the default (config/look.json; Ruling, Krish, 2026-12-28: "put
 *  everything live"). */
export function pieceLook(spec: Body | null | undefined, date: string | null | undefined): string {
  if (spec) return isObj(spec.style) && typeof spec.style.look === 'string' ? spec.style.look : lookConfig.before.look
  return date && date < lookConfig.before.day ? lookConfig.before.look : lookConfig.default
}
/** The caption styles, in names.ts order. One that belongs to a look (its `look`) is offered only on a piece in it. */
export const CAPTIONS: Array<{ id: string } & CaptionTheme> = Object.entries(captionThemes as Record<string, unknown>)
  .filter((e): e is [string, CaptionTheme] => !e[0].startsWith('_') && !retiredStyle('caption_theme', e[0]) && isObj(e[1]))
  .map(([id, t]) => ({ id, name: String(t.name), line: String(t.line), rules: strings(t.rules), ...(typeof t.recommended_why === 'string' ? { recommended_why: t.recommended_why } : {}), ...(typeof t.look === 'string' ? { look: t.look } : {}) }))
const CAPTION_IDS = new Set(CAPTIONS.map(c => c.id))

/** The motion layer of the style bank (config/style-references.json), in bank order. */
export function motionBank(styles: unknown): MotionModule[] {
  const bank = isObj(styles) && Array.isArray(styles.bank) ? styles.bank : []
  return bank.filter(isObj).filter(m => m.layer === 'motion' && !retiredStyle('motion_style', m.id) && !NOT_FOR_US.has(String(m.krish_verdict)) && typeof m.id === 'string')
    .map(m => ({ id: String(m.id), name: String(m.name || m.id), how: String(m.how || ''), rules: strings(m.rules), point_types: strings(m.point_types),
      formats: strings(m.formats), fits: String(m.fits || ''), krish_verdict: String(m.krish_verdict || 'untested'), ve_route: strings(m.ve_route),
      ...(creditOf(m.credit) ? { credit: creditOf(m.credit) } : {}) }))
}

/** A rendered sample's same-site path, or null: never an outside link (the view carries none, by the media rule). Its
 *  value in config/ve/style-samples.json is a path string, since 1.16.0 the Drive file route
 *  /api/board/sign-offs?file=<drive id>; an empty value is a render still waiting, and reads as null. */
export function sampleUrl(layer: StyleLayerKey, id: string, samples: unknown = styleSamples): string | null {
  const map = isObj(samples) && isObj(samples[layer]) ? samples[layer] as Body : {}
  const url = map[id]
  return typeof url === 'string' && /^\/(?!\/)[^\s]*$/.test(url) ? url : null
}

const SAMPLE_DRIVE_ID = /^[A-Za-z0-9_-]{20,80}$/
/** The Drive id behind a sample (config/ve/style-samples.json's drive map, one per layer), or null. */
function sampleDriveId(layer: StyleLayerKey, id: string, samples: unknown): string | null {
  const drive = isObj(samples) && isObj(samples.drive) && isObj(samples.drive[layer]) ? samples.drive[layer] as Body : {}
  const file = drive[id]
  return typeof file === 'string' && SAMPLE_DRIVE_ID.test(file) ? file : null
}

/** A sample's file in his Drive, where he opens it (1.16.0), or null: only for a sample the view shows. */
export function sampleDrive(layer: StyleLayerKey, id: string, samples: unknown = styleSamples): { file_id: string; url: string } | null {
  const file = sampleUrl(layer, id, samples) ? sampleDriveId(layer, id, samples) : null
  return file ? { file_id: file, url: `https://drive.google.com/file/d/${file}/view` } : null
}

/** Every Drive id a style sample is served from: the ids GET /api/board/sign-offs?file= serves for Pick a style, beside
 *  the sign-off cards' samples. */
export function sampleFiles(samples: unknown = styleSamples): Set<string> {
  const out = new Set<string>()
  for (const layer of STYLE_LAYERS) {
    const drive = isObj(samples) && isObj(samples.drive) && isObj(samples.drive[layer]) ? samples.drive[layer] as Body : {}
    for (const id of Object.keys(drive)) { const f = sampleDriveId(layer, id, samples); if (f && sampleUrl(layer, id, samples)) out.add(f) }
  }
  return out
}

/** The layers a still is kept for: the two style layers and the looks. */
export type StillLayerKey = StyleLayerKey | 'treatment'
const STILL_LAYERS: readonly StillLayerKey[] = ['motion', 'captions', 'treatment']

/** A still's same-site path (config/ve/style-samples.json `stills`, written by `ve lab still`), or null: the same rule
 *  as a sample, a path on this site and never an outside link; an empty value is a still not made yet. */
export function stillUrl(layer: StillLayerKey, id: string, samples: unknown = styleSamples): string | null {
  const map = isObj(samples) && isObj(samples.stills) && isObj(samples.stills[layer]) ? samples.stills[layer] as Body : {}
  const url = map[id]
  // Only the board's own file route with a Drive id: a still is never anything else (a path such as /\\host would leave
  // the site).
  return typeof url === 'string' && /^\/api\/board\/sign-offs\?file=[A-Za-z0-9_-]{20,80}$/.test(url) ? url : null
}

/** Every Drive id a still is served from (the stills_drive map), only for a still the view shows. */
export function stillFiles(samples: unknown = styleSamples): Set<string> {
  const out = new Set<string>()
  for (const layer of STILL_LAYERS) {
    const drive = isObj(samples) && isObj(samples.stills_drive) && isObj(samples.stills_drive[layer]) ? samples.stills_drive[layer] as Body : {}
    for (const [id, file] of Object.entries(drive)) if (typeof file === 'string' && SAMPLE_DRIVE_ID.test(file) && stillUrl(layer, id, samples)) out.add(file)
  }
  return out
}

const NOT_FOR_US = new Set(['not for us', 'not_for_us', 'not-for-us', 'rejected'])
const FITS_ORDER: Record<string, number> = { often: 0, sometimes: 1, rarely: 2 }
const LIKED = new Set(['liked', 'tested'])
/** Shown last of all, after every other style, until its device passes his test render (Krish, 2026-11-17: "leave morph
 *  stage as Coming Soon and put it last in the list in my UI"). */
export const LAST_MOTION = 'shape-morph'
const MOTION_ID = /^[a-z0-9][a-z0-9_.-]{0,79}$/
/** Whether ve can draw a motion style now: its route says neither needs_device nor, for a Creago style, needs_host (no
 *  Creago home computer registered yet; scripts/velib/styles.py built, creative_direction.drawn_by). */
const ready = (m: MotionModule) => !m.ve_route.includes('needs_device') && !m.ve_route.includes('needs_host')
/** The motion styles of the bank ve cannot draw yet: shown on the board and never picked (Krish, 2026-11-17: "Mark them
 *  and build all nine"). A pick of one rendered the house motion instead. */
export function undrawableMotion(styles: unknown): Set<string> {
  return new Set(motionBank(styles).filter(m => !ready(m)).map(m => m.id))
}

/** His style on the piece (meta.style), read safely. */
export function styleOf(meta: unknown): { motion: string | null; captions: string | null; recipe: string | null; experiment: string | null; experiment_idea: string | null; rejected: Record<RejectLayerKey, string[]>; at: string | null } {
  const s = isObj(meta) && isObj(meta.style) ? meta.style : {}
  const rejected = isObj(s.rejected) ? s.rejected : {}
  return { motion: typeof s.motion === 'string' ? s.motion : null, captions: typeof s.captions === 'string' ? s.captions : null,
    recipe: typeof s.recipe === 'string' && RECIPE_IDS.has(s.recipe) ? s.recipe : null,
    experiment: typeof s.experiment === 'string' && EXPERIMENT_IDS.has(s.experiment) ? s.experiment : null,
    experiment_idea: typeof s.experiment === 'string' && EXPERIMENT_IDS.has(s.experiment) && typeof s.experiment_idea === 'string' && s.experiment_idea.trim() ? s.experiment_idea : null,
    rejected: { motion: strings(rejected.motion), captions: strings(rejected.captions), treatment: strings(rejected.treatment) }, at: typeof s.at === 'string' ? s.at : null }
}

/** The plain reason a motion style is recommended for this piece. */
function motionWhy(m: MotionModule, hits: string[]): string {
  const parts: string[] = []
  if (LIKED.has(m.krish_verdict)) parts.push('You liked it before')
  if (hits.length) parts.push(`It is good at showing the ${hits.join(' and ')} points in this piece`)
  if (['often', 'sometimes', 'rarely'].includes(m.fits)) parts.push(`It ${m.fits} suits your channel`)
  else if (m.fits) parts.push(`It suits these best: ${m.fits}`)
  return `${parts.join('. ')}.`
}

export interface StyleInputs {
  pieceId: string
  /** The piece's meta (meta.style, meta.look). */
  meta: Body
  /** Every format the piece makes (a series piece: the long and the short cut). */
  formats: string[]
  /** The kinds of point the piece makes, when its spec names them (style.points); null when unknown. */
  points: string[] | null
  motion: MotionModule[]
  looks: Look[]
  /** The Sunday room's recommended look for the idea, if any. */
  recommendedLook: string | null
  /** His Pick a style gate on the making record. */
  gate?: LiveGate
  /** The piece's creative direction (ve spec), when one is on file. */
  spec?: Body | null
  /** The day the piece goes on, which says its look when no spec does. */
  date?: string | null
  /** The production pick a session recommends for this piece, from its row in the week's plan (`style.motion`,
   *  `style.captions`): the one recommended, first, in place of the channel's own three. */
  recommendedMotion?: string | null
  recommendedCaptions?: string | null
  /** The plan's next choices, in order (`style.motion_alternatives`, `style.captions_alternatives`,
   *  `style.production_alternatives`): tried before the channel's own when its first choice cannot be recommended. */
  motionAlternatives?: string[]
  captionsAlternatives?: string[]
  lookAlternatives?: string[]
}

/** The production pick's own words on an option: its first choice, or the next choice it named and why the earlier did not stand. */
function plannedWhy(first: string, chosen: string, nameOf: (id: string) => string, why: (id: string) => string): string {
  return chosen === first ? 'Recommended for this piece.'
    : `The next best choice for this piece, because the first choice, ${nameOf(first)}, ${why(first)}.`
}

/** The piece's style choices: motion, captions and treatment, each with every option and the press that answers it. */
export function dayStyle(i: StyleInputs): DayStyle {
  const mine = styleOf(i.meta)
  const signed = isObj(i.spec) && isObj(i.spec.signed) && i.spec.signed.by === 'Krish' ? i.spec : null
  const signedOn = signed && isObj(signed.signed) && typeof signed.signed.on === 'string' ? signed.signed.on : null
  const press = (label: string, op: 'style' | 'look', body: Body, done: string): StylePress => ({ label, op, body: { piece_id: i.pieceId, ...body }, done })

  // Motion: up to three recommended, in their rank order, then every other option in bank order.
  const itsLook = pieceLook(i.spec, i.date)
  const speechFits = itsLook === 'news-bill' && i.formats.every(f => f === 'short_video')
    && (!isObj(i.spec?.audio) || i.spec.audio.master !== 'vo')
    && (!isObj(i.spec?.cuts) || Object.values(i.spec.cuts).every(c => isObj(c) && c.aspect === '9:16'))
  const available = (m: MotionModule) => ready(m) && (m.id !== 'speech-only' || speechFits)
  const known = i.points && i.points.length ? i.points : null
  const motionOptions = i.motion.filter(m => !retiredStyle('motion_style', m.id))
  const ranked = motionOptions.map((m, n) => ({ m, n, hits: known ? m.point_types.filter(p => known.includes(p)) : [] }))
    .filter(x => available(x.m) && !mine.rejected.motion.includes(x.m.id) && !NOT_FOR_US.has(x.m.krish_verdict))
    .filter(x => i.formats.every(f => x.m.formats.includes(f)) && (!known || x.hits.length > 0))
    .sort((a, b) => (FITS_ORDER[a.m.fits] ?? 3) - (FITS_ORDER[b.m.fits] ?? 3) || Number(LIKED.has(b.m.krish_verdict)) - Number(LIKED.has(a.m.krish_verdict))
      || b.hits.length - a.hits.length || a.n - b.n)
    .slice(0, 3)
  // The planned pick passes the same filter as the ranked list: ve can draw it now (no needs_device) and he never called
  // it not for us. A plan naming one that fails is not recommended; the channel's own three are (fleet audit 14 Nov,
  // ve-1: the week plan named the two 3D styles he rejected on 13 Nov, and a pick would have rendered house motion).
  // The plan's alternatives are tried in order before the channel's own three (Ruling, Krish, 2026-11-17: "Why do
  // recommendations in my UI never adapt to the piece?": Fri 20 Nov's plan named living-screen, rejected 13 Nov, and
  // the card fell back to the channel's three though the plan named ai-music-slam next).
  const motionNo = (id: string) => {
    const m = motionOptions.find(x => x.id === id)
    return !m ? 'is not in the list of styles' : mine.rejected.motion.includes(id) ? 'is one you turned down'
      : NOT_FOR_US.has(m.krish_verdict) ? 'is one you said is not right for you' : !ready(m) ? 'is not ready to use yet'
        : !available(m) ? 'needs a vertical News Bill take' : ''
  }
  const motionPlan = i.recommendedMotion ? [i.recommendedMotion, ...(i.motionAlternatives ?? [])] : []
  const planned = motionPlan.find(id => !motionNo(id)) ?? null
  const motionName = (id: string) => motionOptions.find(x => x.id === id)?.name ?? id
  const recommended = planned ? new Map([[planned, plannedWhy(motionPlan[0]!, planned, motionName, motionNo)]])
    : new Map(ranked.map(x => [x.m.id, motionWhy(x.m, x.hits)]))
  const motionIds = new Set(motionOptions.map(m => m.id))
  const recordedMotion = (id: string) => motionIds.has(id) || retiredStyle('motion_style', id)
  const gateModule = i.gate?.state === 'picked' && i.gate.module && recordedMotion(i.gate.module) && !mine.rejected.motion.includes(i.gate.module) ? i.gate.module : null
  const specMotion = signed && isObj(signed.style) && isObj(signed.style.motion) && typeof signed.style.motion.module === 'string' ? signed.style.motion.module : null
  const motionPick: Pick<StyleLayer, 'picked' | 'picked_by' | 'picked_at'> = mine.motion && recordedMotion(mine.motion) ? { picked: mine.motion, picked_by: 'Krish', picked_at: mine.at }
    : gateModule ? { picked: gateModule, picked_by: 'Krish', picked_at: i.gate?.at ?? null }
    : specMotion && MOTION_ID.test(specMotion) && !mine.rejected.motion.includes(specMotion) ? { picked: specMotion, picked_by: 'spec', picked_at: signedOn }
    : { picked: null, picked_by: null, picked_at: null }
  const order = (planned ? [...motionOptions.filter(m => m.id === planned), ...motionOptions.filter(m => m.id !== planned)]
    : [...ranked.map(x => x.m), ...motionOptions.filter(m => !recommended.has(m.id))])
    .sort((a, b) => Number(a.id === LAST_MOTION) - Number(b.id === LAST_MOTION))
  const motion: StyleLayer = {
    options: order.map(m => ({ id: m.id, name: m.name, line: MOTION_LINES[m.id] ?? m.how, rules: m.rules, point_types: m.point_types, formats: m.formats, ready: available(m),
      recommended: recommended.has(m.id), why: recommended.get(m.id) ?? null, sample_url: sampleUrl('motion', m.id), sample_drive: sampleDrive('motion', m.id), still_url: stillUrl('motion', m.id),
      ...(m.credit ? { credit: m.credit } : {}),
      rejected: mine.rejected.motion.includes(m.id) || NOT_FOR_US.has(m.krish_verdict),
      presses: { yes: press('Yes', 'style', { motion: m.id }, `Chosen. ${m.name} is now the motion style for this piece.`),
        not_this: press('Not this', 'style', { reject: { layer: 'motion', id: m.id } }, 'Saved. It will not be recommended for this piece again.') } })),
    ...motionPick,
  }

  // Captions: the ones its look can draw. Its look's own is recommended, else the one with his reason, unless he said
  // "Not this" to it here.
  const offered = CAPTIONS.filter(c => !c.look || c.look === itsLook)
    // Put the piece's own family together, starting with its house default. Preserve the rest of the catalogue order.
    .sort((a, b) => Number(!!b.look) - Number(!!a.look) || (a.look && b.look ? Number(!!b.recommended_why) - Number(!!a.recommended_why) : 0))
  const ownCaption = offered.find(c => c.look && c.recommended_why && !mine.rejected.captions.includes(c.id)) ?? offered.find(c => !c.look && c.recommended_why && !mine.rejected.captions.includes(c.id))
  // Match the renderer when the storyboard carries an explicit theme over the board default.
  const storyboard = signed && isObj(signed.style) && isObj(signed.style.captions) ? signed.style.captions.theme : null
  const specCaption = typeof storyboard === 'string' && storyboard ? storyboard
    : signed && isObj(signed.brand) && typeof signed.brand.caption_theme === 'string' ? signed.brand.caption_theme : null
  const recordedCaption = (id: string) => CAPTION_IDS.has(id) || retiredStyle('caption_theme', id)
  const captionPick: Pick<StyleLayer, 'picked' | 'picked_by' | 'picked_at'> = mine.captions && recordedCaption(mine.captions) ? { picked: mine.captions, picked_by: 'Krish', picked_at: mine.at }
    : specCaption && recordedCaption(specCaption) && !mine.rejected.captions.includes(specCaption) ? { picked: specCaption, picked_by: 'spec', picked_at: signedOn }
    : { picked: null, picked_by: null, picked_at: null }
  const motionId = motion.picked ?? planned
  const onlySpeech = motionId === 'speech-only' && !motionNo(motionId)
  const captionNo = (id: string) => !offered.some(c => c.id === id && (!onlySpeech || c.look === 'news-bill'))
    ? 'is not a caption style for this piece' : mine.rejected.captions.includes(id) ? 'is one you turned down' : ''
  const captionPlan = i.recommendedCaptions ? [i.recommendedCaptions, ...(i.captionsAlternatives ?? [])] : []
  const plannedCaption = captionPlan.find(id => !captionNo(id)) ?? null
  // A recommendation leaves both picks independent. Reserve the price comparison for a two-reading treatment.
  const comparison = Array.isArray(i.spec?.objects) && i.spec.objects.some(o =>
    isObj(o) && o.device === 'kinetic_stat' && isObj(o.params) && o.params.ghost === true)
  const companions = itsLook === 'news-bill' && motionId && !motionNo(motionId) && !plannedCaption
    ? pairings.pairings.filter(p => p.motion === motionId && !captionNo(p.theme)
        && (motionId !== 'measure-line' || (p.id === 'the-drop') === comparison)) : []
  const paired = companions.find(p => p.theme === 'news-bill-quiet') ?? companions[0]
  const fallback = ownCaption && !captionNo(ownCaption.id) ? ownCaption : undefined
  const captionName = (id: string) => CAPTIONS.find(c => c.id === id)?.name ?? id
  const captions: StyleLayer = {
    options: offered.map(c => {
      const rejected = mine.rejected.captions.includes(c.id)
      const rec = c.id === (plannedCaption ?? paired?.theme ?? fallback?.id)
      const why = !rec ? null : plannedCaption ? plannedWhy(captionPlan[0]!, plannedCaption, captionName, captionNo)
        : paired ? `${paired.name} pairs this caption with ${motionName(paired.motion)}. ${paired.reason} ${paired.delivery}`
        : c.recommended_why!
      return { id: c.id, name: c.name, line: CAPTION_LINES[c.id] ?? c.line, rules: c.rules, recommended: rec, why, sample_url: sampleUrl('captions', c.id), sample_drive: sampleDrive('captions', c.id), still_url: stillUrl('captions', c.id), rejected,
        presses: { yes: press('Yes', 'style', { captions: c.id }, `Chosen. ${c.name} is now the caption style for this piece.`),
          not_this: press('Not this', 'style', { reject: { layer: 'captions', id: c.id } }, 'Saved. It will not be recommended for this piece again.') } }
    }),
    ...captionPick,
  }

  // Treatment: the looks, answered by the look op; his experiment and inspiration on the look are kept. "Not this" on a
  // look is kept on the piece's style (meta.style.rejected.treatment), as on motion and captions, and takes it off the
  // recommended; a later Yes on it takes it back.
  const look = isObj(i.meta.look) && typeof i.meta.look.production === 'string' ? i.meta.look : null
  const keep = { experiment: look && typeof look.experiment === 'string' && !retiredStyle('format_look', look.experiment) ? look.experiment : null, inspiration: look ? strings(look.inspiration) : [] }
  // With no look from the Sunday room, the proven one he has not turned down is recommended, so the board can always
  // offer a whole recommended set (Krish, 2026-11-16: "or the system itself can considerately recommend the best
  // combination for me").
  const looks = i.looks.filter(l => !retiredStyle('format_look', l.id))
  const lookNo = (id: string) => !looks.some(l => l.id === id) ? 'is not one of the looks you can choose' : mine.rejected.treatment.includes(id) ? 'is one you turned down' : ''
  const lookPlan = i.recommendedLook ? [i.recommendedLook, ...(i.lookAlternatives ?? [])] : []
  const roomLook = lookPlan.find(id => !lookNo(id)) ?? null
  const lookName = (id: string) => looks.find(l => l.id === id)?.name ?? id
  const provenLook = roomLook ? null : looks.find(l => l.status === 'proven' && !mine.rejected.treatment.includes(l.id))?.id ?? null
  const treatment: StyleLayer = {
    options: looks.map(l => {
      // A look he picked after saying "Not this" to it (the look op) is his pick, never also a no.
      const rejected = mine.rejected.treatment.includes(l.id) && !(look && look.production === l.id)
      const rec = (l.id === roomLook || l.id === provenLook) && !rejected
      return { id: l.id, name: l.name, line: LOOK_LINES[l.id] ?? l.pitch, rules: [], recommended: rec,
        why: rec ? (l.id === roomLook ? (roomLook === lookPlan[0] ? 'It was recommended for this idea when the week\'s ideas were chosen on Sunday.' : plannedWhy(lookPlan[0]!, roomLook, lookName, lookNo))
          : 'It has worked before: every piece so far was made with this look.') : null,
        sample_url: null, sample_drive: null, still_url: stillUrl('treatment', l.id), rejected,
        // The picked look takes no "Not this": a no would leave it picked (the look op holds the pick); he picks another.
        presses: { yes: press('Yes', 'look', { production: l.id, ...keep }, `Chosen. ${l.name} is now the look for this piece.`),
          ...(look && look.production === l.id ? {} : { not_this: press('Not this', 'style', { reject: { layer: 'treatment', id: l.id } }, 'Saved. It will not be recommended for this piece again.') }) } }
    }),
    picked: look ? String(look.production) : null, picked_by: look ? 'Krish' : null, picked_at: look && typeof look.at === 'string' ? look.at : null,
  }
  // The video template (1.36.0): `ve match` writes its pick and reason into the spec (style.recipe, style.recipe_reason);
  // his press on another (meta.style.recipe) wins and ve match keeps it.
  const specStyle = isObj(i.spec) && isObj(i.spec.style) ? i.spec.style : {}
  const matched = typeof specStyle.recipe === 'string' && RECIPE_IDS.has(specStyle.recipe) ? specStyle.recipe : null
  const matchWhy = typeof specStyle.recipe_reason === 'string' && specStyle.recipe_reason.trim()
    ? specStyle.recipe_reason.replace(/^ve match: /, '') : 'The program chose it to match this video and your recordings.'
  const recipe: StyleLayer | undefined = RECIPES.length ? {
    options: RECIPES.map(r => ({ id: r.id, name: r.name, line: TEMPLATE_LINES[r.id] ?? r.line, rules: [], ready: r.ready !== false, recommended: r.id === matched, why: r.id === matched ? matchWhy : null,
      sample_url: null, sample_drive: null, still_url: null, rejected: false,
      presses: { yes: press('Yes', 'style', { recipe: r.id }, `Chosen. ${r.name} is now the template for this piece.`) } })),
    ...(mine.recipe ? { picked: mine.recipe, picked_by: 'Krish' as const, picked_at: mine.at }
      : matched ? { picked: matched, picked_by: 'spec' as const, picked_at: null } : { picked: null, picked_by: null, picked_at: null }),
  } : undefined
  return { motion, captions, treatment, ...(recipe ? { recipe } : {}), experiment: mine.experiment, experiment_idea: mine.experiment_idea }
}

export class StyleError extends Error { constructor(public status: number, message: string) { super(message) } }
export interface StylePick {
  motion?: string; captions?: string; reject?: { layer: RejectLayerKey; id: string }
  /** A video template he rated or approved (1.36.0). */
  recipe?: string
  /** His tick: an experiment id, or null to untick it (EXPERIMENTS). */
  experiment?: string | null
  /** His words on what to experiment with and how; required with a tick (1.28.0). */
  experiment_idea?: string | null
}
export interface SavedStyle { motion: string | null; captions: string | null; recipe?: string | null; experiment: string | null; experiment_idea: string | null; rejected: Record<RejectLayerKey, string[]>; by: 'Krish'; at: string }

/** A look's id, as the style bank names its formats. */
const LOOK_ID = /^[a-z0-9][a-z0-9_.-]{0,79}$/

/** Whether a press names the motion layer, so the bank must be read to check it. */
export function needsMotion(body: Body): boolean {
  return body.motion !== undefined || (isObj(body.reject) && body.reject.layer === 'motion')
}

/** His press, checked: a known motion style, a known caption style, or a "Not this" on one of either. motionIds is the
 *  bank's motion layer, read when the press names motion (null when it could not be read); undrawable, the styles of it
 *  ve cannot draw yet, which a pick refuses (a "Not this" on one is still his to say). */
export function stylePick(body: Body, motionIds: Set<string> | null, undrawable: ReadonlySet<string> = new Set()): StylePick {
  const out: StylePick = {}
  const motion = (id: unknown) => {
    if (!motionIds || !motionIds.size) throw new StyleError(503, 'styles_unavailable')
    if (typeof id !== 'string' || retiredStyle('motion_style', id) || !motionIds.has(id)) throw new StyleError(400, 'unknown_motion')
    return id
  }
  const caption = (id: unknown) => {
    if (typeof id !== 'string' || !CAPTION_IDS.has(id)) throw new StyleError(400, 'unknown_caption')
    return id
  }
  if (body.motion !== undefined) {
    out.motion = motion(body.motion)
    if (undrawable.has(out.motion)) throw new StyleError(409, 'not_drawable_yet')
  }
  if (body.captions !== undefined) out.captions = caption(body.captions)
  if (body.recipe !== undefined) {
    if (typeof body.recipe !== 'string' || !RECIPE_IDS.has(body.recipe)) throw new StyleError(400, 'unknown_recipe')
    if (RECIPE_NOT_READY.has(body.recipe)) throw new StyleError(409, 'not_drawable_yet')
    out.recipe = body.recipe
  }
  if (body.reject !== undefined) {
    const r = body.reject
    if (!isObj(r) || (r.layer !== 'motion' && r.layer !== 'captions' && r.layer !== 'treatment')) throw new StyleError(400, 'invalid_reject')
    // A look is checked by its shape here; the board draws "Not this" only on the looks the bank lists.
    if (r.layer === 'treatment' && (typeof r.id !== 'string' || !LOOK_ID.test(r.id))) throw new StyleError(400, 'unknown_look')
    out.reject = { layer: r.layer, id: r.layer === 'motion' ? motion(r.id) : r.layer === 'captions' ? caption(r.id) : String(r.id) }
  }
  if (body.experiment !== undefined) {
    // The board's tick-box sends the values he chose (none when unticked); a single id is taken too.
    const v = body.experiment
    const ids = Array.isArray(v) ? v : v === null || v === '' ? [] : [v]
    if (ids.length > 1 || !ids.every(id => typeof id === 'string' && EXPERIMENT_IDS.has(id))) throw new StyleError(400, 'unknown_experiment')
    out.experiment = ids.length ? String(ids[0]) : null
    // A tick carries his idea in his own words (Krish, 2026-11-18: "If I were to tick the tick box, I'd need to supply
    // more long-form input as to what I think we should experiment with and how"); unticking clears it.
    const idea = typeof body.experiment_idea === 'string' ? body.experiment_idea.trim() : ''
    if (out.experiment && !idea) throw new StyleError(400, 'experiment_idea_required')
    if (idea.length > 6000) throw new StyleError(400, 'experiment_idea_too_long')
    out.experiment_idea = out.experiment ? idea : null
  }
  if (!out.motion && !out.captions && !out.recipe && !out.reject && out.experiment === undefined) throw new StyleError(400, 'nothing_to_record')
  return out
}

/** The style after one press: "Not this" first, then a pick (a pick takes a style back off the "Not this" list). */
export function nextStyle(meta: Body, pick: StylePick, at: string): SavedStyle {
  const now = styleOf(meta)
  const rejected = { motion: [...now.rejected.motion], captions: [...now.rejected.captions], treatment: [...now.rejected.treatment] }
  let { motion, captions } = now
  if (pick.reject) {
    const { layer, id } = pick.reject
    if (!rejected[layer].includes(id)) rejected[layer] = [...rejected[layer], id].slice(-60)
    if (layer === 'motion' && motion === id) motion = null
    if (layer === 'captions' && captions === id) captions = null
  }
  if (pick.motion) { motion = pick.motion; rejected.motion = rejected.motion.filter(x => x !== pick.motion) }
  if (pick.captions) { captions = pick.captions; rejected.captions = rejected.captions.filter(x => x !== pick.captions) }
  // A pick of motion or captions keeps the experiment he ticked; only his tick changes it.
  const experiment = pick.experiment !== undefined ? pick.experiment : now.experiment
  const experiment_idea = pick.experiment !== undefined ? (pick.experiment_idea ?? null) : now.experiment_idea
  // A template pick is kept through every other press (meta.style is written whole).
  const recipe = pick.recipe ?? now.recipe
  return { motion, captions, ...(recipe ? { recipe } : {}), experiment, experiment_idea, rejected, by: 'Krish', at }
}

/** Record his press on the piece (meta.style), guarded on the row's updated_at so a write in between is kept. */
export async function saveStyle(db: SupabaseClient, pieceId: string, pick: StylePick, now = new Date()): Promise<SavedStyle> {
  let saved: SavedStyle | null = null
  let result: Awaited<ReturnType<typeof patchMeta>>
  try {
    result = await patchMeta(db as unknown as StoreDb, pieceId, meta => {
      saved = nextStyle(meta, pick, now.toISOString())
      return { ...meta, style: saved }
    })
  } catch (e) {
    if (e instanceof StoreError) throw new StyleError(e.status, e.message)
    throw e
  }
  if (result.ok === false) throw new StyleError(result.reason === 'busy' ? 409 : 503, result.reason === 'busy' ? 'piece_busy' : 'board_store_unavailable')
  return saved!
}
