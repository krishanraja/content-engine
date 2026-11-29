import React, { isValidElement, type ReactElement, type ReactNode } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it, vi } from 'vitest'

vi.mock('remotion', async (original) => ({
  ...await original<typeof import('remotion')>(),
  Img: (p: React.ImgHTMLAttributes<HTMLImageElement>) => React.createElement('img', p),
}))
vi.mock('../clock', async (o) => ({ ...await o<typeof import('../clock')>(), useEngineFrame: vi.fn(() => 75) }))
import fixture from '../../../../../fixtures/ve/engine-core/props.json'
import { REGIONS } from '../captions/kit'
import { FormatMaster } from '../FormatMaster'
import { EngineRenderPropsSchema } from '../props'
import { CanvasGround, DOT_CELL, canvasHeadY, echoGridLayout, typeWallLayout } from './canvasGround'
import { EngineLayoutSchema } from './layout'
import { CLOSE_ANCHOR_TOP, featherMask, isStaging, stagingGeometry } from './staging'
import { readFileSync } from 'node:fs'

const tokens = { ink: 'rgb(12, 21, 18)', inkDeep: 'rgb(7, 13, 11)', inkSoft: 'rgb(22, 34, 29)', cream: 'rgb(244, 239, 228)', mint: 'rgb(126, 240, 192)', channel: 'rgb(255, 106, 77)' }
type Box = { left: number; top: number; width: number; height: number }
const inside = (b: Box, w: number, h: number) => b.left >= 0 && b.top >= 0 && b.left + b.width <= w && b.top + b.height <= h
const meets = (a: Box, b: Box) => a.height > 0 && b.height > 0 && a.top < b.top + b.height && a.top + a.height > b.top && a.left < b.left + b.width && a.left + a.width > b.left

describe('the canvas staging (29 Nov 2026)', () => {
  it('stages both aspects and is always cut out over a whole-frame panel', () => {
    expect(isStaging('canvas', '9:16')).toBe(true)
    expect(isStaging('canvas', '16:9')).toBe(true)
    for (const [aspect, tall] of [['9:16', false], ['16:9', true], ['16:9', false]] as const) {
      const [w, h] = aspect === '9:16' ? [1080, 1920] : [1920, 1080]
      for (const placement of ['lower', 'centre', 'upper', 'seam', 'chin'] as const) {
        const g = stagingGeometry('canvas', aspect, placement, true, false, tall)
        expect(g.cutout).toBe(true)
        expect(g.take.radius).toBe(0)
        expect(g.take.border).toBe(false)
        expect(g.panel).toMatchObject({ left: 0, top: 0, width: w, height: h })
        for (const b of [g.take, g.region, ...(g.props ?? [])]) expect(inside(b, w, h)).toBe(true)
        for (const b of [g.region, ...(g.props ?? [])]) expect(meets(b, REGIONS[aspect][placement])).toBe(false)
      }
    }
  })

  it('9:16: him large, anchored bottom centre, the devices above his head, no prop box', () => {
    const g = stagingGeometry('canvas', '9:16', 'chin', true)
    expect(g.take).toMatchObject({ left: 76, top: 269, width: 929, height: 1651 })
    expect(g.take.top + g.take.height).toBe(1920)
    expect(Math.abs(g.take.left + g.take.width / 2 - 540)).toBeLessThanOrEqual(1)
    expect(g.region).toEqual({ left: 60, top: 290, width: 960, height: 260 })
    expect(g.props).toBeUndefined()
  })

  it('16:9: a vertical take is a full-height column with the devices left and a prop box right; a wide take fills the frame', () => {
    const tall = stagingGeometry('canvas', '16:9', 'upper', true, false, true)
    expect(tall.take).toMatchObject({ left: 656, top: 0, width: 608, height: 1080 })
    expect(tall.region.left + tall.region.width).toBeLessThanOrEqual(tall.take.left)
    expect(tall.props![0]!.left).toBeGreaterThanOrEqual(tall.take.left + tall.take.width)
    const wide = stagingGeometry('canvas', '16:9', 'lower', true, false, false)
    expect(wide.take).toMatchObject({ left: 0, top: 0, width: 1920, height: 1080 })
    expect(wide.region).toMatchObject({ left: 96, top: 120, width: 760, height: 300 })
  })

  it('takes a ground and a tall take in the layout', () => {
    expect(EngineLayoutSchema.safeParse({ mode: 'canvas', ground: { kind: 'type-wall', word: 'VERTICAL' }, tallTake: true }).success).toBe(true)
    expect(EngineLayoutSchema.safeParse({ mode: 'canvas', ground: { kind: 'echo-grid', tiles: ['a.png'] } }).success).toBe(true)
    expect(EngineLayoutSchema.safeParse({ mode: 'canvas', ground: { kind: 'type-wall', word: 'THIRTEENCHARS' } }).success).toBe(false)
    expect(EngineLayoutSchema.safeParse({ mode: 'canvas', ground: { kind: 'moment' } }).success).toBe(false)
  })
})

describe('the canvas ground', () => {
  it('type wall: ink, a fine halftone and the giant word centred on his head, under his take', () => {
    const html = renderToStaticMarkup(React.createElement(CanvasGround, { ground: { kind: 'type-wall', word: 'frame' }, tokens, width: 1080, height: 1920, frame: 0, headY: 700 }))
    expect(html).toContain('data-canvas-ground="type-wall"')
    expect(html).toContain('id="ve-canvas-dots"')
    expect(html).toContain('>FRAME<')
    expect(DOT_CELL).toBeLessThan(120)
    const at = typeWallLayout('FRAME', 1080, 1920, 700)
    expect(Math.abs(at.mainTop + at.step / 2 - 700)).toBeLessThanOrEqual(1)
    // A short word on a tall frame is wall-wide; outlined echo rows fill the rest so no band is bare ink.
    expect(at.echoes.length).toBeGreaterThan(0)
    const wide = typeWallLayout('FRAME', 1920, 1080, 400)
    expect(wide.step).toBeGreaterThanOrEqual(0.4 * 1080)
    expect(wide.step).toBeLessThanOrEqual(0.6 * 1080 + 1)
  })

  it('echo grid: his tiles fill the frame, drifting deterministically, under an ink wash', () => {
    const ground = { kind: 'echo-grid' as const, tiles: ['t1.png', 't2.png', 't3.png'] }
    const draw = (frame: number) => renderToStaticMarkup(React.createElement(CanvasGround, { ground, tokens, width: 1080, height: 1920, frame, headY: 700 }))
    expect(draw(30)).toBe(draw(30))
    expect(draw(30)).not.toBe(draw(60))
    expect(draw(30)).toContain('src="t2.png"')
    expect(draw(30)).toContain('data-canvas-wash')
    for (const frame of [0, 37, 500]) {
      const g = echoGridLayout(1080, 1920, '9:16', frame)
      for (let c = 0; c < g.cols; c++) {
        expect(g.offset(c)).toBeLessThanOrEqual(0)
        expect(g.offset(c) + g.rows * g.cellH).toBeGreaterThanOrEqual(1920)
      }
    }
    expect(() => renderToStaticMarkup(React.createElement(CanvasGround, { ground: { kind: 'echo-grid' }, tokens, width: 1080, height: 1920, frame: 0, headY: 700 }))).toThrow(/needs layout.ground.tiles/)
  })

  it('finds his head from the first face box, else from his take box, so the word never jumps', () => {
    expect(canvasHeadY({ top: 269, height: 1651 }, { top: 600, height: 300 })).toBe(750)
    expect(canvasHeadY({ top: 269, height: 1651 }, undefined)).toBe(Math.round(269 + 1651 * 0.27))
  })

  it('FormatMaster draws the ground under his cut-out take', () => {
    const SHA = 'a'.repeat(64)
    const props = EngineRenderPropsSchema.parse({ ...fixture, layout: { mode: 'canvas', ground: { kind: 'type-wall', word: 'FRAME' } },
      segments: [{ src: 'take.mp4', trimBeforeFrames: 0, fromFrame: 0, durationFrames: 120 }], matte: { src: 'matte.webm', sha256: SHA, takeSha256: SHA } })
    const first = ((FormatMaster(props) as ReactElement<{ children: ReactNode[] }>).props.children as ReactNode[])[0] as ReactNode[]
    const keys = first.flatMap((n) => isValidElement(n) ? [String(n.key)] : [])
    expect(keys).toEqual(['staging-ground', 'segment-0'])
    expect((first[0] as ReactElement<Record<string, unknown>>).props['data-staging']).toBe('canvas')
  })
})

describe('close framing (29 Nov 2026, his 28 Nov close-up)', () => {
  // His face as the face keep-out measured it on that take (velib/keepout.py, grown 10%), over the whole 5 s window, in
  // each close staging: compile refuses anything that meets it, so the geometry must leave room round it.
  const FACE: Record<string, Box> = {
    canvas: { left: 303, top: 906, width: 396, height: 484 },
    stage: { left: 551, top: 938, width: 416, height: 470 },
    // The anchor's box moves with its take box (lowered CLOSE_ANCHOR_TOP, 430, since 29 Nov; it was 500, and 760 under
    // the upper band).
    anchor: { left: 128, top: 584, width: 749, height: 845 },
    anchorUp: { left: 128, top: 584, width: 749, height: 845 },
  }
  const SAFE = { left: 60, width: 960 }   // inside the 60 px side margins of the 9:16 frame

  it('keeps every box inside the frame and the region and the upper captions clear of his face', () => {
    for (const mode of ['canvas', 'stage', 'anchor'] as const) {
      for (const cutout of [false, true]) {
        const g = stagingGeometry(mode, '9:16', 'upper', true, cutout, false, 'close')
        const face = mode === 'anchor' ? FACE.anchorUp! : FACE[mode]!
        expect(inside({ ...g.take, height: Math.min(g.take.height, 1920 - g.take.top) }, 1080, 1920)).toBe(true)
        expect(inside(g.region, 1080, 1920)).toBe(true)
        // A close anchor under the upper band has no room left above his hair: its region is cut to nothing, and compile
        // refuses a beat that puts devices there (velib/keepout.py), never drawing them over him.
        expect(g.region.height).toBeGreaterThanOrEqual(mode === 'anchor' ? 0 : 190)
        if (mode === 'anchor') expect(g.region.height).toBe(0)
        expect(meets(g.region, face)).toBe(false)
        expect(meets(g.region, REGIONS['9:16'].upper)).toBe(false)
        expect(meets(REGIONS['9:16'].upper, face)).toBe(false)
        const band = REGIONS['9:16'].upper
        expect(band.left).toBeGreaterThanOrEqual(SAFE.left)
        expect(band.left + band.width).toBeLessThanOrEqual(SAFE.left + SAFE.width + 10)
      }
    }
    // A depth caption keeps the spec's band and sets its own lines; the anchor is lowered less, the devices above his hair.
    const anchor = stagingGeometry('anchor', '9:16', 'lower', true, false, false, 'close')
    expect(anchor.take.top).toBe(CLOSE_ANCHOR_TOP)
    expect(CLOSE_ANCHOR_TOP).toBe(430)
    expect(anchor.region).toEqual({ left: 60, top: 280, width: 960, height: 150 })
    expect(anchor.feather).toEqual({ top: 0.14 })
    expect(meets(anchor.region, FACE.anchor!)).toBe(false)
    expect(anchor.props).toBeUndefined()
  })

  it('canvas: him at about 0.57 of the width, bottom centre, his sides feathered; the wide framing is unchanged', () => {
    const g = stagingGeometry('canvas', '9:16', 'upper', true, false, false, 'close')
    expect(g.take).toMatchObject({ left: 230, top: 818, width: 620, height: 1102 })
    expect(g.take.top + g.take.height).toBe(1920)
    expect(Math.abs(g.take.left + g.take.width / 2 - 540)).toBeLessThanOrEqual(1)
    expect(g.feather).toEqual({ left: 0.12, right: 0.12 })
    expect(g.cutout).toBe(true)
    expect(stagingGeometry('canvas', '9:16', 'upper', true)).toEqual(stagingGeometry('canvas', '9:16', 'upper', true, false, false, 'wide'))
    expect(stagingGeometry('canvas', '9:16', 'upper', true, false, false, 'wide').take).toMatchObject({ left: 76, top: 269 })
    // 16:9 has no close framing yet: the wide boxes stand.
    expect(stagingGeometry('canvas', '16:9', 'upper', true, false, true, 'close')).toEqual(stagingGeometry('canvas', '16:9', 'upper', true, false, true))
  })

  it('feathers by a mask gradient on the take box, never a blur', () => {
    expect(featherMask(undefined)).toEqual({})
    const sides = featherMask({ left: 0.12, right: 0.12 })
    expect(sides.maskImage).toBe('linear-gradient(to right, transparent 0%, #000 12%, #000 88%, transparent 100%)')
    expect(sides.WebkitMaskImage).toBe(sides.maskImage)
    expect(sides).not.toHaveProperty('maskComposite')
    const both = featherMask({ left: 0.1, top: 0.2 })
    expect(both.maskComposite).toBe('intersect')
    expect(JSON.stringify(both)).not.toMatch(/blur|filter/)
  })

  it('FormatMaster: a close canvas masks his cut-out; a close anchor masks his wall and draws him whole over it', () => {
    const SHA = 'a'.repeat(64)
    const base = { ...fixture, segments: [{ src: 'take.mp4', trimBeforeFrames: 0, fromFrame: 0, durationFrames: 120 }],
      matte: { src: 'matte.webm', sha256: SHA, takeSha256: SHA } }
    const styleOf = (node: ReactNode) => ((node as ReactElement<{ children: ReactElement<{ style: Record<string, unknown> }> }>)
      .props.children).props.style
    const canvas = EngineRenderPropsSchema.parse({ ...base, layout: { mode: 'canvas', framing: 'close', ground: { kind: 'type-wall' } } })
    const first = ((FormatMaster(canvas) as ReactElement<{ children: ReactNode[] }>).props.children as ReactNode[])[0] as ReactNode[]
    const segment = first[1]
    expect(styleOf(segment)).toMatchObject({ left: 230, top: 818, width: 620, height: 1102 })
    expect(String(styleOf(segment).maskImage)).toContain('linear-gradient(to right')
    const anchor = EngineRenderPropsSchema.parse({ ...base, layout: { mode: 'anchor', framing: 'close' }, captionPlacement: 'upper' })
    const drawn = ((FormatMaster(anchor) as ReactElement<{ children: ReactNode[] }>).props.children as ReactNode[])[0] as ReactNode[]
    const keys = drawn.flatMap((n) => isValidElement(n) ? [String(n.key)] : [])
    expect(keys).toContain('depth-subject')
    const wall = drawn[1]
    expect(styleOf(wall)).toMatchObject({ top: CLOSE_ANCHOR_TOP })
    expect(String(styleOf(wall).maskImage)).toContain('linear-gradient(to bottom')
    const subject = drawn.find((n) => isValidElement(n) && n.key === 'depth-subject') as ReactElement<{ children: ReactNode[] }>
    expect(styleOf((subject.props.children as ReactNode[])[0])).not.toHaveProperty('maskImage')
    expect(EngineLayoutSchema.safeParse({ mode: 'anchor', framing: 'tight' }).success).toBe(false)
  })
})

describe('the close anchor clears the platforms\' bottom band (29 Nov 2026 fix)', () => {
  // His face box on the 28 Nov take inside the lab window, in shares of the take (faces.canon-1128.json): the lowest one
  // (take 175.4 s) and the highest (178.2 s).
  const LOWEST = [0.2518, 0.2231, 0.4076, 0.2869] as const
  const HIGHEST = [0.2968, 0.1945, 0.3972, 0.2757] as const
  /** A take-share y as FormatMaster draws it in a 1080x1920 take box: cover (scale 1), then 1.1 from the box's foot. */
  const drawnY = (top: number, share: number) => top + 1920 - (1920 - share * 1920) * 1.1
  const safeZones = JSON.parse(readFileSync('config/channel-safe-zones.json', 'utf8')) as
    { channels: Record<string, { zones: { name: string; box: number[] }[] }> }
  const bottomBand = safeZones.channels.instagram_reels!.zones.find((z) => z.name.includes('caption'))!.box[1]!

  it('puts his chin above y 1320 under either caption band', () => {
    expect(bottomBand).toBe(1320)
    for (const placement of ['lower', 'upper'] as const) {
      const g = stagingGeometry('anchor', '9:16', placement, true, false, false, 'close')
      expect(drawnY(g.take.top, LOWEST[1] + LOWEST[3])).toBeLessThanOrEqual(bottomBand)
    }
  })

  it('keeps room for the behind line above his eye line, and the devices above his hair', () => {
    const g = stagingGeometry('anchor', '9:16', 'lower', true, false, false, 'close')
    const faceTop = drawnY(g.take.top, HIGHEST[1]), faceH = HIGHEST[3] * 1920 * 1.1
    const eye = faceTop - 0.1 * faceH + 0.40 * faceH * 1.2   // keepout.py: the face box grown 10%, the eye line 0.40 down it
    // config/ve/depth-captions.json: a behind line at least 110 px, line height 0.92, 18 px above the eye line, under y 290
    expect(eye - 18 - 290).toBeGreaterThanOrEqual(110 * 0.92)
    const hair = drawnY(g.take.top, 0.104)
    expect(g.region.top + g.region.height).toBeLessThanOrEqual(hair)
  })

  it('keeps velib/keepout.py in step with these boxes', () => {
    const keepout = readFileSync('scripts/velib/keepout.py', 'utf8')
    const lower = stagingGeometry('anchor', '9:16', 'lower', true, false, false, 'close')
    const upper = stagingGeometry('anchor', '9:16', 'upper', true, false, false, 'close')
    const t = (b: Box) => `(${b.left}, ${b.top}, ${b.width}, ${b.height})`
    expect(keepout).toContain(`('anchor', '9:16'): ((0, ${lower.take.top}, 1080, 1920), ${t(lower.region)}, ${t(lower.region)})`)
    expect(keepout).toContain(`CLOSE_ANCHOR_UP = ((0, ${upper.take.top}, 1080, 1920), ${t(upper.region)}, ${t(upper.region)})`)
    expect(keepout).toContain(`CLOSE_ANCHOR_TOP = ${CLOSE_ANCHOR_TOP}`)
    expect(keepout).toContain(`BOTTOM_BAND_TOP = ${bottomBand}`)
    expect(keepout).toContain(`CLOSE_ANCHOR_FEATHER_TOP = ${lower.feather!.top}`)
  })
})
