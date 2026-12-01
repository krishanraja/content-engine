import { depthDraws, span, type DepthDesign } from './draw'

/** depth-split ("FIX YOUR / VERTICAL"): the first half of the page big, behind him or in the clear space above his head,
 *  and the rest lower down, over his chest or under his chin, in front of him. Rebuilt in his caption face, one family
 *  (Ruling, Krish, 2026-12-01: captions in Outfit): Outfit Black lower case behind, Outfit Regular in front with the key
 *  word Black and slanted; the key word and any number are never behind him (velib/depth_captions.py split). */
export const splitDesign: DepthDesign = {
  name: 'depth-split',
  looks: { behind: 'outfitBlack', front: 'outfit' },
  split: (page) => {
    const n = page.words.length, half = Math.ceil(n / 2)
    return { behind: span(0, half), front: span(half, n) }
  },
}
export const split = depthDraws(splitDesign)
