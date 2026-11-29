import { key } from '../kit'
import { depthDraws, span, type DepthDesign } from './draw'

/** depth-chip ("THE OUTCOME THAT THEY / *fear* / MOST"): the leading small words as an Archivo capitals kicker in front,
 *  the hero word huge in Fraunces italic behind his head (compile puts it in `behind` when his head crosses it, else in
 *  `hero`, in front), and the last word as a chip: Archivo capitals in ink on the channel colour (tokens.channel), which
 *  compile sets to the series' channel colour on a series day and to mint on an off day (velib/compile.py
 *  channel_token). In the v5 theme the series' channel colour is cream (its day colours are retired), so a v5 series-day
 *  chip is cream. The retired ember and plum accents are never used. */
export const chipDesign: DepthDesign = {
  name: 'depth-chip',
  looks: { kicker: 'kicker', behind: 'serif', hero: 'serif', front: 'anton', tag: 'chip' },
  split: (page) => {
    const n = page.words.length, h = key(page)
    return { kicker: span(0, h), behind: [h], tag: span(h + 1, n) }
  },
}
export const chip = depthDraws(chipDesign)
