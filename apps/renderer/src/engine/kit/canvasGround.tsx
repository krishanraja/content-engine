import type { JSX } from 'react'
import { AbsoluteFill, Img } from 'remotion'
import { HOUSE_FONTS, displayWeight } from '../../house/geometry'
import type { EngineTokens } from '../props'
import type { CanvasGround as Ground } from './layout'

/** The canvas staging's ground (kit/staging.ts `canvas`; his third reference, 29 Nov 2026): the whole frame behind his
 *  cut-out take. Brand kit only: ink, cream, the halftone and Anton. Both kinds carry texture on every row, so no run of
 *  flat near-black rows is left for velib/plainframes.py to find (its plain_dark band is 120 px at 1920 high).
 *
 *  - `type-wall`: ink with a fine halftone of cream dots and one giant Anton word in cream at low contrast, centred at
 *    his head height and drawn under his take, so he stands in front of it. A word too long to fill the frame's height
 *    at the frame's width gets outlined echo rows of itself above and below, so the wall still fills the frame.
 *  - `echo-grid`: halftone tiles of his own frames (velib/matte.py echo tiles) in a grid filling the frame, the columns
 *    drifting slowly in turn, under an ink wash so he reads in front of them.
 *
 *  Pure in the frame: a still and a render agree. */

export const DOT_CELL = 12

function Dots({ tokens, width, height }: { tokens: EngineTokens; width: number; height: number }) {
  return <svg data-canvas-dots width={width} height={height} viewBox={`0 0 ${width} ${height}`} style={{ position: 'absolute', inset: 0 }}>
    <defs>
      <pattern id="ve-canvas-dots" width={DOT_CELL} height={DOT_CELL} patternUnits="userSpaceOnUse">
        <circle cx={DOT_CELL / 2} cy={DOT_CELL / 2} r={1.8} fill={tokens.cream} fillOpacity={0.22} />
      </pattern>
    </defs>
    <rect width={width} height={height} fill="url(#ve-canvas-dots)" />
  </svg>
}

/** The giant word's size and rows: as large as fits the frame's width (a little bleed allowed), at most 0.56 of the
 *  frame's height, the main row centred on his head, outlined echo rows filling the rest when the word is long. */
export function typeWallLayout(word: string, width: number, height: number, headY: number) {
  const n = Math.max(1, word.length)
  const size = Math.round(Math.min(width * 1.04 / (0.47 * n), height * 0.56 / 0.86))
  const step = Math.round(size * 0.86)
  const mainTop = Math.round(headY - step / 2)
  const echoes: number[] = []
  if (step < height * 0.4) {
    for (let top = mainTop - step; top + step > 0; top -= step) echoes.push(top)
    for (let top = mainTop + step; top < height; top += step) echoes.push(top)
  }
  return { size, step, mainTop, echoes }
}

function TypeWall({ word, tokens, width, height, headY }: { word: string | undefined; tokens: EngineTokens; width: number; height: number; headY: number }) {
  const text = word?.toUpperCase()
  const at = text ? typeWallLayout(text, width, height, headY) : undefined
  const row = (top: number, main: boolean) => <div key={top} data-canvas-word={main ? 'main' : 'echo'} style={{ position: 'absolute', left: -width,
    width: width * 3, top, height: at!.step, display: 'flex', alignItems: 'center', justifyContent: 'center', whiteSpace: 'pre',
    fontFamily: HOUSE_FONTS.display, fontWeight: displayWeight(), fontSize: at!.size, lineHeight: 1,
    ...(main ? { color: `color-mix(in srgb, ${tokens.cream} 24%, ${tokens.ink})` }
      : { color: 'transparent', WebkitTextStroke: `2px color-mix(in srgb, ${tokens.cream} 14%, transparent)` }) }}>{text}</div>
  return <AbsoluteFill data-canvas-ground="type-wall" style={{ background: `radial-gradient(ellipse at 50% ${Math.round(headY / height * 100)}%, ${tokens.inkSoft} 0%, ${tokens.ink} 72%)`, overflow: 'hidden' }}>
    {at ? at.echoes.map((top) => row(top, false)) : null}
    {at ? row(at.mainTop, true) : null}
    <Dots tokens={tokens} width={width} height={height} />
  </AbsoluteFill>
}

/** The echo grid's cells: columns across the frame, tiles a little taller than wide, one row spare for the drift. */
export function echoGridLayout(width: number, height: number, aspect: '9:16' | '16:9', frame: number) {
  const cols = aspect === '9:16' ? 3 : 5
  const cellW = width / cols, cellH = Math.round(cellW * 1.25)
  const rows = Math.ceil(height / cellH) + 1
  const drift = (frame * 0.35) % cellH
  return { cols, rows, cellW, cellH, offset: (col: number) => col % 2 ? -(cellH - drift) : -drift }
}

function EchoGrid({ tiles, tokens, width, height, frame }: { tiles: string[] | undefined; tokens: EngineTokens; width: number; height: number; frame: number }) {
  if (!tiles?.length) throw new Error('ve: the echo-grid ground needs layout.ground.tiles')
  const at = echoGridLayout(width, height, width < height ? '9:16' : '16:9', frame)
  const gap = 6
  return <AbsoluteFill data-canvas-ground="echo-grid" style={{ backgroundColor: tokens.ink, overflow: 'hidden' }}>
    {Array.from({ length: at.cols }, (_, c) => <div key={c} data-canvas-column={c} style={{ position: 'absolute', left: c * at.cellW, top: 0,
      width: at.cellW, height: at.rows * at.cellH, transform: `translateY(${at.offset(c).toFixed(2)}px)` }}>
      {Array.from({ length: at.rows }, (_, r) => <Img key={r} src={tiles[(r * at.cols + c * 5 + r) % tiles.length]!} style={{ position: 'absolute',
        left: gap / 2, top: r * at.cellH + gap / 2, width: at.cellW - gap, height: at.cellH - gap, objectFit: 'cover' }} />)}
    </div>)}
    <AbsoluteFill data-canvas-wash style={{ background: `radial-gradient(ellipse at 50% 45%, color-mix(in srgb, ${tokens.ink} 48%, transparent) 0%, color-mix(in srgb, ${tokens.ink} 70%, transparent) 100%)` }} />
    <Dots tokens={tokens} width={width} height={height} />
  </AbsoluteFill>
}

/** His head's height on the canvas take, for the type wall's word: the first face box compile wrote, else 0.27 of the
 *  way down his take box (where his head sits on his takes), so the word never jumps between beats. */
export function canvasHeadY(take: { top: number; height: number }, face: { top: number; height: number } | undefined): number {
  return face ? Math.round(face.top + face.height / 2) : Math.round(take.top + take.height * 0.27)
}

export function CanvasGround({ ground, tokens, width, height, frame, headY }: { ground: Ground | undefined; tokens: EngineTokens;
  width: number; height: number; frame: number; headY: number }): JSX.Element {
  return ground?.kind === 'echo-grid'
    ? <EchoGrid tiles={ground.tiles} tokens={tokens} width={width} height={height} frame={frame} />
    : <TypeWall word={ground?.word} tokens={tokens} width={width} height={height} headY={headY} />
}
