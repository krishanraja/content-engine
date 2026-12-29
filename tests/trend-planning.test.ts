import { expect, test } from 'vitest'
import { planningCounts } from '../apps/control-plane/api/trends/_newsCounts.js'
import { validNews } from '../apps/control-plane/api/trends/_newsCounts.js'
const week = { recent: 4, prior: 6, tagged: 2, tagged_prior: 3, comparable: false, types: { policy: [4, 6] } }
const news = { published: week, seen: week, cutoff: '2026-12-29T12:00:00.000Z', stories: 11, dated: 10, selections: 2, shifts: 0, sequences: 0, pairings: 0 }
test('the fallback exposes counts only and refuses a private reading', () => {
  const block = { status: 'ok', scope: 'counts', reading: { as_of: '2026-12-28', calls: ['secret'], news, domains: [{ domain: 'work_jobs', summary: 'secret' }], movers: [], series: [] } }
  expect(planningCounts(block)?.reading.news).toEqual(news)
  expect(JSON.stringify(planningCounts(block))).not.toContain('secret')
  expect(planningCounts({ ...block, scope: 'full' })).toBeNull()
  expect(validNews({ ...news, claim: 'secret' })).toBe(false)
  expect(validNews({ ...news, published: { ...week, recent: 3 } })).toBe(false)
})
