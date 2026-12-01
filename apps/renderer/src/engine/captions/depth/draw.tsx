import React from 'react'
import type { EngineRenderProps } from '../../props'
import type { DepthThemeName } from '../names'
import { F, LIFT, clamp, clean, livePage, outCubic, scale, settle, since, textWidth, type Aspect, type Box, type Face, type Page } from '../kit'
import { CAPTION_FONT } from '../../../house/geometry'
import { OUTFIT_SLANT_DEG, quietCase, quietInk, quietKey } from '../styles/outfit-quiet'
import { exitProgress, exitStart, root, wrap, type Draw } from '../draw'

/** The shared kit of the depth caption styles (29 Nov 2026): big type partly behind his head and partly in front of him.
 *
 *  Each caption page carries its roles (props captions[].depth, written by compile, velib/depth_captions.py): which of
 *  the page's words each role sets and the role's box in output frame pixels. `behind` is drawn by FormatMaster between
 *  his take and his matted subject, so his head crosses it; every other role is drawn in front of him by BrandFrame.
 *  Positions come from the role boxes and all of the role's words, so nothing reflows as words arrive: a word not yet
 *  said keeps its place, hidden, and appears on its own frame.
 *
 *  Brand kit only: Anton capitals, Fraunces italic (the brand dek), Archivo capitals, and the tokens. The accent is the
 *  channel token, which compile sets to the series colour on a series day and to mint on an off day (in v5, whose day
 *  colours are retired, the series colour is cream). The behind type follows what sits behind it (behindInk): ink with a
 *  hard mint offset over his pale real wall, cream over the ink a close anchor fades his wall into, or a canvas ground. */

export type RoleName = 'behind' | 'front' | 'kicker' | 'hero' | 'tag'
export type Role = { words: number[]; box: Box; ground?: 'pale' | 'dark' | undefined; tone?: 'ink' | 'cream' | undefined }
export type Roles = { [K in RoleName]?: Role | undefined }
/** How a role is set: Anton capitals, Fraunces italic, small Archivo capitals, Archivo capitals on a chip, or his caption
 *  face (Ruling, Krish, 2026-12-01: captions in Outfit), lower case as said: Outfit Black behind him (`outfitBlack`) and
 *  Outfit Regular in front with the page's key word Black and slanted (`outfit`). */
export type Look = 'anton' | 'serif' | 'kicker' | 'chip' | 'outfit' | 'outfitBlack'

export interface DepthDesign {
  name: DepthThemeName
  looks: Partial<Record<RoleName, Look>>
  /** The roles a page falls into when compile wrote none (a still, the caption-steady audit). */
  split: (page: Page) => Partial<Record<RoleName, number[]>>
}

export const FRONT_ROLES = ['kicker', 'front', 'hero', 'tag'] as const

/** Where each role sits when compile wrote no boxes: the behind line at head height, the front lines under his chin. */
export const DEFAULT_BOXES: Record<Aspect, Record<RoleName, Box>> = {
  '9:16': { kicker: { left: 70, top: 340, width: 940, height: 80 }, behind: { left: 70, top: 430, width: 940, height: 330 },
    front: { left: 70, top: 1136, width: 786, height: 168 }, hero: { left: 70, top: 1136, width: 786, height: 168 },
    tag: { left: 70, top: 1150, width: 600, height: 120 } },
  '16:9': { kicker: { left: 192, top: 110, width: 1536, height: 60 }, behind: { left: 192, top: 180, width: 1536, height: 330 },
    front: { left: 192, top: 760, width: 1536, height: 266 }, hero: { left: 192, top: 760, width: 1536, height: 266 },
    tag: { left: 192, top: 800, width: 800, height: 120 } },
}

/** The page's roles: compile's, else the design's own split in the default boxes. */
export function rolesOf(design: DepthDesign, props: Pick<EngineRenderProps, 'aspect'>, page: Page): Roles {
  if (page.depth) return page.depth
  const out: Roles = {}
  for (const [name, words] of Object.entries(design.split(page)) as [RoleName, number[]][]) {
    if (words.length) out[name] = { words, box: DEFAULT_BOXES[props.aspect][name] }
  }
  return out
}

const SET: Record<Look, { face: Face; caps: boolean; lh: number; gap: number }> = {
  anton: { face: 'anton', caps: true, lh: 0.9, gap: 0.2 },
  serif: { face: 'frauncesItalic', caps: false, lh: 1.02, gap: 0.24 },
  kicker: { face: 'archivo700', caps: true, lh: 1.1, gap: 0.32 },
  chip: { face: 'archivo900', caps: true, lh: 1, gap: 0.26 },
  outfit: { face: 'outfit400', caps: false, lh: 1.05, gap: 0.24 },
  outfitBlack: { face: 'outfit900', caps: false, lh: 0.95, gap: 0.22 },
}

/** The largest size at which a role's words fit its box, wrapped greedily (no word split), and the rows. */
export function setRole(texts: string[], box: Box, look: Look, aspect: Aspect): { size: number; rows: number[][]; gap: number; lh: number } {
  const { face, caps, lh, gap } = SET[look]
  const cap = look === 'kicker' ? 64 * scale(aspect) : look === 'chip' ? Math.min(96 * scale(aspect), box.height * 0.62) : box.height / lh
  const pad = look === 'chip' ? 0.56 : 0
  let size = Math.max(12, cap)
  for (let i = 0; i < 80; i++) {
    const width = box.width - pad * size
    const rows = wrap(texts, size, width, face, caps, size * gap)
    const wide = rows.some((r) => r.length === 1 && textWidth(texts[r[0]!]!, size, face, caps) > width)
    if (rows.length * size * lh <= box.height && !wide) return { size: Math.round(size), rows, gap, lh }
    size *= 0.94
  }
  return { size: Math.round(size), rows: wrap(texts, size, box.width, face, caps, size * gap), gap, lh }
}

/** What sits behind a behind role: compile's measure (role.ground), else a canvas ground is dark and his wall pale. */
export function behindGround(props: Pick<EngineRenderProps, 'layout'>, role: Role): 'pale' | 'dark' {
  return role.ground ?? (props.layout?.mode === 'canvas' ? 'dark' : 'pale')
}

/** The behind role's colour follows what sits behind it (29 Nov 2026, depth-split on a close anchor drew ink letters on the
 *  ink band above his head): ink with a hard mint offset over his pale wall, cream over the ink or a canvas ground. The
 *  offset on a dark ground is the channel colour, as it was, unless the channel is cream itself (v5, whose day colours are
 *  retired): a cream offset under cream type is no offset, only a copy that fills each letter's inner corners into steps
 *  (29 Nov 2026 frames of depth-split on his close take), so it is mint there. */
export function behindInk(props: Pick<EngineRenderProps, 'layout' | 'tokens'>, role: Role, drop: number, glow = ''): { color: string; textShadow: string } {
  const { tokens } = props
  const darkOffset = tokens.channel === tokens.cream ? tokens.mint : tokens.channel
  return behindGround(props, role) === 'pale'
    ? { color: tokens.ink, textShadow: `${drop}px ${drop}px 0 ${tokens.mint}${glow}` }
    : { color: tokens.cream, textShadow: `${drop}px ${drop}px 0 ${darkOffset}${glow}` }
}

/** One role drawn in its box. A plain function, so a still and a render agree frame for frame. */
function roleView(props: EngineRenderProps, page: Page, role: Role, look: Look, layer: 'behind' | 'front', frame: number,
  name: RoleName): React.ReactElement {
  const { tokens } = props
  const said = look === 'outfit' || look === 'outfitBlack'
  const texts = role.words.map((i) => look === 'serif' ? clean(page.words[i]!.text) : said ? quietCase(page.words[i]!.text) : clean(page.words[i]!.text).toUpperCase())
  const key = said ? quietKey(page) : -1
  const { size, rows, gap, lh } = setRole(texts, role.box, look, props.aspect)
  const drop = Math.max(4, Math.round(size * (look === 'serif' ? 0.03 : 0.04)))
  const glow = props.finish?.glow && look === 'serif'
    ? `, 0 0 ${Math.round(size * 0.16)}px color-mix(in srgb, ${tokens.cream} 40%, transparent)` : ''
  // His caption face reads its colour from the ground measured under the role (role.tone, velib/caption_tone.py), with
  // the quiet glow and no offset; the other looks keep their own rules.
  const ink = said ? quietInk(tokens, role.tone ?? (layer === 'behind' ? (behindGround(props, role) === 'pale' ? 'ink' : 'cream') : 'cream'))
    : layer === 'behind' ? behindInk(props, role, drop, glow)
    : look === 'chip' ? { color: tokens.ink } : { color: tokens.cream, textShadow: `${LIFT}${glow}` }
  const face = said ? { fontFamily: CAPTION_FONT, fontWeight: look === 'outfitBlack' ? 900 : 400, letterSpacing: look === 'outfitBlack' ? '-0.02em' : '0' }
    : look === 'serif' ? { fontFamily: F.dek, fontStyle: 'italic' as const, fontWeight: 500, letterSpacing: '-0.02em' }
    : look === 'anton' ? { fontFamily: F.display, fontWeight: 400, letterSpacing: '0' }
      : { fontFamily: F.structure, fontWeight: look === 'chip' ? 900 : 700, letterSpacing: look === 'kicker' ? '0.08em' : '0.02em' }
  const word = (j: number) => {
    const i = role.words[j]!, w = page.words[i]!
    if (frame < w.atFrame - 1) return <span key={i} style={{ visibility: 'hidden' }}>{texts[j]}</span>
    const t = since(frame, w.atFrame, props.fps) / 0.2
    const move = layer === 'behind' ? `scale(${settle(t).toFixed(4)})` : `translateY(${((1 - outCubic(t)) * size * 0.12).toFixed(2)}px)`
    // The key word in his caption face is Black and slanted 10 degrees (Outfit has no italic); weight and slant, never a colour.
    const keyed = said && i === key
    // His caption face is whole on the word's own frame, as outfit-quiet is, so a word reads the frame it is said.
    return <span key={i} data-depth-key={keyed || undefined} style={{ display: 'inline-block', opacity: said ? 1 : clamp(t * 3),
      transform: keyed ? `${move} skewX(${OUTFIT_SLANT_DEG}deg)` : move, ...(keyed ? { fontWeight: 900 } : {}) }}>{texts[j]}</span>
  }
  const line = (r: number[], ri: number) => <div key={ri} style={{ display: 'flex', justifyContent: 'center', gap: size * gap, lineHeight: lh }}>
    {r.map(word)}</div>
  const first = page.words[role.words[0]!]!
  const body = look === 'chip'
    ? <div style={{ display: 'inline-flex', flexDirection: 'column', padding: `${Math.round(size * 0.14)}px ${Math.round(size * 0.28)}px`,
      borderRadius: Math.round(size * 0.22), background: tokens.channel, visibility: frame < first.atFrame - 1 ? 'hidden' : 'visible' }}>
      {rows.map(line)}</div>
    : rows.map(line)
  return <div key={name} data-depth-role={name} style={{ position: 'absolute', left: role.box.left, top: role.box.top, width: role.box.width,
    height: role.box.height, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center',
    fontSize: size, whiteSpace: 'nowrap', ...face, ...ink }}>{body}</div>
}

/** The behind and front draws of one depth design. */
export function depthDraws(design: DepthDesign): { behind: Draw; front: Draw } {
  // A design in his caption face hard-cuts page to page, as outfit-quiet does; the others fade out over 5 frames.
  const said = Object.values(design.looks).some((l) => l === 'outfit' || l === 'outfitBlack')
  const out = (page: Page, frame: number, fps: number) => said ? 1 : 1 - exitProgress(page, exitStart(page, 5, fps), frame)
  const look = (role: RoleName): Look => design.looks[role] ?? (role === 'kicker' ? 'kicker' : role === 'tag' ? 'chip' : 'anton')
  const behind: Draw = (props, frame) => {
    const live = livePage(props, frame); if (!live) return null
    const role = rolesOf(design, props, live.page).behind
    if (!role) return null
    const o = out(live.page, frame, props.fps)
    return <div data-depth-caption={design.name} data-depth-layer="behind" style={{ position: 'absolute', inset: 0, pointerEvents: 'none',
      ...(o < 1 ? { opacity: o } : {}) }}>{roleView(props, live.page, role, look('behind'), 'behind', frame, 'behind')}</div>
  }
  const front: Draw = (props, frame) => {
    const live = livePage(props, frame); if (!live) return null
    const roles = rolesOf(design, props, live.page)
    const present = FRONT_ROLES.filter((r) => roles[r])
    if (!present.length) return null
    const o = out(live.page, frame, props.fps)
    const frameBox = props.aspect === '9:16' ? { left: 0, top: 0, width: 1080, height: 1920 } : { left: 0, top: 0, width: 1920, height: 1080 }
    return root(design.name, frameBox, present.map((r) => roleView(props, live.page, roles[r]!, look(r), 'front', frame, r)),
      o < 1 ? { opacity: o } : {})
  }
  return { behind, front }
}

/** Indices from `from` up to but not including `to`. */
export const span = (from: number, to: number) => Array.from({ length: Math.max(0, to - from) }, (_, i) => from + i)
