import React from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'
import channels from '../../../../../config/channel-safe-zones.json'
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

// Every box any channel a tall cut is filed for draws its own words or buttons in, on the 1080x1920 frame.
const ZONES = channels.shapes.tall.flatMap((id) => channels.channels[id as keyof typeof channels.channels].zones.map((zone) => ({ name: `${id} ${zone.name}`, box: zone.box })))
type Box = { left: number; top: number; width: number; height: number }
const under = (box: Box) => ZONES.filter(({ box: [x, y, w, h] }) => box.left < x! + w! && box.left + box.width > x! && box.top < y! + h! && box.top + box.height > y!).map((zone) => zone.name)
// His face on his own takes: mid frame, high, low, and close to the camera.
const FACES: Record<string, Box> = {
  mid: { left: 290, top: 730, width: 360, height: 330 }, high: { left: 330, top: 330, width: 340, height: 380 },
  low: { left: 330, top: 1000, width: 340, height: 420 }, close: { left: 200, top: 700, width: 620, height: 560 },
}

function fixture(aspect: EngineRenderProps['aspect'], look = true, shows = SHOWS, question = QUESTION, face?: Box): EngineRenderProps {
  const image = { src: 'stacked.svg', pixelWidth: 1040, pixelHeight: 320 }
  return EngineRenderPropsSchema.parse({
    pieceId: 'landing-bill', cutId: 'short', format: 'face-with-proof', aspect, fps: 30, durationFrames: 2000,
    tokens: { ink: 'black', inkDeep: 'black', inkSoft: 'gray', cream: 'white', mint: 'aquamarine', channel: 'coral' },
    series: { label: 'mind.the.gap', day: 'Friday', promise: 'Where the gap is', site: 'makeyourmindup.ai' },
    brand: { mark: image, logo: image, stacked: image },
    audio: { stem: { src: 'stem.wav', trimBeforeFrames: 0 } },
    captions: [{ fromFrame: 0, toFrame: 2000, words: [{ text: 'Why', atFrame: 0 }], swipeIndex: null }],
    beats: [{ id: 'landing', role: 'landing', layout: 'F1', fromFrame: 100, toFrame: 180, uses: [], transitionOut: 'cut', landing: { shows, open_question: question }, ...(face ? { faceKeepOut: face } : {}) }],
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
      if (aspect === '9:16') expect(under(layout.box), name).toEqual([])
      // every line fits the measure by the faces' own advances
      layout.questionLines.forEach((line, i) => expect(textWidth('anton', line, layout.questionSizes[i]!, BILL_LANDING.questionLetterSpacingEm), name).toBeLessThanOrEqual(layout.width))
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
      expect(Math.max(...layout.questionSizes)).toBeLessThanOrEqual(BILL_LANDING.questionSize * BILL_LANDING.lineGrow); expect(Math.min(...layout.questionSizes)).toBeGreaterThanOrEqual(68)
      expect(layout.showsSize).toBeLessThanOrEqual(BILL_LANDING.showsSize); expect(layout.showsSize).toBeGreaterThanOrEqual(44)
      expect(Math.min(...layout.questionSizes)).toBeGreaterThanOrEqual(layout.showsSize * BILL_LANDING.questionOverShows)
    }
    // Anton's capitals are 0.859 of its size: the words are broken for capitals of at most 118 px, then grow to the measure
    expect(BILL_LANDING.questionSize * 0.859).toBeLessThanOrEqual(118)
  })

  it('sets each question line to the measure, as a bill is, unless it is a short line at its largest', () => {
    for (const [shows, question] of CASES.slice(0, 4)) {
      const layout = billLandingLayout(aspect, shows, question)
      layout.questionLines.forEach((line, i) => {
        const filled = textWidth('anton', line, layout.questionSizes[i]!, BILL_LANDING.questionLetterSpacingEm) / layout.width
        const largest = layout.questionSizes[i]! >= Math.min(...layout.questionSizes) * 1.05 || layout.questionSizes[i]! >= 68 * BILL_LANDING.lineGrow - 1
        expect(filled > 0.985 || largest, `${line} fills ${filled.toFixed(2)}`).toBe(true)
      })
    }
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

describe('the tall landing and what stands round it', () => {
  it('keeps its words clear of every channel, with his face anywhere on the frame, and its band clear of his face', () => {
    for (const [where, face] of Object.entries(FACES)) for (const [shows, question] of CASES.slice(0, 3)) {
      const name = `${where}: ${question}`
      const { box, band } = billLandingLayout('9:16', shows, question, face)
      expect(under(box), name).toEqual([])
      expect(box.left, name).toBe(100); expect(box.left + box.width, name).toBe(860)
      const overHead = band.top + band.height <= face.top - 0.2 * face.height + 1e-6
      const underChin = band.top >= face.top + face.height + 80 - 1e-6
      expect(overHead || underChin, name).toBe(true)
    }
  })

  it('stays off his hair, which starts well over his face box, on his real take of 29 November 2026', () => {
    // Read off the rendered cut: the box the compiler wrote on the beat, and the highest row his hair reaches on it.
    const face = { left: 191, top: 668, width: 415, height: 363 }, hair = 623
    for (const [shows, question] of CASES.slice(0, 3)) {
      const { band } = billLandingLayout('9:16', shows, question, face)
      expect(band.top + band.height <= hair - 16 || band.top >= face.top + face.height + 80, question).toBe(true)
    }
  })

  it('fills the measure with the question, and where his head leaves too little height still ends its lines on one edge', () => {
    const face = { left: 191, top: 668, width: 415, height: 363 }
    const widths = (layout: ReturnType<typeof billLandingLayout>) => layout.questionLines.map((line, i) => textWidth('anton', line, layout.questionSizes[i]!, 0))
    // On his real take the band has 297 px: two lines at the whole measure and two of support would need 330.
    const tight = widths(billLandingLayout('9:16', 'Whatever you count, people learn to produce.', 'What would you count instead?', face))
    expect(Math.max(...tight) - Math.min(...tight)).toBeLessThanOrEqual(8)
    expect(Math.min(...tight)).toBeGreaterThanOrEqual(0.82 * 760)
    for (const [shows, question] of [['Whatever you count, people learn to produce.', 'What would you count instead?'], ['Costs fell.', 'Who pays?'], [SHOWS, QUESTION]] as const) {
      for (const width of widths(billLandingLayout('9:16', shows, question))) expect(width, question).toBeGreaterThanOrEqual(0.97 * 760)
    }
  })

  it('on his real take sets the question at the whole measure over his head and the support line under his chin, each larger than together', () => {
    const face = { left: 191, top: 668, width: 415, height: 363 }
    const layout = billLandingLayout('9:16', 'Whatever you count, people learn to produce.', 'What would you count instead?', face)
    for (const [i, line] of layout.questionLines.entries()) expect(textWidth('anton', line, layout.questionSizes[i]!, 0), line).toBeGreaterThanOrEqual(0.97 * 760)
    expect(layout.showsSize).toBeGreaterThanOrEqual(64)
    const { band, box } = layout.apart!
    expect(layout.band.top + layout.band.height).toBeLessThanOrEqual(face.top - 0.2 * face.height + 1e-6)
    expect(band.top).toBeGreaterThanOrEqual(face.top + face.height + 80 - 1e-6)
    expect(under(box)).toEqual([])
    expect(box.top + box.height).toBeLessThanOrEqual(1320 + 1e-6)
    const markup = renderToStaticMarkup(React.createElement(LandingCard, { props: fixture('9:16', true, 'Whatever you count, people learn to produce.', 'What would you count instead?', face), frame: 140 }))
    expect(markup.match(/data-shows=""/g)).toHaveLength(1)
    expect(markup).toContain(`top:${band.top}px`)
    // Where both fit in one band at full size they stay together.
    expect(billLandingLayout('9:16', 'Costs fell.', 'Who pays?', FACES.low).apart).toBeUndefined()
  })

  it('refuses one word too long for the measure, in the support line and in the question', () => {
    const address = 'https://example.org/a-report-with-a-very-long-address-that-never-breaks'
    for (const aspect of ['9:16', '16:9'] as const) expect(() => billLandingLayout(aspect, `Read it at ${address.repeat(aspect === '9:16' ? 1 : 2)}`, QUESTION)).toThrow(/shorten what this shows or the open question/)
    expect(() => billLandingLayout('9:16', SHOWS, `Who reads ${address}?`)).toThrow(/shorten what this shows or the open question/)
  })

  it('stands over his head when his face is mid frame or low, and under his chin when it is high', () => {
    const at = (face: Box) => billLandingLayout('9:16', SHOWS, QUESTION, face).band.top
    expect(at(FACES.mid!)).toBeLessThan(FACES.mid!.top); expect(at(FACES.low!)).toBeLessThan(FACES.low!.top)
    expect(at(FACES.high!)).toBeGreaterThan(FACES.high!.top + FACES.high!.height)
  })

  it('with no face to clear, ends its words on the foot of the box every channel leaves free', () => {
    for (const [shows, question] of CASES) {
      const { box } = billLandingLayout('9:16', shows, question)
      expect(box.top + box.height, question).toBeCloseTo(BILL_LANDING.tallWords.bottom, 5)
    }
    // Everyday words keep the band at the v5 card's height or lower; only long ones climb.
    for (const [shows, question] of CASES.slice(0, 3)) expect(billLandingLayout('9:16', shows, question).band.top, question).toBeGreaterThanOrEqual(930 - 1e-6)
  })

  it('says so in words when the landing is too long to stand clear of his face, and draws nothing smaller', () => {
    expect(() => billLandingLayout('9:16', LONGEST_SHOWS, LONGEST_QUESTION, FACES.close)).toThrow(/clear of his face: shorten what this shows or the open question/)
  })

  it('reads his face from the beat the compiler wrote it on', () => {
    const drawn = (face?: Box) => renderToStaticMarkup(React.createElement(LandingCard, { props: fixture('9:16', true, SHOWS, QUESTION, face), frame: 140 }))
    expect(drawn(FACES.mid)).toContain(`top:${billLandingLayout('9:16', SHOWS, QUESTION, FACES.mid).band.top}px`)
    expect(drawn(FACES.mid)).not.toBe(drawn())
    // The v5 card is where it was, face or no face.
    const plain = (face?: Box) => renderToStaticMarkup(React.createElement(LandingCard, { props: fixture('9:16', false, SHOWS, QUESTION, face), frame: 140 }))
    expect(plain(FACES.mid)).toBe(plain())
  })
})

describe('the words of a landing that are hard to set', () => {
  // How far Anton's own letters reach over its capitals (0.86 em) and under the line, read from the face.
  const OVER = { É: 0.241, Ë: 0.194, Ñ: 0.212, Å: 0.369 }, UNDER = { Ç: 0.309 }
  it('gives an accent room over its line and a cedilla room under it, so no line touches the one above', () => {
    for (const aspect of ['9:16', '16:9'] as const) for (const [letter, over] of Object.entries(OVER)) {
      const layout = billLandingLayout(aspect, SHOWS, `Who in your team pays for the ${letter}cole ${letter}ngst?`)
      layout.questionLines.forEach((line, i) => {
        if (!line.includes(letter)) return
        // The gap the line height leaves is the capital's own; whatever the accent takes beyond it is added over the line.
        const gap = (BILL_LANDING.questionLineHeight - 0.86) * layout.questionSizes[i]!
        expect(layout.questionOver[i]! + gap, `${aspect} ${line}`).toBeGreaterThanOrEqual(over * layout.questionSizes[i]!)
      })
      expect(layout.height).toBeCloseTo(layout.questionSizes.reduce((sum, size, i) => sum + size * BILL_LANDING.questionLineHeight + layout.questionOver[i]!, 0)
        + layout.questionUnder + BILL_LANDING.gap + layout.showsLines.length * layout.showsSize * BILL_LANDING.showsLineHeight, 5)
      expect(renderToStaticMarkup(React.createElement(LandingCard, { props: fixture(aspect, true, SHOWS, `Who pays ${letter}cole?`), frame: 140 }))).toMatch(/padding-top:\d+px/)
    }
    const hung = billLandingLayout('9:16', SHOWS, 'Who pays for this in Fran\u00e7a?')
    expect(hung.questionUnder + BILL_LANDING.gap).toBeGreaterThanOrEqual(UNDER.Ç * hung.questionSizes.at(-1)! * 0.9)
    // Words without one are set exactly as they were.
    const plain = billLandingLayout('9:16', SHOWS, QUESTION)
    expect(plain.questionOver.every((px) => px === 0) && plain.questionUnder === 0).toBe(true)
  })

  it('fills the measure with the question on his real take, seven tenths of it at the least', () => {
    const face = { left: 191, top: 668, width: 415, height: 363 }
    for (const [shows, question] of [...CASES.slice(0, 3), ['Whatever you count, people learn to produce.', 'What would you count instead?'] as [string, string]]) {
      const layout = billLandingLayout('9:16', shows, question, face)
      const widest = Math.max(...layout.questionLines.map((line, i) => textWidth('anton', line, layout.questionSizes[i]!, 0)))
      expect(widest / layout.width, `${question} fills ${(widest / layout.width).toFixed(2)}`).toBeGreaterThanOrEqual(question === 'Who pays?' ? 0.6 : 0.7)
    }
  })
})

describe('the wide landing', () => {
  it('stands under his chin or over his head when there is room, and in the middle when there is none', () => {
    const under = billLandingLayout('16:9', SHOWS, 'Who checks the work?', { left: 800, top: 120, width: 300, height: 380 })
    expect(under.band.top).toBeGreaterThanOrEqual(580)
    const close = billLandingLayout('16:9', SHOWS, QUESTION, { left: 700, top: 100, width: 520, height: 780 })
    expect(close.box.top + close.box.height / 2).toBeCloseTo(540, 5)
    expect(billLandingLayout('16:9', SHOWS, QUESTION).box.top).toBeCloseTo((1080 - billLandingLayout('16:9', SHOWS, QUESTION).height) / 2, 5)
  })
})
