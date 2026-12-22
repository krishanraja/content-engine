// What every reasoning call is told the company is for. Until 21 Dec 2026 this block described an offer Mindmake had
// retired and five jobs Control Center had renamed, and it reached the weekly brief's prompt.
import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { MISSION, PURPOSE, missionBlock } from '../../apps/control-plane/api/_mission'
import { goalsPrompt, type GoalSpine } from '../../apps/control-plane/api/_goals'

const EMPTY: GoalSpine = {
  by_horizon: { os: [], weekly: [] }, today: [],
  frame: { intent: null, venture: null, mode: null, skipped: false, tomorrow_one: null, shipped_yesterday: null } as GoalSpine['frame'],
  history: [], current_week: '2026-12-21', all: [], stale_count: 0, empty: true,
}
const goal = { id: 'g', title: 'Publish the first pieces', horizon: 'weekly' as const, parent_id: null, venture: 'makeyourmindup', is_stale: false, days_since_touch: 1 }
const FULL: GoalSpine = { ...EMPTY, by_horizon: { os: [], weekly: [goal] }, all: [goal], empty: false }

describe('the mission block', () => {
  it("is Krish's own two lines, as his ikigai version 5 and docs/NORTH_STAR.md have them", () => {
    expect(MISSION).toBe('Build the company that gives leaders their edge back before what is coming takes it, and sell it at scale with my name on it.')
    expect(PURPOSE).toBe('I see what is coming before it is obvious and make it legible to people while it still counts.')
    const star = readFileSync('docs/NORTH_STAR.md', 'utf8').replace(/\s+/g, ' ')
    expect(star).toContain(MISSION)
    expect(star).toContain(PURPOSE)
  })

  it('no prompt built from it describes an offer, a buyer or a job list', () => {
    for (const text of [missionBlock(), goalsPrompt(EMPTY, 'choosing'), goalsPrompt(FULL, 'choosing')]) {
      expect(text).toContain(MISSION)
      expect(text).toContain('Never describe what Mindmake sells')
      expect(text).not.toMatch(/three week|diagnostic|fixed fee|the door|the face|five jobs|fill the room|PE and VC/i)
    }
    expect(goalsPrompt(FULL, 'choosing')).toContain('- Publish the first pieces (makeyourmindup)')
  })
})
