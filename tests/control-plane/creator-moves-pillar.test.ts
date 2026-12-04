import { describe, it, expect } from 'vitest'
import { buildSystem, knownPillar } from '../../apps/control-plane/api/_creatorMoves.js'

// A creator's move is grounded in Krish's world. From 2026-11-24 that world was
// named as AI in media, entertainment, arts and music, his focus sectors then.
// Ruling (Krish, 2026-12-04): sliders replace the bans; the reader is business
// leaders broadly, and one curation mix of bucket shares, set by him and
// versioned, steers every stage. So the line widens to business leaders in any
// sector, the creative industries still in it, and stops naming them alone.
describe('the grounding line', () => {
  it('names the economics of AI and business leaders in any sector, the creative industries included', () => {
    const system = buildSystem({ pillars: [], recentAngles: [], minBrandFit: 6 } as any, [])
    expect(system).toContain('the economics of AI and what AI means for business leaders in any sector, the creative industries included')
    expect(system).not.toContain('AI in media, entertainment, arts and music')
  })
})

// The creator scout failed its whole run on 2026-10-20 because the model
// returned a pillar id that is not in content_pillars, and the insert's foreign
// key refused it. Only an active pillar's exact id may reach the insert.
const PILLARS = [{ id: 'pillar:agentic_ops' }, { id: 'pillar:builder_economy' }]

describe('knownPillar', () => {
  it('keeps an active pillar id', () => {
    expect(knownPillar('pillar:agentic_ops', PILLARS)).toBe('pillar:agentic_ops')
  })
  it('drops an invented, unprefixed or display-name id to null', () => {
    for (const id of ['pillar:made_up', 'agentic_ops', 'Agentic Operations']) expect(knownPillar(id, PILLARS)).toBeNull()
  })
  it('leaves no pillar as no pillar', () => {
    expect(knownPillar(null, PILLARS)).toBeNull()
    expect(knownPillar('pillar:agentic_ops', [])).toBeNull()
  })
})
