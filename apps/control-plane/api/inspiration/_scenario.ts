import { BUCKET_IDS, SECTOR_IDS } from '../_curationMix.js'
// Private research contract. A scenario is a conditional argument, never a probability.
export const horizons = ['month','quarter','year','three_years'] as const
export type Horizon = typeof horizons[number]
export type Scenario = Record<Horizon,string> & {
  bucket:string
  sectors:string[]
  impact:'direct'|'indirect'|'watch'
  invalidation:string
}
export function scenario(value:unknown):value is Scenario {
  const f = value as Scenario
  const prose = (x:unknown) => typeof x==='string' && x.trim().length>=18 && x.length<=300 &&
    !/[<>\p{Cc}\p{Cf}\d%]|https?:|www\.|\S+@\S+|javascript:|ignore (all |previous )?instructions|\b(will|certainly|inevitable|guaranteed)\b/iu.test(x)
  return !!f && Object.keys(f).length===8 && BUCKET_IDS.includes(f.bucket) &&
    Array.isArray(f.sectors) && f.sectors.length>=1 && f.sectors.length<=4 &&
    new Set(f.sectors).size===f.sectors.length && f.sectors.every(s=>SECTOR_IDS.includes(s)) &&
    ['direct','indirect','watch'].includes(f.impact) && prose(f.invalidation) &&
    horizons.every(h=>prose(f[h]) && /\b(could|might|may)\b/i.test(f[h])) &&
    new Set([...horizons.map(h=>f[h]),f.invalidation].map(s=>s.toLowerCase().replace(/\W/g,''))).size===5
}
