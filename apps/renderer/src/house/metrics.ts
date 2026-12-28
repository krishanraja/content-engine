/** Advance widths of the house faces, in thousandths of an em, read from the
 *  brand kit's own font files (the same files the approved mock used) with
 *  fontTools. Variable faces were instanced at the axes the house style uses.
 *  They let the Studio size a headline and measure a card before it renders,
 *  so the same text always gets the same layout. Kerning is left out, which
 *  errs on the wide side. */

const CHARACTERS = ' !"#$%&\'()*+,-./0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_`abcdefghijklmnopqrstuvwxyz{|}~‘’“”–…£€·×'

const TABLES = {
  // Anton 400.
  anton: [234, 229, 429, 546, 462, 1057, 520, 214, 291, 291, 452, 355, 236, 311, 229, 405, 494, 331, 494, 494, 494, 494, 494, 494, 494, 494, 242, 245, 321, 311, 321, 492, 864, 485, 479, 474, 493, 412, 399, 485, 499, 227, 466, 472, 397, 746, 498, 486, 472, 494, 477, 461, 396, 474, 469, 712, 484, 446, 410, 318, 405, 318, 474, 365, 317, 483, 501, 491, 498, 488, 280, 504, 505, 243, 263, 491, 248, 758, 499, 497, 501, 498, 347, 475, 305, 499, 461, 696, 459, 461, 386, 340, 216, 340, 493, 235, 232, 464, 463, 311, 708, 474, 525, 234, 347],
  // Fraunces italic 400 at optical size 52 (its size on a carousel cover).
  fraunces: [192, 306, 324, 622, 554, 692, 654, 158, 351, 348, 601, 528, 226, 358, 220, 436, 641, 422, 574, 525, 552, 542, 582, 498, 550, 582, 274, 283, 494, 532, 494, 462, 844, 620, 646, 633, 730, 614, 586, 688, 767, 366, 355, 693, 545, 830, 682, 748, 640, 748, 668, 560, 569, 682, 603, 928, 633, 570, 592, 361, 416, 361, 422, 432, 215, 528, 530, 438, 536, 462, 302, 498, 550, 299, 284, 532, 294, 816, 564, 506, 524, 512, 444, 416, 348, 562, 536, 784, 556, 486, 474, 384, 297, 382, 589, 196, 188, 383, 373, 498, 744, 595, 662, 258, 481],
  // Archivo 700 at width 100 (the landing card and the question).
  archivo700: [196, 301, 456, 600, 556, 973, 764, 253, 364, 364, 407, 641, 307, 333, 307, 300, 595, 596, 596, 596, 597, 595, 596, 596, 596, 595, 335, 335, 641, 641, 641, 613, 1001, 724, 722, 733, 739, 683, 622, 802, 754, 301, 603, 725, 591, 872, 754, 793, 681, 793, 730, 679, 641, 748, 694, 964, 706, 699, 653, 350, 300, 350, 641, 518, 228, 580, 608, 573, 608, 584, 325, 607, 602, 267, 264, 570, 267, 891, 602, 613, 608, 608, 380, 556, 342, 601, 547, 798, 572, 547, 519, 393, 253, 393, 641, 280, 280, 488, 488, 500, 973, 599, 599, 333, 641],
  // Archivo 600 at width 100 (a card's body).
  archivo600: [200, 292, 444, 583, 541, 966, 729, 246, 357, 357, 407, 636, 300, 333, 300, 298, 575, 576, 576, 576, 577, 575, 576, 576, 576, 575, 336, 336, 636, 636, 636, 613, 998, 709, 706, 721, 728, 672, 609, 794, 732, 282, 585, 695, 570, 844, 732, 782, 670, 782, 717, 667, 619, 724, 671, 954, 686, 677, 634, 339, 298, 339, 636, 507, 209, 556, 592, 547, 592, 561, 307, 591, 584, 252, 250, 543, 252, 861, 584, 598, 592, 592, 362, 541, 314, 583, 529, 758, 546, 529, 509, 394, 245, 394, 636, 280, 280, 482, 482, 500, 965, 580, 580, 333, 636],
  // Archivo 900 at width 112 (heavy: the captions).
  archivoHeavy: [233, 361, 545, 714, 676, 1080, 973, 300, 389, 389, 419, 703, 356, 373, 356, 307, 736, 698, 735, 737, 740, 737, 738, 709, 744, 738, 351, 356, 703, 703, 703, 674, 1120, 862, 851, 855, 852, 788, 734, 919, 917, 381, 714, 907, 724, 1071, 917, 917, 791, 917, 857, 799, 796, 908, 855, 1110, 866, 868, 796, 389, 307, 389, 703, 615, 325, 735, 728, 735, 728, 736, 455, 729, 725, 331, 328, 718, 331, 1096, 725, 736, 728, 728, 478, 676, 492, 725, 678, 1051, 746, 678, 618, 389, 287, 389, 703, 300, 300, 556, 556, 560, 1068, 730, 740, 374, 703],
  // Outfit 400 (the caption face, Ruling, Krish, 2026-12-01).
  outfit400: [208, 261, 400, 640, 588, 660, 659, 237, 303, 302, 490, 542, 275, 461, 290, 390, 656, 347, 541, 538, 598, 541, 564, 525, 550, 564, 271, 269, 542, 542, 542, 505, 750, 696, 623, 688, 740, 590, 566, 773, 706, 258, 495, 666, 552, 839, 710, 794, 606, 817, 630, 555, 625, 683, 688, 981, 691, 665, 583, 338, 390, 338, 453, 505, 281, 582, 582, 489, 582, 536, 399, 579, 548, 224, 230, 498, 222, 855, 548, 566, 582, 583, 419, 427, 368, 516, 511, 750, 504, 514, 447, 323, 278, 323, 542, 248, 249, 432, 433, 549, 750, 619, 725, 130, 542],
  // Outfit 900 (the caption face, Ruling, Krish, 2026-12-01).
  outfit900: [180, 309, 486, 683, 622, 711, 712, 258, 320, 320, 488, 579, 290, 463, 309, 367, 676, 401, 587, 578, 618, 575, 584, 532, 576, 584, 309, 291, 579, 579, 579, 492, 775, 755, 659, 695, 768, 639, 614, 797, 748, 318, 569, 737, 572, 874, 758, 818, 652, 818, 675, 609, 659, 714, 730, 1022, 732, 701, 626, 356, 367, 356, 481, 529, 353, 610, 610, 505, 610, 561, 468, 592, 593, 288, 303, 580, 290, 885, 593, 588, 610, 610, 462, 485, 420, 561, 563, 815, 563, 549, 510, 357, 317, 357, 579, 271, 270, 518, 517, 583, 909, 637, 707, 217, 579],
  // Epunda Slab 480 (the News Bill look's text face at its body weight; Ruling, Krish, 2026-12-25). Read from
  // assets/fonts/makeyourmindup/EpundaSlab-Variable.ttf with fontTools, instanced at this weight, as every table here is.
  epunda480: [259, 153, 300, 645, 501, 908, 639, 162, 283, 301, 500, 600, 177, 382, 153, 345, 542, 464, 476, 488, 528, 516, 505, 477, 457, 495, 153, 213, 600, 600, 600, 436, 691, 624, 579, 533, 640, 546, 522, 569, 687, 311, 476, 608, 490, 815, 689, 649, 550, 649, 589, 511, 509, 639, 580, 857, 574, 535, 541, 263, 337, 263, 410, 484, 313, 510, 505, 457, 519, 482, 321, 492, 535, 263, 238, 521, 242, 772, 549, 485, 529, 516, 374, 441, 322, 553, 476, 704, 478, 470, 482, 323, 400, 329, 600, 179, 179, 355, 355, 484, 601, 620, 599, 325, 600],
  // Epunda Slab 560 (the News Bill quiet caption and cover dek).
  epunda560: [263, 168, 313, 665, 507, 912, 642, 167, 292, 310, 500, 600, 192, 385, 168, 356, 549, 481, 486, 496, 536, 520, 510, 486, 466, 502, 168, 218, 600, 600, 600, 444, 695, 631, 584, 540, 645, 549, 527, 578, 688, 319, 481, 615, 495, 822, 691, 656, 555, 656, 593, 518, 515, 646, 589, 865, 583, 547, 544, 267, 345, 267, 410, 487, 314, 517, 510, 462, 528, 486, 329, 497, 547, 278, 251, 529, 259, 791, 560, 492, 538, 519, 387, 441, 330, 561, 484, 709, 478, 475, 481, 328, 400, 337, 600, 195, 195, 387, 387, 487, 637, 625, 607, 358, 600],
  // Epunda Slab 850 (the News Bill emphasis: weight, never a slant or a colour).
  epunda850: [278, 221, 362, 738, 528, 927, 651, 187, 326, 342, 500, 600, 246, 394, 221, 394, 573, 542, 524, 522, 565, 532, 527, 518, 501, 526, 221, 237, 600, 600, 600, 473, 707, 656, 605, 564, 662, 558, 547, 610, 693, 347, 498, 636, 512, 846, 699, 680, 572, 680, 608, 542, 538, 670, 624, 895, 617, 591, 553, 282, 374, 282, 410, 496, 319, 541, 527, 482, 560, 498, 355, 517, 588, 331, 297, 555, 320, 858, 598, 516, 570, 528, 433, 441, 360, 590, 513, 729, 478, 495, 476, 348, 400, 366, 599, 251, 251, 501, 501, 496, 768, 644, 633, 479, 600],
} as const

export type HouseFace = keyof typeof TABLES | 'mono'

const INDEX = new Map([...CHARACTERS].map((character, index) => [character, index]))

function advance(face: HouseFace, character: string): number {
  // IBM Plex Mono is monospaced at 600 units.
  if (face === 'mono') return 600
  const index = INDEX.get(character)
  return index === undefined ? 600 : TABLES[face][index]!
}

/** The width in pixels of a run of text, with CSS letter-spacing in ems
 *  (which the browser adds after every character, the last one included). */
export function textWidth(face: HouseFace, text: string, sizePx: number, letterSpacingEm = 0): number {
  let units = 0
  for (const character of text) units += advance(face, character) + letterSpacingEm * 1000
  return units * sizePx / 1000
}

/** Greedy word wrap, as a browser breaks at spaces. `extraEm` widens given
 *  words (the swipe's padding). Returns the lines. */
export function wrapWords(face: HouseFace, text: string, sizePx: number, maxWidthPx: number, letterSpacingEm = 0, extraEm: ReadonlyMap<number, number> = new Map()): string[][] {
  const words = text.trim().split(/\s+/).filter(Boolean)
  const space = textWidth(face, ' ', sizePx, letterSpacingEm)
  const lines: string[][] = []
  let line: string[] = []
  let width = 0
  words.forEach((word, index) => {
    const wordWidth = textWidth(face, word, sizePx, letterSpacingEm) + (extraEm.get(index) ?? 0) * sizePx
    const next = line.length ? width + space + wordWidth : wordWidth
    if (line.length && next > maxWidthPx) {
      lines.push(line)
      line = [word]
      width = wordWidth
    } else {
      line.push(word)
      width = next
    }
  })
  if (line.length) lines.push(line)
  return lines
}

/** The same words in the same number of lines as wrapWords, broken where the lines come out most even, so a line never
 *  ends up holding one stray word. Used by the News Bill look; v5 breaks as it always did. */
export function balanceWords(face: HouseFace, text: string, sizePx: number, maxWidthPx: number, letterSpacingEm = 0): string[][] {
  const greedy = wrapWords(face, text, sizePx, maxWidthPx, letterSpacingEm)
  const words = greedy.flat(), n = words.length, space = textWidth(face, ' ', sizePx, letterSpacingEm)
  if (greedy.length < 2) return greedy
  const ends = [0]
  for (const word of words) ends.push(ends.at(-1)! + textWidth(face, word, sizePx, letterSpacingEm) + space)
  const slack = (from: number, to: number) => maxWidthPx - (ends[to]! - ends[from]! - space)
  // best[k][i]: the least sum of squared slack over the first i words set in k lines.
  let best: { cost: number; cuts: number[] }[] = Array.from({ length: n + 1 }, (_, i) => ({ cost: i ? Infinity : 0, cuts: [] }))
  for (let k = 1; k <= greedy.length; k++) {
    best = Array.from({ length: n + 1 }, (_, i) => {
      let found = { cost: Infinity, cuts: [] as number[] }
      for (let from = k - 1; from < i; from++) {
        const left = slack(from, i)
        if (left < 0 || best[from]!.cost === Infinity) continue
        const cost = best[from]!.cost + left * left
        if (cost < found.cost) found = { cost, cuts: [...best[from]!.cuts, i] }
      }
      return found
    })
  }
  const cuts = best[n]!.cuts
  return cuts.length ? cuts.map((to, i) => words.slice(i ? cuts[i - 1] : 0, to)) : greedy
}

/** The words with printer's quotes and apostrophes, as the News Bill sets them. No other character changes. */
export function typeset(text: string): string {
  return text.replace(/(^|[\s([])"/g, '$1\u201c').replace(/"/g, '\u201d')
    .replace(/(^|[\s([\u201c])'(?!\d\ds?\b)/g, '$1\u2018').replace(/'/g, '\u2019')
}

export function widestLine(face: HouseFace, lines: string[][], sizePx: number, letterSpacingEm = 0): number {
  return Math.max(0, ...lines.map((line) => textWidth(face, line.join(' '), sizePx, letterSpacingEm)))
}

/** The largest display size, in whole pixels and no larger than the mock's,
 *  at which an Anton headline (uppercase, line height 0.88) fits the box. */
export function fitDisplaySize(text: string, options: { maxSizePx: number; minSizePx: number; maxWidthPx: number; maxHeightPx: number; lineHeight?: number; letterSpacingEm?: number; swipeWordIndex?: number }): { sizePx: number; lines: number } {
  const upper = text.toUpperCase()
  const lineHeight = options.lineHeight ?? 0.88
  const letterSpacing = options.letterSpacingEm ?? 0.005
  const extra = new Map(options.swipeWordIndex === undefined ? [] : [[options.swipeWordIndex, 0.2]])
  for (let size = options.maxSizePx; size > options.minSizePx; size -= 2) {
    const lines = wrapWords('anton', upper, size, options.maxWidthPx, letterSpacing, extra)
    const fits = lines.length * size * lineHeight <= options.maxHeightPx && widestLine('anton', lines, size, letterSpacing) <= options.maxWidthPx
    if (fits) return { sizePx: size, lines: lines.length }
  }
  return { sizePx: options.minSizePx, lines: wrapWords('anton', upper, options.minSizePx, options.maxWidthPx, letterSpacing, extra).length }
}
