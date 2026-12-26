import React from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import { textWidth } from '../../house/metrics'
import { EngineRenderPropsSchema, type EngineRenderProps } from '../props'
import { BILL_LANDING, ENDING_SAFE, LANDING_KICKER, LandingCard, billLandingLayout, landingCardLayout } from './LandingCard'

/** The landing in the News Bill look (Ruling, Krish, 2026-12-25: "The rest you can upgrade", approved from the picture
 *  caption-card-landing): a flat band of the series colour, the open question as an Anton bill, what this shows under
 *  it in Epunda Slab. Opt-in (props.look): a cut that does not ask keeps the v5 card, which ending.test.ts holds. */

const SHOWS = 'Teams now spend less on tools and more on checking the work.'
const QUESTION = 'Who in your team checks the work today?'
// The longest words the spec contract allows (packages/contracts/src/production-spec.ts VeLandingSchema: 300 and 200).
const LONGEST_SHOWS = 'Teams now spend less on tools and more on checking the work before it reaches their customers, and the checking is the new cost, which nobody budgeted for, nobody measures, and nobody owns, so it lands on whoever happens to be nearest when the work goes out of the door on a Friday afternoon.'.padEnd(300, '.').slice(0, 300)
const LONGEST_QUESTION = 'Who in your team checks the work today, who would notice if nobody did, and what would you count instead if the number you count now can be gamed by the very people it is meant to measure this year?'.padEnd(200, '?').slice(0, 200)
const CASES: [string, string][] = [
  [SHOWS, QUESTION], ['Costs fell.', 'Who pays?'], ['Spotify counts a play after 30 seconds.', 'What would tell us why a songwriter cut a verse?'],
  ['Teams now spend less on tools and more on checking the work before it reaches their customers, and the checking is the new cost.', 'Who in your team checks the work today, and who would notice if nobody did?'],
  [LONGEST_SHOWS, LONGEST_QUESTION],
]

function fixture(aspect: EngineRenderProps['aspect'], look = true, shows = SHOWS, question = QUESTION): EngineRenderProps {
  const image = { src: 'stacked.svg', pixelWidth: 1040, pixelHeight: 320 }
  return EngineRenderPropsSchema.parse({
    pieceId: 'landing-bill', cutId: 'short', format: 'face-with-proof', aspect, fps: 30, durationFrames: 2000,
    tokens: { ink: 'black', inkDeep: 'black', inkSoft: 'gray', cream: 'white', mint: 'aquamarine', channel: 'coral' },
    series: { label: 'mind.the.gap', day: 'Friday', promise: 'Where the gap is', site: 'makeyourmindup.ai' },
    brand: { mark: image, logo: image, stacked: image },
    audio: { stem: { src: 'stem.wav', trimBeforeFrames: 0 } },
    captions: [{ fromFrame: 0, toFrame: 2000, words: [{ text: 'Why', atFrame: 0 }], swipeIndex: null }],
    beats: [{ id: 'landing', role: 'landing', layout: 'F1', fromFrame: 100, toFrame: 180, uses: [], transitionOut: 'cut', landing: { shows, open_question: question } }],
    objects: [], events: [], ...(look ? { look: 'news-bill' } : {}),
  })
}

describe.each(['9:16', '16:9'] as const)('%s landing in the News Bill look', (aspect) => {
  const [width, height] = aspect === '9:16' ? [1080, 1920] : [1920, 1080]
  const safe = ENDING_SAFE[aspect]

  it('keeps every word inside the safe area, whatever the length the contract allows, and its arrival too', () => {
    for (const [shows, question] of CASES) {
      const layout = billLandingLayout(aspect, shows, question)
      const name = `${shows.length}/${question.length}`
      expect(layout.box.left, name).toBeGreaterThanOrEqual(safe.leftPx)
      expect(layout.box.left + layout.box.width, name).toBeLessThanOrEqual(width - safe.rightPx)
      expect(layout.box.top - 60, name).toBeGreaterThanOrEqual(safe.topPx)
      expect(layout.box.top + layout.box.height, name).toBeLessThanOrEqual(height - safe.bottomPx + 1e-6)
      // every line fits the measure by the faces' own advances
      for (const line of layout.questionLines) expect(textWidth('anton', line, layout.questionSize, BILL_LANDING.questionLetterSpacingEm), name).toBeLessThanOrEqual(layout.width)
      for (const line of layout.showsLines) expect(textWidth('epunda480', line, layout.showsSize, BILL_LANDING.showsLetterSpacingEm), name).toBeLessThanOrEqual(layout.width)
    }
  })

  it('is a band across the whole frame that holds the words with room over and under them', () => {
    const layout = billLandingLayout(aspect, SHOWS, QUESTION)
    expect([layout.band.left, layout.band.width]).toEqual([0, width])
    expect(layout.band.top).toBe(layout.box.top - BILL_LANDING.paddingTop)
    expect(layout.band.top + layout.band.height).toBe(layout.box.top + layout.box.height + BILL_LANDING.paddingBottom)
    expect(layout.band.top).toBeGreaterThanOrEqual(0); expect(layout.band.top + layout.band.height).toBeLessThanOrEqual(height)
  })

  it('never changes a word: the question and what this shows are the cut own, line for line', () => {
    for (const [shows, question] of CASES) {
      const layout = billLandingLayout(aspect, shows, question)
      expect(layout.questionLines.join(' ')).toBe(question.toUpperCase().trim().split(/\s+/).join(' '))
      expect(layout.showsLines.join(' ')).toBe(shows.trim().split(/\s+/).join(' '))
    }
  })

  it('leaves no stray word alone on the last line, and sets the printer apostrophe', () => {
    const layout = billLandingLayout(aspect, 'Spotify counts a play after 30 seconds.', "What wouldn't you count?")
    for (const lines of [layout.questionLines, layout.showsLines]) if (lines.length > 1) expect(lines.at(-1)!.split(' ').length).toBeGreaterThan(1)
    const markup = renderToStaticMarkup(React.createElement(LandingCard, { props: fixture(aspect, true, SHOWS, "What wouldn't you count?"), frame: 140 }))
    expect(markup).toContain('WOULDN\u2019T')
  })

  it('sets the question larger than the support line by half again at least, both within their sizes', () => {
    for (const [shows, question] of CASES) {
      const layout = billLandingLayout(aspect, shows, question)
      expect(layout.questionSize).toBeLessThanOrEqual(BILL_LANDING.questionSize); expect(layout.questionSize).toBeGreaterThanOrEqual(68)
      expect(layout.showsSize).toBeLessThanOrEqual(BILL_LANDING.showsSize); expect(layout.showsSize).toBeGreaterThanOrEqual(44)
      expect(layout.questionSize).toBeGreaterThanOrEqual(layout.showsSize * BILL_LANDING.questionOverShows)
    }
    // Anton's capitals are 0.859 of its size: at most 118 px tall
    expect(BILL_LANDING.questionSize * 0.859).toBeLessThanOrEqual(118)
  })

  it('draws the band in the series colour with ink words, the question in Anton and the rest in Epunda Slab, and nothing else', () => {
    const props = fixture(aspect)
    const markup = renderToStaticMarkup(React.createElement(LandingCard, { props, frame: 140 }))
    expect(markup).toContain('data-look="news-bill"')
    expect(markup).toMatch(/background:coral/); expect(markup).toMatch(/color:black/)
    expect(markup).toContain('MYMU Anton'); expect(markup).toContain('MYMU Epunda Slab')
    expect(markup).not.toMatch(/Fraunces|Archivo|Plex Mono|DM Mono|Outfit/)
    expect(markup).not.toContain(LANDING_KICKER)
    expect(markup.replace(/box-sizing:border-box/g, '')).not.toMatch(/italic|box-shadow|border|gradient|letter-spacing:0\.1/)
    // the capitals are the type's, never typed: a screen reader and QC read the cut's own words
    expect(markup).toContain('text-transform:uppercase')
    for (const line of billLandingLayout(aspect, SHOWS, QUESTION).showsLines) expect(markup).toContain(line)
    expect(markup.replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ')).toContain(QUESTION.toUpperCase())
    // No verdict, odds, meter or date on the landing (Ruling, Krish, 2026-11-24).
    expect(markup).not.toMatch(/our call|the call|% sure|how sure|\bdue\b|\d{4}-\d{2}-\d{2}|predict|odds/i)
  })

  it('arrives as the v5 card does and is the v5 card when the cut does not ask for the look', () => {
    const props = fixture(aspect)
    expect(React.createElement(LandingCard, { props, frame: 99 })).toBeTruthy()
    expect(renderToStaticMarkup(React.createElement(LandingCard, { props, frame: 99 }))).toBe('')
    expect(renderToStaticMarkup(React.createElement(LandingCard, { props, frame: 100 }))).toMatch(/opacity:0/)
    expect(renderToStaticMarkup(React.createElement(LandingCard, { props, frame: 112 }))).toMatch(/translateY\(0px\)/)
    const plain = renderToStaticMarkup(React.createElement(LandingCard, { props: fixture(aspect, false), frame: 140 }))
    expect(plain).toContain(LANDING_KICKER); expect(plain).not.toContain('data-look')
    expect(plain).toContain(`left:${landingCardLayout(aspect, SHOWS, QUESTION).left}px`)
  })
})

describe('the tall landing band', () => {
  it('starts no higher than the v5 card while the words fit under it, and ends its words at the safe foot', () => {
    for (const [shows, question] of CASES.slice(0, 4)) {
      const layout = billLandingLayout('9:16', shows, question)
      expect(layout.band.top, question).toBeGreaterThanOrEqual(930 - 1e-6)
      expect(layout.box.top + layout.box.height).toBeCloseTo(1500, 5)
      expect(layout.box.left).toBe(100); expect(layout.box.width).toBe(800)
    }
    // only the contract's longest words climb above it, and they still clear the safe top
    expect(billLandingLayout('9:16', LONGEST_SHOWS, LONGEST_QUESTION).band.top).toBeLessThan(930)
  })
})
