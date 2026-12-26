import { CAPTION_THEMES } from './captions/names'
import { z } from 'zod'
import { EngineMotionSchema } from './kit/motionProfiles'
import { EngineIngredientsSchema } from './kit/ingredients'
import { EngineImpactSchema } from './kit/impact'
import { EngineLayoutSchema } from './kit/layout'

/** What `ve compile` hands the renderer for one cut: everything already resolved to frames on ONE clock.
 *  The spec (packages/contracts/src/production-spec.ts) speaks in word indexes; this speaks in frames.
 *  Devices never see words, seconds or hex: they get frames, events and colour tokens. */

const Frame = z.number().int().nonnegative()

export const EngineTokensSchema = z.object({
  ink: z.string(), inkDeep: z.string(), inkSoft: z.string(), cream: z.string(), mint: z.string(),
  channel: z.string(), // the series colour: identity only (pill, mark shadow, caption shadow)
}).strict()

export const EngineImageSchema = z.object({ src: z.string().min(1), pixelWidth: z.number().int().positive(), pixelHeight: z.number().int().positive() }).strict()

export const EngineEventSchema = z.object({
  id: z.string().min(1),
  obj: z.string().min(1),
  verb: z.enum(['enter', 'move', 'mark', 'fill', 'stamp', 'count_to', 'highlight', 'carry', 'exit', 'draw', 'bounce', 'sulk', 'wave', 'add', 'chip', 'type', 'send', 'pick', 'drop', 'grey', 'multiply', 'dim', 'thin', 'grow', 'light', 'connect', 'rest_on', 'stripe']),
  toState: z.string().min(1),
  atFrame: Frame,
  sfx: z.string().optional(),
}).strict()

export const EngineObjectSchema = z.object({
  obj: z.string().min(1),
  device: z.string().min(1),
  meaning: z.string().min(1),
  dataset: z.object({
    unit: z.string(), denominator: z.number().nullable(), producerLabel: z.string().min(2),
    rows: z.array(z.object({ label: z.string(), value: z.number() }).strict()),
  }).strict().optional(),
  variants: z.record(z.string(), z.string()).default({}),
  /** Device-specific parameters, validated by the device's own schema (devices/<id>/schema.ts). */
  params: z.record(z.string(), z.unknown()).default({}),
  fromFrame: Frame,
  toFrame: Frame,
}).strict()

/** Props a recorded cut was compiled with before 24 Nov 2026 (docs/plans/**, records kept as written) may name a
 *  'call' beat. It reads as a landing beat with no landing, a closing beat like any other: nothing draws a call
 *  (Ruling, Krish, 2026-11-24: "the signature format is the 5 Whys; get rid of everything that suggests predictions,
 *  calls, dated, odds or scores"). Compile never writes one. */
const archivedRole = (role: unknown) => role === 'call' ? 'landing' : role

export const EngineBeatSchema = z.object({
  id: z.string().min(1),
  // `why` is one rung of the why-ladder (chrome/WhyStep.tsx), `landing` is where it lands (chrome/LandingCard.tsx).
  role: z.preprocess(archivedRole, z.enum(['hook', 'anchor', 'bridge', 'pivot', 'payoff', 'why', 'landing'])),
  /** A why beat's rung (spec beat.why; packages/contracts/src/whys.ts WhyRung): drawn by chrome/WhyStep.tsx. */
  why: z.object({ n: z.number().int().min(1).max(7), question: z.string().min(1), strength: z.enum(['documented', 'inferred', 'open']) }).strict().optional(),
  /** A landing beat's landing (spec beat.landing; whys.ts WhyLanding): drawn by chrome/LandingCard.tsx in place of the captions. */
  landing: z.object({ shows: z.string().min(1), open_question: z.string().min(1) }).strict().optional(),
  layout: z.enum(['P1', 'P3', 'P6', 'F1', 'F3', 'STAGE', 'SPLIT', 'WINDOW']),
  /** The beat's shot type under the shot grammar (spec beat.shot; docs/ve/INGREDIENTS.md, "Shot grammar"). */
  shot: z.enum(['band', 'stage', 'anchor', 'canvas', 'plate', 'number', 'chapter', 'title', 'end', 'cutaway']).optional(),
  /** A cutaway beat's lock-up (shot `cutaway`, kit/cutaway.tsx; the Skool x Jack Roberts reference Krish liked, 1 Dec 2026):
   *  the phrase's own words on their spoken frames, `key` the ones set heavy and slanted. Compile writes it from the beat's
   *  span; the captions leave these words to it. */
  cutaway: z.object({ words: z.array(z.object({ text: z.string().min(1), atFrame: Frame, key: z.boolean() }).strict()).min(1).max(8),
    inFrames: z.number().int().nonnegative().optional(), outFrames: z.number().int().nonnegative().optional() }).strict().optional(),
  face: z.enum(['full', 'window', 'off']).optional(),
  plate: z.object({ source: z.string().min(1), crop: z.string().min(1).optional() }).strict().optional(),
  backdrop: z.object({ src: z.string().min(1) }).strict().optional(),
  /** The box his face takes in the frame on this beat, from the take's face track (compile, velib/keepout.py; Krish,
   *  2026-11-19: "the card generates over my face"). Nothing is drawn over it. */
  faceKeepOut: z.object({ left: z.number(), top: z.number(), width: z.number(), height: z.number() }).strict().optional(),
  /** Where this beat's devices go when a depth caption's line meets the staging's region: the band of that region clear of
   *  every line under the beat (compile, velib/keepout.py device_band). Absent, the devices share the staging's region. */
  deviceRegion: z.object({ left: z.number(), top: z.number(), width: z.number(), height: z.number() }).strict().optional(),
  fromFrame: Frame,
  toFrame: Frame,
  uses: z.array(z.string()),
  transitionOut: z.enum(['cut', 'cut_on_curve', 'carry', 'zoom_out']),
  /** Approved frame within this beat; when absent, use 80% through the beat. */
  keyFrame: Frame.optional(),
  sectionBeat: z.boolean().default(false), // the beat that carries the channel pill
}).strict()

/** One role of a depth caption page (captions/depth): which of the page's words it sets and its box in output frame
 *  pixels, both from compile (velib/depth_captions.py), so the type never reflows as words arrive. */
export const EngineDepthRoleSchema = z.object({
  words: z.array(z.number().int().nonnegative()).min(1),
  box: z.object({ left: z.number(), top: z.number(), width: z.number().positive(), height: z.number().positive() }).strict(),
  /** What sits behind the behind role (compile, velib/depth_captions.py ground_tone): `pale`, his real wall, or `dark`, the
   *  ink a close anchor fades his wall into above his head, or a canvas ground. The line is ink with a mint offset on
   *  `pale` and cream on `dark` (captions/depth/draw.tsx). Absent: dark on a canvas, pale elsewhere. */
  ground: z.enum(['pale', 'dark']).optional(),
  /** The colour this role is set in, chosen from the pixels measured behind its box (compile, velib/caption_tone.py): ink on
   *  a pale ground, cream on a dark or busy one. Absent: the role's own rule (behindInk, cream in front). */
  tone: z.enum(['ink', 'cream']).optional(),
}).strict()

export const EngineCaptionPageSchema = z.object({
  fromFrame: Frame,
  toFrame: Frame,
  words: z.array(z.object({ text: z.string().min(1), atFrame: Frame }).strict()).min(1),
  swipeIndex: z.number().int().nonnegative().nullable(), // the one mint-swiped word on the page
  /** The colour the page is set in, chosen from the pixels measured behind its caption box over its frames (compile,
   *  velib/caption_tone.py; 30 Nov 2026 plan, "text colour is chosen from the background"): `ink` on a pale ground, `cream`
   *  on a dark or busy one. Read by the themes that set their colour by the ground (outfit-quiet); absent, cream. */
  tone: z.enum(['ink', 'cream']).optional(),
  /** A depth caption theme's roles on this page (captions/depth): `behind` is drawn between his take and his matted
   *  subject, so his head crosses it; every other role is drawn in front of him. */
  depth: z.object({
    behind: EngineDepthRoleSchema.optional(), front: EngineDepthRoleSchema.optional(), kicker: EngineDepthRoleSchema.optional(),
    hero: EngineDepthRoleSchema.optional(), tag: EngineDepthRoleSchema.optional(),
  }).strict().optional(),
}).strict().superRefine((page, context) => {
  for (const [role, value] of Object.entries(page.depth ?? {})) {
    for (const index of value?.words ?? []) {
      if (index >= page.words.length) context.addIssue({ code: 'custom', path: ['depth', role], message: `word ${index} is not on the page` })
    }
  }
})

/** Picture from a take: each segment is one EDL entry. trimBeforeFrames is the SAME source offset the dialogue
 *  segment uses, so picture can never drift from its audio (INV-ONE-CLOCK). Empty for voiceover cuts. */
export const EngineSegmentSchema = z.object({
  src: z.string().min(1), trimBeforeFrames: Frame, fromFrame: Frame, durationFrames: z.number().int().positive(),
  crop: z.object({ x: z.number(), y: z.number(), scale: z.number().positive() }).strict().optional(),
}).strict()

export const EngineAudioSchema = z.object({
  /** The premixed dialogue + bed stem from ve's audio step (make.py loudness), placed at the render's frame 0: the
   *  sting's first frame when the cut has one (props.sting), else the cut's own frame 0. */
  stem: z.object({ src: z.string().min(1), trimBeforeFrames: Frame }).strict(),
  sfx: z.array(z.object({ src: z.string().min(1), atFrame: Frame, gainDb: z.number().max(0) }).strict()).default([]),
}).strict()

/** A sting clip, byte for byte the one Krish saw (config/intro-sting.json clips.16x9.<series>): ve-render refuses a
 *  file whose sha256 is not this one. */
export const EngineStingSchema = z.object({
  src: z.string().min(1),
  series: z.enum(['follow_the_money', 'mind_the_gap', 'under_the_hood']),
  frames: z.number().int().positive(),
  sha256: z.string().regex(/^[0-9a-f]{64}$/),
  /** The cut's own frame the sting plays at: the hook's last frame + 1 (config/brand-palette.json long_cut sting
   *  after_hook; SOCIAL-BEST-PRACTICES-2026 section 4.3, a brand sting follows the hook, never precedes it). Absent or 0
   *  is the retired sting in front of the cut, kept so props made that way still render as they were. */
  atFrame: z.number().int().nonnegative().optional(),
}).strict()

export const EngineRenderPropsSchema = z.object({
  character: z.object({
    poses: z.array(z.object({ fromFrame: Frame, pose: z.string(), spot: z.string(), sinkPx: z.number(), x: z.number(), width: z.number() }).strict()),
    mouth: z.array(z.boolean()), blinks: z.array(Frame),
    images: z.record(z.string(), z.object({ closed: z.string(), open: z.string(), blink: z.string() }).strict()),
    seed: z.string(),
  }).strict().optional(),
  renderTheme: z.literal('makeyourmindup-v5').optional(),
  pieceId: z.string().min(1),
  cutId: z.string().min(1),
  format: z.enum(['face-with-proof', 'scoreboard-test', 'voice-led-pictures', 'hand-held-screen', 'two-passports', 'why-ladder-v5']),
  aspect: z.enum(['9:16', '16:9']),
  fps: z.literal(30),
  durationFrames: z.number().int().positive(),
  tokens: EngineTokensSchema,
  /** The house colours, when the cut is drawn in a style's own palette (style.palette): his brand marks keep them
   *  (Ruling, Krish, 2026-11-16: a style may bring its own colours). Absent, the marks use tokens. */
  brandTokens: EngineTokensSchema.optional(),
  series: z.object({ label: z.string().min(1), day: z.string().min(1), promise: z.string().min(1), site: z.string().min(1) }).strict(),
  brand: z.object({ mark: EngineImageSchema, logo: EngineImageSchema, stacked: EngineImageSchema }).strict(),
  /** true: the body of the cut carries the mark tile and the stage header's logo, only for a piece the palette still lets
   *  (dated before its logo rule). Absent or false: no logo in the body (Ruling, Krish, 2026-11-17 and 18: the logo only on
   *  the animated title frame and the close card, "NO ICONS"; config/brand-palette.json logo_rule). It was the other way
   *  round, so every spec that forgot the flag drew the icon. */
  bodyLogo: z.boolean().optional(),
  /** false on a cut dated from 27 Nov: no beat carries the series-name pill (ChannelPill, StageHeader's pill). S3h on the
   *  v5 outro is the cut's one wordmark and the sub brands do not feature (Ruling, Krish, 2026-11-27: "agree"; earlier,
   *  2026-11-26: "the sub brands do not need to feature"; config/brand-palette.json marks_rule). Absent: as signed (F33). */
  seriesPill: z.literal(false).optional(),
  /** false on a cut dated from 27 Nov: the why-ladder title card (v5_title) carries no V4 under its lines (Ruling, Krish,
   *  2026-11-27: "agree"; marks_rule). Absent: the card keeps V4, as signed (F33). */
  titleCardMark: z.literal(false).optional(),
  segments: z.array(EngineSegmentSchema).default([]),
  audio: EngineAudioSchema,
  captions: z.array(EngineCaptionPageSchema).min(1),
  /** 'house' pages in the ink box; 'word' shows one word at a time, off the face, under a held title. */
  captionStyle: z.enum(['house', 'word']).optional(),
  /** A caption theme from captions/names.ts drawn instead of the house caption (Krish, 2026-11-11). */
  captionTheme: z.enum(CAPTION_THEMES).optional(),
  /** Where a caption theme sits, chosen with it and apart from the motion style (spec style.captions.placement;
   *  Krish, 2026-11-13: "the captions should be decoupled from the animation styles"): the lower band (the default),
   *  the centre of the frame, or the upper strip. Every place is inside every channel's safe area (captions/kit.ts). */
  captionPlacement: z.enum(['lower', 'centre', 'upper', 'seam', 'chin']).optional(),
  title: z.string().min(1).optional(),
  /** The episode title moment (spec title_moment; Krish, 2026-11-17: "seamlessly flowing out of the captions and back
   *  in to them again"): the words he says as the title, each on its spoken frame. The captions leave these words out,
   *  and the renderer draws them as the title (title/TitleMoment.tsx) until his next word. */
  titleMoment: z.object({
    fromFrame: z.number().int().nonnegative(),
    toFrame: z.number().int().positive(),
    /** 'fade' when the captions take his next words while the finished title still holds. */
    release: z.enum(['captions', 'fade']).optional(),
    /** The title lands on a card that slams in over the caption band (spec title_moment.card; Krish, 18 Nov 2026). */
    card: z.boolean().optional(),
    /** The title is one full-frame lockup with the wordmark inside it (Ruling, Krish, 2026-11-19): compile always says so,
     *  so ve qc can refuse a cut rendered before the lockup. */
    lockup: z.literal(true).optional(),
    /** false on a cut dated from 26 Nov: the lockup carries no wordmark. The stacked V10 it carried is retired (S3h
     *  replaced V10 and V6), and the cut's one wordmark is S3h on its v5 outro (Krish, 2026-11-25, ONE-MARK.md: "there
     *  should only be one of these wordmarks on any given artifact"; Ruling, Krish, 2026-11-26: "1 agreed"). */
    wordmark: z.literal(false).optional(),
    /** Under the shot grammar (Ruling, Krish, 2026-11-20): the lockup builds inside the staging's panel as he says the
     *  line and goes full frame only from this frame, his last title word, for at most 2 s (compile caps toFrame). */
    fullFrom: z.number().int().nonnegative().optional(),
    /** Depth (shot grammar step 5): on an anchor cut with a subject matte, the lockup builds in this box on his wall,
     *  behind his head, while he talks (title/TitleMoment.tsx `behind`); no full-frame hold. */
    behind: z.object({ left: z.number(), top: z.number(), width: z.number().positive(), height: z.number().positive() }).strict().optional(),
    words: z.array(z.object({ text: z.string().min(1), atFrame: z.number().int().nonnegative() }).strict()).min(1),
  }).strict().optional(),
  /** The subject matte of his take (velib/matte.py, `ve matte`): his take with the clipped matte as alpha, frame for frame
   *  with the take, so type can sit behind him and he can be cut out over the panel (shot grammar step 5). */
  matte: z.object({ src: z.string().min(1), sha256: z.string().regex(/^[0-9a-f]{64}$/), takeSha256: z.string().regex(/^[0-9a-f]{64}$/),
    /** Which engine made it (config/ve/matte.json) and that engine's model file. Absent: MediaPipe, as before. */
    engine: z.enum(['mediapipe', 'rvm']).optional(), modelSha256: z.string().regex(/^[0-9a-f]{64}$/).optional() }).strict().optional(),
  /** The classy finish (treatments/Finish.tsx): his take a touch brighter and less saturated, a soft vignette over the
   *  picture under the graphics, a subtle cream glow on depth caption type. No blur and no rim light. Absent: none. */
  finish: z.object({ lift: z.boolean().optional(), vignette: z.boolean().optional(), glow: z.boolean().optional() }).strict().optional(),
  /** One family a frame (spec style.layout.one_typeface; house/geometry.ts setHouseOneFace): every house role is set in the
   *  caption face, Outfit, so a caption, a device and a ground on one frame never mix faces. Absent: the house faces. */
  oneFace: z.literal(true).optional(),
  /** The look the cut is drawn in (spec style.look; config/look.json; house/geometry.ts setHouseLook). Only the News Bill
   *  is carried: with it the display role stays Anton, every other house role is Epunda Slab and the landing card is the
   *  look's band. Absent: v5, every role and card exactly as before (Ruling, Krish, 2026-12-25; the look is opt-in). */
  look: z.literal('news-bill').optional(),
  /** Type in his world (kit/depth.ts, depth/DepthLayer.tsx): the in-world number behind him and the chapter marks. */
  depth: z.array(z.object({
    kind: z.enum(['number', 'chapter']),
    text: z.string().min(1).max(12),
    label: z.string().min(1).max(16).optional(),
    arrangement: z.enum(['beside_left', 'beside_right', 'rotated', 'behind']).optional(),
    accent: z.enum(['mint', 'channel']).optional(),
    behind: z.boolean().optional(),
    fromFrame: Frame, atFrame: Frame, toFrame: z.number().int().positive(),
    head: z.object({ top: z.number(), left: z.number(), right: z.number(), centreY: z.number() }).strict(),
  }).strict()).optional(),
  beats: z.array(EngineBeatSchema).min(1),
  objects: z.array(EngineObjectSchema),
  events: z.array(EngineEventSchema),
  /** Retired with the call card (Ruling, Krish, 2026-11-24): an archived cut's props may still carry its dated call, so
   *  they parse; nothing reads or draws it and compile never writes it. */
  call: z.unknown().optional(),
  // The house close (chrome/EndingBand.tsx, docs/production/CLOSING.md). `ticker` is kept for old props and drawn by nothing.
  ending: z.object({ fromFrame: Frame, url: z.string().min(1), ticker: z.boolean().default(true),
    tagline: z.string().min(1).optional(), cta: z.string().min(1).optional(),
    days: z.array(z.object({ day: z.string().min(1), colour: z.string().min(1) }).strict()).optional(),
    /** 'v5_outro': the close is the Library's outro card (chrome/V5Outro.tsx; Ruling, Krish, 2026-11-26: "1 agreed"):
     *  S3h, "Follow for more", the address and the climb bars, with no tagline, no days row and no series name. compile
     *  sets it on every whole cut dated from 26 Nov (config/brand-palette.json series_close); props without it, every cut
     *  dated before, draw the close they were signed with. */
    look: z.literal('v5_outro').optional(),
    /** The retired series close on the intro sting (Ruling, Krish, 2026-11-20; retired by Ruling, Krish, 2026-11-26:
     *  "1 agreed"): kept only so a series cut dated 23 to 25 Nov, signed with it, still renders as signed (F33). Every
     *  other cut ends on the plain v5 outro card with no sting (EndingBand), and ve render refuses props that carry one
     *  (scripts/velib/compile.py ending_problems). The clip of this cut's shape, byte for byte the one he saw, played at
     *  the END of the cut inside the close; never an opening. ve-render refuses a file whose sha256 is not this one. */
    sting: EngineStingSchema.omit({ atFrame: true }).optional() }).strict().optional(),
  /** The motion style Krish picked (spec style.motion) and its profile; absent means the house motion, unchanged. */
  motion: EngineMotionSchema.optional(),
  /** The transitions, camera and energy chosen per piece (spec style.transitions, style.camera, style.energy;
   *  kit/ingredients.ts); absent means every beat cuts under a still camera, as before. */
  ingredients: EngineIngredientsSchema.optional(),
  /** Impact zoom: small pushes onto his face on the cut's most impactful words, drawn on his take only (kit/impact.ts;
   *  Krish, 2026-11-26: "Zoom for impact ... classy and subtle rather than too aggressive"). Absent: his take holds still. */
  impact: EngineImpactSchema.optional(),
  /** How a graphics-only beat uses the frame (spec style.layout; kit/layout.ts); absent means the layouts' own slots. */
  layout: EngineLayoutSchema.optional(),
  /** The series sting, only straight after the hook (`atFrame`, the hook's last frame + 1): a new design that plays
   *  nothing in front of the hook (Ruling, Krish, 2026-11-12: "Nothing before the hook, ever. Remove the sting exception
   *  for good."), and that compile lays only once he approves it (config/intro-sting.json is retired; none is). The
   *  render draws the hook on frames [0, atFrame), the clip on the next `frames`, then the cut on from atFrame. A sting
   *  with no atFrame, in front of the cut, is refused below. */
  sting: EngineStingSchema.optional(),
  /** Retired with it: the 9 Nov episode card in place of the sting. Refused below. */
  opening: z.object({ kind: z.literal('episode_card'), said: z.string().min(12), on: z.string().min(10) }).strict().optional(),
}).strict().superRefine((props, context) => {
  // Nothing goes before the hook on any cut, ever (Ruling, Krish, 2026-11-12).
  const ruling = 'nothing goes before the hook (Ruling, Krish, 2026-11-12: "Nothing before the hook, ever. Remove the sting exception for good.")'
  if (props.sting && !(props.sting.atFrame ?? 0)) context.addIssue({ code: 'custom', path: ['sting'], message: `a sting in front of the cut: ${ruling}` })
  if (props.opening) context.addIssue({ code: 'custom', path: ['opening'], message: `an episode card in front of the cut: ${ruling}` })
  // The retired close's sting (a cut signed 23 to 25 Nov) is the series' own clip, and an off day has none.
  const close = props.ending?.sting
  if (close && close.series !== props.series.label.replaceAll('.', '_')) {
    context.addIssue({ code: 'custom', path: ['ending', 'sting'], message: `the ${close.series} sting cannot close the ${props.series.label} cut` })
  }
  if (close && props.ending?.days && props.ending.days.length === 0) {
    context.addIssue({ code: 'custom', path: ['ending', 'sting'], message: 'an off-day cut closes on the mint statement card, never a series sting' })
  }
  // The v5 outro shows no sting and no series days (Ruling, Krish, 2026-11-26: "1 agreed"; chrome/V5Outro.tsx).
  if (props.ending?.look === 'v5_outro' && (close || props.ending.days?.length)) {
    context.addIssue({ code: 'custom', path: ['ending', 'look'], message: 'the v5 outro card carries no sting and no series days row' })
  }
  if (!props.sting) return
  // Only the 16:9 long cut of a weekly series piece wears it: the 9:16 short opens straight on its hook
  // (HOOK_IS_THE_INTRO), a proof excerpt (no ending band) is never a whole cut, and an off day wears no sting.
  if (props.aspect !== '16:9') context.addIssue({ code: 'custom', path: ['sting'], message: 'the sting opens only the 16:9 long cut; the 9:16 short opens on its hook' })
  if (!props.ending) context.addIssue({ code: 'custom', path: ['sting'], message: 'the sting opens only a whole cut, never an excerpt' })
  const at = props.sting.atFrame ?? 0
  if (at >= props.durationFrames || (props.ending && at >= props.ending.fromFrame)) {
    context.addIssue({ code: 'custom', path: ['sting', 'atFrame'], message: 'the sting follows the hook, inside the cut and before its close' })
  }
  if (at > 0 && !props.beats.some((beat) => beat.fromFrame === at)) {
    context.addIssue({ code: 'custom', path: ['sting', 'atFrame'], message: 'the sting plays on a beat boundary: the frame after the hook\'s last' })
  }
  if (props.sting.series !== props.series.label.replaceAll('.', '_')) {
    context.addIssue({ code: 'custom', path: ['sting', 'series'], message: `the ${props.sting.series} sting cannot open the ${props.series.label} cut` })
  }
})

export type EngineRenderProps = z.infer<typeof EngineRenderPropsSchema>
export type EngineObject = z.infer<typeof EngineObjectSchema>
export type EngineEvent = z.infer<typeof EngineEventSchema>
export type EngineBeat = z.infer<typeof EngineBeatSchema>
export type EngineTokens = z.infer<typeof EngineTokensSchema>
export type EngineSting = z.infer<typeof EngineStingSchema>
