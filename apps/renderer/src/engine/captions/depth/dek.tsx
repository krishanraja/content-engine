import { depthDraws, span, type DepthDesign } from './draw'

/** depth-dek ("VERTICAL *framing*"): every word but the last in Anton capitals behind him, and the last word as the
 *  hero in Fraunces italic (the brand dek), in front of him and lower. */
export const dekDesign: DepthDesign = {
  name: 'depth-dek',
  looks: { behind: 'anton', front: 'anton', hero: 'serif' },
  split: (page) => {
    const n = page.words.length
    return n < 2 ? { hero: [0] } : { behind: span(0, n - 1), hero: [n - 1] }
  },
}
export const dek = depthDraws(dekDesign)
