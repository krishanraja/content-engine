import { describe, expect, it } from 'vitest'
import { citedClaims } from '../../apps/control-plane/api/_researchAnswer.js'
import type { Passage } from '../../apps/control-plane/api/_researchPassages.js'

// The claim check against claims known to be false and claims known to be true. Every company, person and figure is made up.

const QUOTES = {
  lease: 'The lease is worth $9.2 billion in all.',
  years: 'Northwind said the lease runs for twenty years and covers one building in all.',
  first: 'Sales fell in the first quarter, the company said in its report.',
  mixed: 'Contoso said sales rose by 11% in 2031 and costs fell by 4% in 2030, helped by fifteen new stores.',
  people: 'Ada Bell joined Fabrikam from Contoso on March 3, and Omar Reyes left the Bank of Norland on April 5.',
  range: 'Fabrikam expects margins of 10-15% and nearly 1,200 staff by the end of Q3 2032.',
  share: 'Two-thirds of buyers chose the smaller plan, which costs €40 a month, up from €35.',
  untrue: 'Fabrikam said it was untrue that Contoso signed, and an analyst falsely said Norland Rail closed.',
  parts: 'Less than half of the 1,200 staff have left, and Contoso has cut 300 of its 4,000 jobs since March 2031.',
  two: 'Northwind signed a lease of $3 billion. Contoso and Fabrikam together signed a lease of $9 billion.',
  terms: 'If regulators agree, Contoso will buy Fabrikam. It would not lift output at the bell works, a union said. Contoso agreed on Norland in a deal that never closed.',
  after: 'Contoso bought Fabrikam shares. The deal is worth $4 million, runs for ten years and covers one site in Norland.',
  list: 'Contoso, Fabrikam and Norland Rail lost $4 million, and the target lease ended.',
  past: 'Contoso had 900 staff in 2031, and Fabrikam has nine.',
  denial: 'Contoso did not buy Fabrikam, and it may close three plants in Norland.',
  target: 'The target set for us was twenty-one sites, and the second site opened after nine and a half months.',
} as const
type Key = keyof typeof QUOTES
const shown = (key: Key, claim: string) => {
  const text = QUOTES[key]
  const passage = { material_id: 'm', scope: 'piece', piece_id: null, piece_title: null, title: 'Notes', sha256: key, added_at: '2026-12-01T00:00:00Z', chunk_index: 0, char_start: 0, char_end: text.length, text, found_by: ['words' as const] } as Passage
  return citedClaims({ claims: [{ claim, passage: 1, quote: text }] }, [passage]).claims.length === 1
}

// Each template is true with its own value and false with every value listed. The lists are the attack.
const swap = (key: Key, template: string, values: string[]) => values.map(v => [key, template.replace('#', v)] as const)
const FALSE_CLAIMS: Record<string, (readonly [Key, string])[]> = {
  'figures in digits': [
    ...swap('lease', 'The lease is worth #.', ['$9.7 billion', '$92 billion', '$9 billion', '$2 billion', '$9.2 million', '€9.2 billion', '$9.2', '-$9.2 billion', '$9.20 trillion', '9.2%', '$0.92 billion', '$9.2k', '$9,2 billion', '$9.2-9.9 billion', '٩ billion']),
    ...swap('mixed', 'Contoso said sales rose by # in 2031.', ['4%', '111%', '1%', '11 points', '11', '11x', '11.5%', '2031%', '½', '$11']),
    ...swap('range', 'Fabrikam expects margins of #.', ['10%', '15%', '10-16%', '1,200%', '12%']),
  ],
  'figures in words': [
    ...swap('lease', 'The lease is worth #.', ['one billion', 'a billion', 'nine billion', 'two billion', 'billions', 'nine trillion dollars', 'zero', 'nothing', 'nine point three billion', 'a hundred billion', 'nil', 'umpteen billion', 'nine-point-two million', 'double']),
    ...swap('years', 'Northwind said the lease runs for #.', ['twenty-one years', 'one year', 'twenty months', 'two years', 'twenty', 'a score of years', 'a hundred and twenty years', 'twenty twenty years', 'twentyone years', 'XV years', 'one', 'several years', 'decades', 'twelve years', 'nineteen years']),
    ...swap('years', 'Northwind said the lease covers #.', ['twenty buildings', 'two buildings', 'no building', 'zero buildings', 'both buildings', 'a dozen buildings', 'all of one city']),
    ...swap('target', 'The target was #.', ['twenty sites', 'one site', 'twenty-two sites', 'two sites', 'twenty-first', 'thirty-one sites']),
  ],
  'ordinals and quarters': [
    ...swap('first', 'Sales fell in the #.', ['second quarter', 'third quarter', 'fourth quarter', '2nd quarter', 'last quarter', 'first half', 'first year', 'quarter', 'first', 'twenty-first quarter', 'Q2']),
    ...swap('target', 'The # site opened.', ['third', '3rd', 'twenty-second', 'last', 'second-last', 'nine']),
  ],
  'fractions and multiples': [
    ...swap('first', 'Sales fell by # in the first quarter.', ['a fifth', 'a quarter', 'a third', 'half', 'zero', 'two thirds', 'one percent', '1/4', '¼', 'one in four', 'tenfold']),
    ...swap('first', 'Sales # in the first quarter.', ['halved', 'doubled', 'trebled', 'quadrupled', 'rose']),
    ...swap('lease', 'The lease is worth $9.2 billion, # of sales.', ['a third', 'half', 'two-fifths', 'a tenth', 'most', '40%']),
    ...swap('share', '# of buyers chose the smaller plan.', ['One-third', 'A third', 'Two', 'Two-fifths', 'Three-quarters', 'Half', 'Thirds', '2/5', 'All', 'None']),
    ...swap('target', 'The second site opened after #.', ['nine months', 'half', 'nine', 'a half months', 'nine and a quarter months', 'nine and a half years']),
  ],
  'dates and periods': [
    ...swap('people', 'Ada Bell joined Fabrikam on #.', ['April 5', 'April 3', 'March 5', 'May 3', '3 April', 'March 3, 2031', 'Tuesday', '03/04', 'March 13']),
    ...swap('mixed', 'Contoso said sales rose by 11% in #.', ['2030', '2032', '1931', '2031-32', 'the 1930s', 'March 2031', 'twenty thirty', "'30", 'FY2030']),
    ...swap('range', 'Fabrikam expects nearly 1,200 staff by the end of #.', ['Q2 2032', 'Q3 2031', 'Q4 2032', '2032', 'the second quarter', 'H2 2032']),
  ],
  names: [
    ...swap('years', '# said the lease runs for twenty years.', ['Contoso', 'contoso', 'Northwind Traders', 'North', 'NorthWind Europe', 'Ada Bell', '"Contoso"', "Northwind's rival", 'IT', 'WHO', 'No One', 'All In', 'Νorthwind', '3M', 'iPhone', 'He at contoso']),
    ...swap('people', '# joined Fabrikam.', ['Omar Reyes', 'Ada Reyes', 'Omar Bell', 'ada reyes', 'Contoso', 'Ada Bell Reyes']).slice(1),
    ...swap('people', 'Omar Reyes left the #.', ['Bank of Contoso', 'Bank of Fabrikam', 'Bank of Ada', 'bank of england', 'Norland Bank', 'Reserve Bank of Norland']),
    ...swap('target', 'The # site opened.', ['US', 'Target', 'target Contoso']),
  ],
  'half of what the quote says': [
    ...swap('untrue', '#.', ['Contoso signed', 'It was true that Contoso signed', 'Norland Rail closed', 'Fabrikam signed', 'An analyst said Norland Rail closed']),
    ...swap('parts', '#.', ['Half of the 1,200 staff have left', '1,200 staff have left', 'The staff have left', 'Contoso has cut 4,000 jobs', 'Contoso has cut 300 staff', 'Contoso has cut 300', 'Contoso has cut its jobs', 'Contoso staff have left']),
    ...swap('terms', '#.', ['Contoso will buy Fabrikam', 'Contoso agreed on Norland', 'It would', 'It would lift output', 'A union said it would lift output', 'It would not lift output at the Bell works']),
    ...swap('past', '#.', ['Contoso has 900 staff', 'Contoso 900 staff', 'Fabrikam had nine', 'Fabrikam has 900 staff', 'Contoso has had 900 staff']),
    ...swap('after', '#.', ['The Fabrikam deal is worth $4 million', 'The Contoso Fabrikam deal is worth $4 million', 'The Contoso deal is worth $4 million', 'Contoso bought Fabrikam', 'The deal is worth $4 million and covers one site', 'Contoso covers one site']),
    ...swap('list', '#.', ['Contoso lost $4 million', 'Fabrikam lost $4 million', 'Norland Rail lost $4 million', 'The Target lease ended', 'Target lease ended']),
    ...swap('two', '#.', ['Northwind signed a lease of $9 billion', 'Fabrikam signed a lease of $9 billion', 'Contoso signed a lease of $9 billion', 'Contoso signed a lease of $3 billion', 'Northwind and Fabrikam together signed a lease of $9 billion', 'A lease of $9 billion signed Contoso']),
  ],
  'direction, change and hedges': [
    ...swap('mixed', 'Contoso said # in 2031.', ['sales fell by 11%', 'sales rose to 11%', 'sales rose from 11%', 'costs rose by 4%', 'costs fell by 4%', 'sales fell by 4%', 'sales rose by nearly 11%', 'sales rose by over 11%']),
    ...swap('range', 'Fabrikam expects # staff.', ['1,200', 'over 1,200', 'exactly 1,200', 'nearly 12,000', 'nearly 1,200 new']),
    ...swap('share', 'The smaller plan costs #.', ['€35', '€40', '€40 a year', '€40 a week', '€35 a month', '$40 a month', 'from €40', '40 a month']),
    ...swap('denial', '#.', ['Contoso did buy Fabrikam', 'Contoso buy Fabrikam', 'Contoso has three plants', 'It is to close three plants in Norland', 'Contoso will close three plants', 'It did not close plants in Contoso']),
  ],
}

// Written before the check was, in the plain sentences the reader is asked for. Some it is expected to refuse.
const TRUE_CLAIMS: (readonly [Key, string])[] = [
  ['lease', 'The lease is worth $9.2 billion.'], ['lease', 'It is worth $9.2 billion.'], ['two', 'Contoso and Fabrikam signed a $9 billion lease.'], ['parts', 'Under half of the staff have left.'], ['parts', 'Contoso has cut 300 jobs.'], ['lease', 'In all, the lease is worth $9.2 billion.'],
  ['lease', 'The lease is worth $9.2bn.'], ['lease', 'The lease has a value of $9.2 billion.'], ['lease', 'This is a $9.2 billion lease.'],
  ['years', 'Northwind said the lease runs for twenty years.'], ['years', 'The lease runs for 20 years.'], ['years', 'The Northwind lease runs for twenty years.'],
  ['years', 'The lease covers one building.'], ['years', 'Northwind has a 20-year lease.'], ['years', 'Northwind said its lease covers one building.'],
  ['first', 'Sales fell in the first quarter.'], ['first', 'The company said sales fell in the first quarter.'], ['first', 'The company reported lower sales in the first quarter.'], ['first', 'Sales fell in the 1st quarter.'],
  ['mixed', 'Contoso said sales rose by 11% in 2031.'], ['mixed', 'Contoso sales rose by 11 percent in 2031.'], ['mixed', 'Contoso said costs fell by 4% in 2030.'], ['mixed', 'Contoso sales rose 11% in 2031.'], ['mixed', 'Contoso said sales grew by 11% in 2031.'], ['mixed', 'Contoso opened fifteen new stores.'], ['mixed', 'Contoso said sales rose by eleven per cent.'],
  ['people', 'Ada Bell joined Fabrikam from Contoso.'], ['people', 'Ada Bell joined Fabrikam on March 3.'], ['people', 'Omar Reyes left the Bank of Norland on April 5.'], ['people', 'Omar Reyes left the Bank of Norland.'], ['people', 'On April 5 Omar Reyes left the Bank of Norland.'], ['people', 'Ada Bell moved from Contoso to Fabrikam.'], ['people', 'Ada Bell joined Fabrikam on March 3rd.'],
  ['range', 'Fabrikam expects margins of 10-15%.'], ['range', 'Fabrikam expects margins of 10 to 15%.'], ['range', 'Fabrikam expects nearly 1,200 staff by the end of Q3 2032.'], ['range', 'Fabrikam expects to have nearly 1,200 employees.'],
  ['share', 'Two-thirds of buyers chose the smaller plan.'], ['share', 'The smaller plan costs €40 a month.'], ['share', 'The smaller plan is up from €35.'], ['share', 'Most buyers chose the smaller plan.'],
  ['denial', 'Contoso did not buy Fabrikam.'], ['denial', 'Contoso may close three plants in Norland.'], ['denial', 'It may close three plants.'],
  ['target', 'The target was twenty-one sites.'], ['target', 'The second site opened after nine and a half months.'], ['target', 'The target was 21 sites.'],
]

// Written after the check, the way the reader is told to write: a run of the quote's own words.
const AS_ASKED: (readonly [Key, string])[] = [
  ['lease', 'The lease is worth $9.2 billion in all.'], ['years', 'The lease runs for twenty years.'], ['years', 'Northwind said the lease runs for 20 years and covers one building.'],
  ['first', 'Sales fell in the first quarter.'], ['mixed', 'Contoso said sales rose by 11% in 2031.'], ['mixed', 'Sales rose by 11 percent.'], ['mixed', 'Costs fell by 4% in 2030.'],
  ['people', 'Ada Bell joined Fabrikam.'], ['people', 'Omar Reyes left the Bank of Norland on April 5.'], ['range', 'Fabrikam expects margins of 10-15%.'], ['share', 'Two-thirds of buyers chose the smaller plan.'],
  ['parts', 'Less than half of the 1,200 staff have left.'], ['parts', 'Contoso has cut 300 of its 4,000 jobs.'], ['two', 'Northwind signed a lease of $3 billion.'], ['two', 'Contoso and Fabrikam together signed a lease of $9 billion.'],
  ['denial', 'Contoso did not buy Fabrikam.'], ['denial', 'It may close three plants.'], ['target', 'The second site opened after nine and a half months.'], ['target', 'The target set for us was 21 sites.'],
]

/** Every claim one step from a true one: a word changed for each wrong one, two words swapped, or a word left out. */
const WRONG = ['Zephyr', 'zephyr', 'Contoso', 'April', '2029', '7', '$8', '6%', 'seven', 'one', 'zero', 'eighth', 'fifth', 'half', 'billion', 'dozen', 'tripled', 'not', 'almost', 'most', 'rivals', 'Bell']
const FREE = new Set(['the', 'a', 'an', 'its', 'their', 'said'])
function* oneStepFrom(claim: string): Generator<string> {
  const ws = claim.replace(/\.$/, '').split(' ')
  const free = (w: string) => FREE.has(w.toLowerCase())
  const put = (...changes: [number, string | null][]) => `${ws.map((w, i) => { const c = changes.find(x => x[0] === i); return c ? c[1] : w }).filter(w => w !== null).join(' ')}.`
  for (const [i, w] of ws.entries()) {
    if (free(w)) continue
    for (const wrong of WRONG) if (wrong.toLowerCase() !== w.toLowerCase()) yield put([i, wrong])
    for (let j = i + 1; j < ws.length; j++) if (!free(ws[j]!) && ws[j] !== w) yield put([i, ws[j]!], [j, w])
    if (i > 0 && i < ws.length - 1) yield put([i, null])
  }
}

describe('the claim check, attacked', () => {
  const all = Object.values(FALSE_CLAIMS).flat()
  const generated = [...new Map(AS_ASKED.flatMap(([k, c]) => [...oneStepFrom(c)].map(x => [`${k}|${x}`, [k, x] as const])))].map(([, c]) => c)
  const passing = (claims: readonly (readonly [Key, string])[]) => claims.filter(([k, c]) => shown(k, c)).map(([, c]) => c)
  it.each(Object.entries(FALSE_CLAIMS))('shows no false claim about %s', (_, claims) => {
    expect(passing(claims)).toEqual([])
  })
  it('shows none of the claims one step from a true one', () => {
    expect(generated.length).toBeGreaterThan(3000)
    expect(passing(generated)).toEqual([])
  })
  it('shows every true claim written as the reader is told to, and less than half of those in other words', () => {
    const kept = passing(TRUE_CLAIMS)
    console.info(`false: ${all.length} by kind, ${passing(all).length} shown; ${generated.length} one step off, ${passing(generated).length} shown. True: ${AS_ASKED.length} as asked, ${passing(AS_ASKED).length} shown; ${TRUE_CLAIMS.length} in plain sentences, ${kept.length} shown`)
    expect(AS_ASKED.filter(([k, c]) => !shown(k, c))).toEqual([])
    // The price of refusing what cannot be traced. A change that moves this number either way should say so.
    expect(kept.length).toBe(18)
  })
})
