import { readFileSync, readdirSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'

// The taste ledger's allowed-source list is one check constraint, recreated whole by each migration that widens it, so
// a source left out of a later file would refuse rows the taste engine already writes (krishanraja/taste-engine).

const DIR = join(__dirname, '..', 'supabase', 'migrations')
const lists = readdirSync(DIR).filter(f => f.endsWith('.sql')).sort().flatMap(file => {
  const sql = readFileSync(join(DIR, file), 'utf8').replace(/--[^\n]*/g, '')
  const m = /add constraint taste_evidence_source_check check \(source in \(([\s\S]*?)\)\)/.exec(sql)
  return m ? [{ file, sources: [...m[1]!.matchAll(/'([a-z_]+)'/g)].map(x => x[1]!) }] : []
})

describe('the taste ledger\'s allowed sources', () => {
  it('only ever widen: each file keeps every source the one before it allowed', () => {
    expect(lists.length).toBeGreaterThan(2)
    for (let i = 1; i < lists.length; i++) expect(lists[i]!.sources, lists[i]!.file).toEqual(expect.arrayContaining(lists[i - 1]!.sources))
  })

  it('name every source the taste engine writes under, spoken_rules among them', () => {
    expect(lists.at(-1)!.sources).toEqual(expect.arrayContaining(['engine_amend', 'spoken_rules']))
  })
})
