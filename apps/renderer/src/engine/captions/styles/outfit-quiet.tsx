import { CAPTION_FONT } from '../../../house/geometry'
import { textWidth } from '../../../house/metrics'
import type { EngineRenderProps } from '../../props'
import { band, clean, hero, livePage, outCubic, scale, since, type Page } from '../kit'
import { root, type Draw } from '../draw'

/** outfit-quiet, the talking-head caption in his caption face (Ruling, Krish, 2026-12-01: captions in Outfit; the Skool x
 *  Jack Roberts reference he liked on 1 Dec: "I quite like them for a lot of reasons"). Small and quiet: two or three words
 *  a page (compile pages it so, velib/compile.py CAPTION_MAX_WORDS), lower case as said (an acronym and "I" keep their
 *  capitals), centred in the caption band under his chin, no box, no bar and no smudge behind it.
 *
 *  One family: the line is Outfit Regular and the page's one key word (its emphasis, else its hero) is Outfit Black,
 *  slanted 10 degrees (Outfit has no italic), so the emphasis is weight and slant, never a second face or a colour.
 *
 *  Its colour follows the ground under it (page.tone, measured by compile from his take's pixels behind the band,
 *  velib/caption_tone.py): ink on his pale wall with a soft cream glow round the letters, cream on a dark or busy ground with
 *  a soft ink one. Mint is never the colour a word is read in. Words appear whole on the frame they are said (a small
 *  rise, no fade), and a page hard-cuts to the next, as the reference's do: no exit fade. */

export const OUTFIT_SIZE = 70
export const OUTFIT_SLANT_DEG = -10
const GAP = 0.26

/** A word as it is set: lower case, except an acronym ("AI") and "I" ("I'm"), which keep their capitals. */
export function quietCase(text: string): string {
  const word = clean(text)
  if (/^[A-Z0-9]{2,}[a-z']*$/.test(word.replace(/[^A-Za-z0-9']/g, '')) || /^I($|')/.test(word)) return word
  return word.toLowerCase()
}

/** The page's one key word: its emphasis (the spec's captions.emphasis, a choice someone made), else its hero
 *  (captions/kit.ts hero), else none. */
export function quietKey(page: Page): number {
  if (page.swipeIndex !== null && page.swipeIndex !== undefined) return page.swipeIndex
  return hero(page)
}

/** The glow round the letters: tight to the glyphs and soft beyond, so the ring of pixels next to every letter reads
 *  against it at 4.5:1 or more even where his hand or a busy patch passes behind (1 Dec 2026, measured on the lab frames:
 *  a looser glow left "for" at 1.9:1 over his hand). Never a box, a bar or a blur of the picture. */
export const QUIET_GLOW = {
  ink: '0 0 2px #F4EFE4, 0 0 3px #F4EFE4, 0 0 4px #F4EFE4, 0 0 5px #F4EFE4, 0 0 7px rgba(244,239,228,.95), 0 0 10px rgba(244,239,228,.75), 0 0 18px rgba(244,239,228,.5), 0 0 30px rgba(244,239,228,.3)',
  cream: '0 0 2px #0C1512, 0 0 3px #0C1512, 0 0 4px #0C1512, 0 0 5px #0C1512, 0 0 7px rgba(12,21,18,.95), 0 0 10px rgba(12,21,18,.75), 0 0 18px rgba(12,21,18,.5), 0 2px 30px rgba(12,21,18,.35)',
} as const

/** The ink and the glow round the letters for a page's tone. */
export function quietInk(tokens: EngineRenderProps['tokens'], tone: Page['tone']): { color: string; textShadow: string } {
  return tone === 'ink'
    ? { color: tokens.ink, textShadow: QUIET_GLOW.ink }
    : { color: tokens.cream, textShadow: QUIET_GLOW.cream }
}

/** The size a page is set at: OUTFIT_SIZE, smaller only when its words would not fit two lines of the band. */
export function quietSize(words: string[], key: number, width: number, aspect: EngineRenderProps['aspect']): number {
  let size = OUTFIT_SIZE * scale(aspect)
  const line = (s: number) => words.reduce((sum, w, i) => sum + textWidth(i === key ? 'outfit900' : 'outfit400', w, s), 0) + s * GAP * (words.length - 1)
  while (size > 40 && line(size) > width * 1.9) size *= 0.95
  return Math.round(size)
}

/** On the seam (band's caption between panel and face) the words sit in the top of the seam box, on the ink panel above
 *  the seam, never straddling the hairline (config/ve/caption-tone.json seam_height_share, which compile measures). */
export const QUIET_SEAM_SHARE = 0.55
export function quietBox(props: Pick<EngineRenderProps, 'aspect' | 'captionPlacement'>) {
  const box = band(props)
  return props.captionPlacement === 'seam' ? { ...box, height: Math.round(box.height * QUIET_SEAM_SHARE) } : box
}

export const outfitQuiet: Draw = (props, frame) => {
  const live = livePage(props, frame); if (!live) return null
  const { page } = live, box = quietBox(props), kw = quietKey(page)
  const words = page.words.map((w) => quietCase(w.text))
  const size = quietSize(words, kw, box.width, props.aspect)
  const ink = quietInk(props.tokens, page.tone)
  return root('outfit-quiet', box, (
    <div style={{ position: 'absolute', inset: 0, display: 'flex', flexWrap: 'wrap', justifyContent: 'center', alignContent: 'center',
      columnGap: size * GAP, rowGap: size * 0.04 }}>
      {page.words.map((w, i) => {
        const key = i === kw
        const t = since(frame, w.atFrame, props.fps) / 0.18
        const shown = frame >= w.atFrame - 1
        return <span key={i} data-quiet-key={key || undefined} style={{ display: 'inline-block', fontFamily: CAPTION_FONT, fontSize: size,
          lineHeight: 1.08, fontWeight: key ? 900 : 400, letterSpacing: key ? '-0.01em' : '0', ...ink,
          visibility: shown ? 'visible' : 'hidden', opacity: shown ? 1 : 0,
          transform: `translateY(${((1 - outCubic(t)) * size * 0.14).toFixed(2)}px)${key ? ` skewX(${OUTFIT_SLANT_DEG}deg)` : ''}` }}>{words[i]}</span>
      })}
    </div>))
}

export const QUIET_THEMES = ['outfit-quiet'] as const
/** Themes that pick their own colour from the ground: no halo is laid over them (BrandFrame TAKE_HALO), since a dark halo
 *  round ink letters on his pale wall would smudge them. */
export const selfLit = (theme: string | undefined) => (QUIET_THEMES as readonly string[]).includes(theme ?? '')
