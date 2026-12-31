import { describe, expect, it } from 'vitest'
import { missingFigures } from '../../apps/control-plane/api/_figures'

// A true figure is the same figure however the publisher writes it. Until 31 December 2026 each of the first group was
// refused, so the daily edition lost true stories.
describe('a figure the publisher writes another way', () => {
  const same: Array<[string, string]> = [
    ['It will invest €5bn.', 'It said it would invest 5 billion euros.'],
    ['It will invest $24m in the plant.', 'It would invest 24 million dollars in the plant.'],
    ['It paid £1.2 million for the studio.', 'It paid 1.2 million pounds for the studio.'],
    ['The firm will hire 40 people.', 'The firm will hire forty people.'],
    ['The firm will hire 45 people.', 'The firm will hire forty-five people.'],
    ['The lab released 3 models.', 'The lab released three models.'],
    ['Sales fell 7%.', 'Sales fell seven percent.'],
    ['Prices will rise by 5% to 8%.', 'Prices will rise by 5-8%.'],
    ['Prices will rise by 5% to 8%.', 'Prices will rise by 5 to 8 per cent.'],
    ['It has 45,000 users.', 'It has 45k users.'],
    ['It cut 12,000 jobs.', 'It cut 12 thousand jobs.'],
    ['It has 1.5 million customers.', 'It has 1,500,000 customers.'],
    ['It raised $1.5 billion.', 'It raised $1,500 million.'],
    ['It raised $3 million.', 'It raised three million dollars.'],
  ]
  for (const [line, source] of same) it(`${line} from ${source}`, () => expect(missingFigures(line, [source])).toEqual([]))
})

describe('a different figure is still refused', () => {
  const other: Array<[string, string]> = [
    ['It raised $42 million.', 'It raised 24 million dollars.'],
    ['It raised €5bn.', 'It raised 5 billion dollars.'],
    ['It raised $5bn.', 'It raised 5 million dollars.'],
    ['It raised $24 million.', 'It raised 24 million Canadian dollars.'],
    ['It paid £2 million.', 'It shipped 2 million pounds of beef.'],
    ['It has 1.5 million customers.', 'It has 1,500 customers.'],
    ['It has 1.5 million customers.', 'It has 15,000,000 customers.'],
    ['It opened 2 offices.', 'It opened two hundred offices.'],
    ['It opened 2 offices.', 'It lost two thirds of its offices.'],
    ['It opened 20 offices.', 'It opened its twenty-first office.'],
    ['It opened 5 offices.', 'It opened one hundred and five offices.'],
    ['It opened 5 offices.', 'It opened forty-five offices.'],
    ['It opened 1 office.', 'It is one of the oldest firms.'],
    ['Prices rose 5%.', 'Prices rose in 5 of 8% of shops.'],
    ['Staff cut 10%.', 'The deal runs from 2025-26 and covers 10 sites.'],
    ['It will cut 300 jobs.', 'It will open 300 shops. It had already cut 900 jobs.'],
    ['It will cut 40 jobs.', 'It will open forty shops. It had already cut ninety jobs.'],
  ]
  for (const [line, source] of other) it(`${line} from ${source}`, () => expect(missingFigures(line, [source])).not.toEqual([]))
})
