// The one classifier and the fill, held to the same answers as scripts/post-pack/curation.py by a shared fixture.
// Ruling (Krish, 2026-12-04): sliders replace the bans; one curation mix of bucket shares steers every stage.
import { describe, expect, it } from 'vitest'
import fixture from '../fixtures/curation/classify.json' with { type: 'json' }
import { allocate, BUCKET_IDS, checkSectors, checkShares, classify, CURATION_REV, defaultMix, fill, mixGap, moveTag, tagOf } from '../../apps/control-plane/api/_curationMix'

describe('curation classifier', () => {
  it('answers every fixture case as the Python twin does', () => {
    expect(fixture.rev).toBe(CURATION_REV)
    for (const c of fixture.classify) {
      const got = classify({ title: c.title, body: c.body })
      expect({ title: c.title, bucket: got.bucket, sectors: got.sectors }).toEqual({ title: c.title, bucket: c.bucket, sectors: c.sectors })
    }
  })
  it('tags a big tech move as the Python twin does: its words first, its radar kind only with no cue', () => {
    for (const c of (fixture as unknown as { move_tag: Array<{ kind: string; title: string; body: string; bucket: string | null }> }).move_tag) {
      expect({ title: c.title, bucket: moveTag(c).bucket }).toEqual({ title: c.title, bucket: c.bucket })
    }
    expect(moveTag({ kind: 'pricing', title: 'A note from our team' }).bucket).toBe('investors')
    expect(moveTag({ kind: '_about', title: 'A note from our team' }).bucket).toBeNull()
  })
  it('fills and allocates as the Python twin does', () => {
    for (const f of fixture.fill) {
      const got = fill(fixture.candidates as never, f.shares, f.n, f.sectors)
      expect(got.ids).toEqual(f.ids)
      expect(got.want).toEqual(f.want)
      expect(got.got).toEqual(f.got)
      expect(got.short).toBe(f.short)
    }
    for (const a of fixture.allocate) expect(allocate(a.shares, a.n)).toEqual(a.want)
  })
  it('a bucket at 0 never fills a slot: what a ban used to be', () => {
    const shares = { ...defaultMix().shares }
    expect(shares.policy).toBe(0)
    const got = fill([{ id: 'p', bucket: 'policy', score: 99 }, { id: 'e', bucket: 'economics', score: 1 }], shares, 2)
    expect(got.ids).toEqual(['e'])
    expect(got.short).toBe(1)
  })
  it('shares must name every bucket, be whole and total 100', () => {
    expect(() => checkShares({ economics: 100 })).toThrow('shares_must_total_100')
    expect(() => checkShares({ ...defaultMix().shares, nope: 0 })).toThrow('unknown_bucket')
    expect(() => checkShares({ ...defaultMix().shares, economics: 21 })).toThrow('shares_must_total_100')
    expect(checkShares(defaultMix().shares)).toEqual(defaultMix().shares)
    expect(() => checkSectors(['nope'])).toThrow('unknown_sector')
    expect(checkSectors(['sports', 'music', 'music'])).toEqual(['music', 'sports'])
    expect(Object.keys(defaultMix().shares)).toEqual([...BUCKET_IDS])
  })
  it('keeps a current tag and reads a stale one again', () => {
    expect(tagOf({ title: 'x', meta: { curation: { bucket: 'trends', sectors: [], rev: CURATION_REV } } }).bucket).toBe('trends')
    expect(tagOf({ title: 'Anthropic raises $5bn at a $180bn valuation', meta: { curation: { bucket: 'trends', rev: 'curation-mix/0' } } }).bucket).toBe('investors')
  })
  it('says which buckets a set sits away from its shares', () => {
    const gap = mixGap(['policy', 'policy', 'policy'], defaultMix().shares)
    expect(gap.off).toContain('policy')
  })
})
