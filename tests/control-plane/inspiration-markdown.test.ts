import { researchContext } from '../../apps/control-plane/api/inspiration/_research.js'
import { newWords } from '../../apps/control-plane/api/board/_ideaRecord.js'
import { describe, expect, it, vi } from 'vitest'
import { dropHints, dropKind, parseDrop, seedInput } from '../../apps/control-plane/api/inspiration/_markdown.js'
import { buildSources } from '../../apps/control-plane/api/_weekSources.js'
import { contentEngineAttention } from '../../apps/control-plane/lib/contentEngineSchedule.js'

const db = vi.hoisted(() => ({ from: vi.fn(), rpc: vi.fn() }))
const download = vi.hoisted(() => vi.fn())
vi.mock('../../apps/control-plane/api/_supabase.js', () => ({ supabase: db }))
vi.mock('../../apps/control-plane/api/_google.js', () => ({ driveDownloadFile: download }))
const { processDrops } = await import('../../apps/control-plane/api/inspiration/_drops.js')
const now = new Date('2026-12-29T16:00:00Z')
const name = '2026-12-29 Weekly MYMU inspiration (2 items).md'
const file = { id: 'private', name, mimeType: 'application/octet-stream', modifiedTime: now.toISOString() }
const one = (n: number) => [
  '## ' + n + '. A music service tests a new listener control',
  '- **Primary source:** Announcement, 21 Dec 2026; summary: https://example.org/' + n + ' ; https://press.test/' + n,
  '- **Why it fits:** Users can choose.',
  '- **Mix bucket:** practical',
  '- **Suggested series:** under.the.hood',
  '- **Novelty:** not in content_ideas (60 days)',
].join('\n')
const body = ['# Weekly MYMU inspiration: 29 Dec 2026 (2 items)', 'Mix spread', '---', one(1), one(2),
  '---', 'Reserve (not in the 2): https://reserve.example.org/story', 'Prepared by MYMU'].join('\n')
const pitch = 'Content seed: Where the shopper stops.md'
const seed = '# Content seed: Where the shopper stops\n**Source:** A research desk\n## The finding\nShop A\n## Editorial constraints\nDo not name shops before review.\n## Suggested fit\n- Mix bucket: economics / trends\n- Series: under.the.hood or follow.the.money'

describe('MYMU uses the existing ideas pool', () => {
  it('reads the two sources, never the reserve, checks counts and accepts long digests', () => {
    const all = parseDrop(name, body.replace('Mix spread', 'x'.repeat(9000)))
    expect(all).toHaveLength(2)
    expect(all[1]).toMatchObject({ series: ['under_the_hood'], buckets: ['practical'], published: '2026-12-21',
      links: ['https://example.org/2', 'https://press.test/2'] })
    expect(JSON.stringify(all)).not.toContain('reserve.')
    expect(() => parseDrop(name, body.replace(one(2), ''))).toThrow('story_count_mismatch')
    expect(() => parseDrop(name, body.replace('Primary source:', 'Unknown:'))).toThrow('invalid_story_1')
    expect(dropKind({ ...file, name: 'partner_target.md' })).toBeNull()
  })

  it('both seed layouts keep the restriction even without a URL, and suggestions do not override a series', () => {
    for (const content of [seed, seed.replace('**Source:**', 'Source:').replace('The finding', 'The angle').split('## Suggested fit')[0]]) {
      const parsed = parseDrop(pitch, content)[0]
      const p = seedInput(parsed, 'private', 'drive-scan-mymu-test')
      expect(p.source_url).toMatch(/^content-seed:/)
      const pool = buildSources({ weekStart: '2027-01-04', series: ['under_the_hood'], tasteRows: [], rows: [{
        ...p, id: 'id', source_snippet: p.source_excerpt, meta: { source_label: p.source_label }, created_at: now.toISOString(),
        state: 'seeded', source_type: 'inspiration_sweep',
      }] })
      expect(pool.unassigned[0]).toMatchObject({ inspiration_origin: 'content_seed', editorial_constraints: 'Do not name shops before review.', source_kind: 'inspo' })
      expect(JSON.stringify(pool)).not.toContain('Shop A')
      if (content === seed) expect(parsed.series).toEqual(['under_the_hood', 'follow_the_money'])
    }
    expect(() => parseDrop(pitch, seed.split('## Editorial')[0])).toThrow()
  })

  it('recovers after a partial write, does not reinsert, and records one multi-story receipt', async () => {
    const files = [file, { ...file, name: 'outreach.md' }]
    const ledger: any[] = []
    const ideas: any[] = []
    const artifacts: any[] = []
    download.mockResolvedValue(new TextEncoder().encode(body))
    db.from.mockImplementation((table) => {
      const q = { select: () => q, not: () => q, gte: () => q, order: () => q, eq: () => q,
        in: () => ({ data: ledger }), range: () => ({ data: ideas }), maybeSingle: () => ({ data: artifacts[0] }),
        upsert(r: any) { (table === 'inspiration_drive_files' ? ledger : artifacts).push(r); return {} } }
      return q
    })
    let fail = true
    db.rpc.mockImplementation((rpc, { p }) => {
      expect(rpc).toBe('upsert_inspiration_seed')
      if (ideas.length === 1 && fail) return { error: { code: 'FAIL' } }
      const row = { ...p, id: 'id' + ideas.length }
      ideas.push(row)
      return { data: { action: 'inserted', id: row.id } }
    })
    expect(await processDrops(files, now, false)).toMatchObject([{ status: 'pending', items: 2, existing: 0 }])
    expect(ideas).toHaveLength(0)
    expect(await processDrops(files, now, true)).toMatchObject([{ status: 'failed' }])
    expect(ledger).toHaveLength(0)
    fail = false
    expect(await processDrops(files, now, true)).toMatchObject([{ status: 'settled', inserted: 1, existing: 1 }])
    expect(artifacts[0].analysis.idea_ids).toHaveLength(2)
    expect(artifacts[0].analysis.observatory[0]).toEqual({ kind: 'weekly', title: 'A music service tests a new listener control',
      observed_on: '2026-12-29', published_at: '2026-12-21', url: 'https://example.org/1' })
    expect(ledger).toHaveLength(1)
    await processDrops(files, now, true)
    expect(ideas).toHaveLength(2)
    expect(await processDrops(files, now, false)).toMatchObject([{ status: 'settled', items: 2, existing: 2, pointers: 2 }])
    ideas[0].source_url = 'https://press.test/1?utm_source=test'
    expect(await processDrops([{ ...file, id: 'copy' }], now, true)).toMatchObject([{ inserted: 0, existing: 2 }])
  })

  it('a quiet scan is a heartbeat for three hours only', () => {
    const row = { job: 'inspiration_scan', status: 'skipped' as const, reason: 'nothing_new_to_read', finished_at: now.toISOString() }
    expect(contentEngineAttention([row], now).attention).toEqual([])
    expect(contentEngineAttention([row], new Date(now.getTime() + 4 * 3600000)).attention[0].line).toContain('4 hours')
  })
})

it('keeps both original reports in comparison order and holds a broken reference', () => {
  const a = {id: 1, url: 'https://one.example/report'}
  const b = {id: 2, url: 'https://two.example/findings'}
  const row = {source_type:'inspiration_sweep', meta:{source_label:'AI Observatory'}, source_ref:'observatory:code:1:2',
    source_url:b.url, source_snippet:JSON.stringify([b, a])}
  expect(dropHints(row)).toEqual({inspiration_origin:'observatory', observatory_angle:'code', source_links:[a.url,b.url], verify_primary:true})
  for (const source_snippet of ['broken', JSON.stringify([b,b]), JSON.stringify([b,{...a,url:'javascript:alert()'}])]) {
    expect(dropHints({...row,source_snippet})).toMatchObject({source_links:[]})
  }
})

it('binds three reports, preserves the rival and removes an overturned idea from both planning paths',()=>{
  const sources = [1,2,3].map(id=>({id,host:id+'.example',url:'https://'+id+'.example/story',date:'2026-12-26'}))
  const brief = {key:'review-time',ids:[1,2,3],question:'Where is the review time?',why:'The queue could shift.',decision:'Pay for independent review.',
    rival:'The cases may differ.',challenge:'Check the original sample.',check:'Match cases by severity.',watch:'Look for new roles.',
    formats:[{kind:'recorded',idea:'Talk to a reviewer.'},{kind:'explainer',idea:'Draw the queue.'}]}
  const row = {source_type:'inspiration_sweep',meta:{source_label:'AI Observatory'},source_ref:'observatory:open:1:2:3',
    source_url:sources[0]!.url,source_snippet:JSON.stringify({v:2,sources,brief,updates:[]}),state:'seeded',created_at:'2026-12-28',id:'one'}
  const edited=newWords(row,{story:'Headline: Edited after review. Hook: x'},'2026-12-29')
  expect(edited?.source_snippet).toBe(row.source_snippet)
  expect(researchContext({...row,...edited})).toContain(brief.challenge)
  const read = ()=>buildSources({weekStart:'2027-01-04',series:[],rows:[row],tasteRows:[]})
  expect(read().unassigned[0]).toMatchObject({observatory_brief:{formats:brief.formats,rival:brief.rival},source_links:sources.map(s=>s.url)})
  for (const change of ['weakens','overturns','invalid']) {
    const source = {id:4,date:'2026-12-29',host:'a.example',url:'https://a.example/post'}
    row.source_snippet=JSON.stringify({v:2,sources,brief,updates:[{key:brief.key,id:4,change,source,reason:'Later data challenges this.'}]})
    expect(read().unassigned).toHaveLength(change==='weakens'?1:0)
    if(change==='weakens') expect(researchContext(row)).toContain('Later data challenges this.')
    else expect(researchContext(row)).toBeNull()
  }
  const future={bucket:'practical',sectors:['music'],impact:'direct',month:'Teams may log time per review.',
    quarter:'Labels could pay for verification.',year:'Auditors might offer fixed fees.',
    three_years:'Buyers could demand independent audits.',invalidation:'Matched cases show no difference in time.'}
  row.source_snippet=JSON.stringify({v:2,sources,brief:{...brief,future},updates:[]})
  expect(researchContext(row)).toContain(future.three_years)
  expect(read().unassigned[0]).toMatchObject({observatory_brief:{future}})
  const futureFiledAt='2026-12-26T12:00:00.000Z'
  row.source_snippet=JSON.stringify({v:2,sources,brief:{...brief,future},updates:[],futureFiledAt})
  expect(read().unassigned[0]).toMatchObject({observatory_brief:{filed_at:futureFiledAt}})
  expect(researchContext(row)).toContain('Conditional paths from 2026-12-26.')
  row.source_snippet=JSON.stringify({v:2,sources,brief:{...brief,future},updates:[],futureFiledAt:'bad'})
  expect(researchContext(row)).toBeNull()
  future.year='Costs will certainly fall.'
  row.source_snippet=JSON.stringify({v:2,sources,brief:{...brief,future},updates:[]})
  expect(researchContext(row)).toBeNull()
  row.source_snippet='missing'
  expect(read().skipped.held_research).toBe(1)
})
