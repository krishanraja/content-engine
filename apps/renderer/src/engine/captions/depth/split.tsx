import { depthDraws, span, type DepthDesign } from './draw'

/** depth-split ("FIX YOUR / VERTICAL"): the first half of the page in big Anton capitals at head height, behind him, and
 *  the rest in Anton lower down, over his chest or under his chin, in front of him. */
export const splitDesign: DepthDesign = {
  name: 'depth-split',
  looks: { behind: 'anton', front: 'anton' },
  split: (page) => {
    const n = page.words.length, half = Math.ceil(n / 2)
    return { behind: span(0, half), front: span(half, n) }
  },
}
export const split = depthDraws(splitDesign)
