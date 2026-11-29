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
import { isStaging, stagingGeometry } from './staging'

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
