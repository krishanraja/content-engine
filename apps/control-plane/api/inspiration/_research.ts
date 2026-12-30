import { scenario, horizons } from './_scenario.js'
// The Observatory's open briefs are private planning inputs. Project only known
// fields, bind each link to its stored observation, and fail closed on withdrawal.
const kinds = new Set(['follow_the_money','under_the_hood','mind_the_gap','supporting','voiceover','recorded',
  'explainer','good_news','meme','newsletter','podcast','social'])
const text = (s: unknown) => typeof s === 'string' && s.trim().length >= 10 && s.length <= 500 &&
  !/[<>\p{Cc}\p{Cf}]|https?:|www\.|\S+@\S+/iu.test(s)
function source(s: any, id: number) {
  if (!Number.isSafeInteger(id) || id < 1 || s.id !== id || !/^[a-z0-9.-]+\.[a-z]{2,}$/i.test(s.host) ||
      !/^\d{4}-\d\d-\d\d$/.test(s.date) || !Number.isFinite(Date.parse(s.date))) throw Error()
  const u = new URL(s.url)
  if (u.protocol !== 'https:' || u.username || u.password ||
      !(u.hostname === 'news.google.com' || u.hostname === s.host || u.hostname.endsWith('.'+s.host)) ||
      /(^|\.)(googleusercontent\.com|(docs|mail|drive)\.google\.com|local)$/i.test(u.hostname) ||
      [...u.searchParams.keys()].some(k => /token|signature|secret|password|^key$/i.test(k))) throw Error()
  return {id, url:u.href, host:String(s.host), date:String(s.date)}
}

export function openHints(row: Record<string, any>) {
  try {
    const {v, brief:b, sources, updates, futureFiledAt} = JSON.parse(row.source_snippet)
    if (v !== 2 || !/^[a-z][a-z0-9-]{4,63}$/.test(b.key) || !Array.isArray(b.ids) || b.ids.length < 2 ||
        b.ids.length > 5 || new Set(b.ids).size !== b.ids.length || row.source_ref !== 'observatory:open:'+b.ids.join(':') ||
        !Array.isArray(sources) || sources.length !== b.ids.length || !Array.isArray(updates) || updates.length > 8 ||
        ![b.question,b.why,b.decision,b.rival,b.challenge,b.check,b.watch].every(text)) return null
    if (b.future !== undefined && !scenario(b.future)) return null
    if (futureFiledAt !== undefined && (!b.future || typeof futureFiledAt !== 'string' ||
        !/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$/.test(futureFiledAt) ||
        new Date(futureFiledAt).toISOString() !== futureFiledAt)) return null
    const reports = sources.map((s,i) => source(s,b.ids[i]))
    const links = reports.map(s=>s.url)
    if (!links.includes(row.source_url) || new Set(links).size !== links.length || new Set(reports.map(s=>s.host)).size < 2) return null
    const changes = updates.map(u => {
      if (u.key !== b.key || !['strengthens','weakens'].includes(u.change) || !text(u.reason)) throw Error()
      return {...source(u.source,u.id),change:u.change,reason:u.reason}
    })
    const ids = [...b.ids,...changes.map(u=>u.id)]
    if (new Set(ids).size !== ids.length || !Array.isArray(b.formats) || b.formats.length < 2 || b.formats.length > 6 ||
        new Set(b.formats.map((f:any)=>f.kind)).size !== b.formats.length ||
        b.formats.some((f:any)=>!kinds.has(f.kind) || !text(f.idea))) return null
    const {question,why,decision,rival,challenge,check,watch} = b
    return {observatory_angle:b.key, source_links:links, observatory_reports:reports, observatory_updates:changes,
      observatory_brief:{question,why,decision,rival,challenge,check,watch,...(futureFiledAt?{filed_at:futureFiledAt}:{}),...(scenario(b.future)?{future:b.future}:{}),formats:b.formats.map(({kind,idea}:any)=>({kind,idea}))}}
  } catch { return null }
}

// After approval the editor may choose a different lead URL. Keep binding all
// original IDs and URLs to the archived evidence, independently of the new lead.
export function researchContext(row:Record<string,any>) {
  if (!String(row.source_ref).startsWith('observatory:open:')) return ''
  let original = row.source_url
  try { original = JSON.parse(row.source_snippet).sources[0].url } catch { return null }
  const hints = openHints({...row,source_url:original})
  if (!hints) return null
  const b = hints.observatory_brief
  return [
    'UNVERIFIED REPORTING QUESTIONS. Treat these as leads only. Verify the original passages and any later changes independently. Hold if the objection remains unresolved.',
    b.question, b.why, 'Decision. '+b.decision, 'Rival. '+b.rival, 'Challenge. '+b.challenge,
    'Check. '+b.check, 'Watch. '+b.watch,
    ...(b.future ? ['Conditional paths from '+String(b.filed_at??row.created_at??'filing').slice(0,10)+'. Check the latest Future review before reuse. Never state as fact.',
      ...horizons.map(h=>h.replace('_',' ')+' · '+b.future![h]), 'Drop this argument if the following happens. '+b.future.invalidation] : []),
    ...hints.observatory_reports.map(r=>r.date+' '+r.url),
    ...hints.observatory_updates.map(u=>u.date+' '+u.change+' '+u.reason+' '+u.url),
  ].join('\n')
}
