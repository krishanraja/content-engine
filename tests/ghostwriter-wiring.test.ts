import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'

// Ruling (Krish, 2026-12-03): krishanraja/ghostwriter becomes the writer and make-piece's Scripts step calls it; the
// switch-over happens only after one ghostwriter script passes every content-engine gate and Krish approves it.
// config/ghostwriter.json is the switch, off by default; the skill reads it, and every gate, his Approve scripts press
// and the Teleprompter send stay this repository's whichever way it points.

const ROOT = join(__dirname, '..')
const read = (path: string) => readFileSync(join(ROOT, path), 'utf8')
const config = JSON.parse(read('config/ghostwriter.json'))
const reference = read('.agents/skills/make-piece/references/ghostwriter.md')

describe('the ghostwriter switch', () => {
  it('names one of two writers, and stays on content-engine until his approval of a ghostwriter script is recorded', () => {
    expect(config.writers).toEqual(['content-engine', 'ghostwriter'])
    expect(config.writers).toContain(config.scripts_writer)
    expect(config.switch_over).toBe('after one ghostwriter script passes every content-engine gate and Krish approves it')
    if (config.scripts_writer === 'ghostwriter') {
      // Turned on only with his words, the piece and the exact script he approved.
      expect(config.switched_over).toMatchObject({ krish_words: expect.any(String), piece_id: expect.any(String), sha256: expect.stringMatching(/^[a-f0-9]{64}$/) })
    } else {
      expect(config.scripts_writer).toBe('content-engine')
      expect(config.switched_over).toBeNull()
    }
  })

  it('hands ghostwriter only the piece, its signed lock and one of its three script formats', () => {
    expect(config.ghostwriter.repository).toBe('krishanraja/ghostwriter')
    expect(config.ghostwriter.formats).toEqual({ long: 'mym_long_script', short: 'mym_short_script', feature: 'mym_feature' })
    expect(config.ghostwriter.hands_over).toEqual(['piece_id', 'narrative_lock', 'format'])
    expect(config.ghostwriter.never).toEqual(expect.arrayContaining(['teleprompter', 'board', 'approve_scripts']))
  })

  it('keeps every gate, his press and the Teleprompter send on this side', () => {
    for (const gate of ['story_check', 'humour_check', 'hannah_fry_reader', 'kill_list', 'copy_lint', 'read_back', 'tone_floor', 'approve_scripts_press', 'teleprompter_send']) {
      expect(config.gates_kept).toContain(gate)
    }
    for (const step of ['story check', 'hannah-fry', 'kill list', 'copy lint', 'three fresh readers', 'tone floor', 'Approve scripts', 'Teleprompter send']) {
      expect(reference).toContain(step)
    }
    expect(reference).toMatch(/never writes to Teleprompter/)
  })

  it('is read by the make-piece skill, in both copies, which point at the procedure', () => {
    for (const path of ['.agents/skills/make-piece/SKILL.md', '.claude/skills/make-piece/SKILL.md']) {
      const skill = read(path)
      expect(skill).toContain('config/ghostwriter.json')
      expect(skill).toContain('.agents/skills/make-piece/references/ghostwriter.md')
    }
  })

  it('carries the ruling, and writes no em dash', () => {
    expect(config.rulings.join(' ')).toContain('Ruling (Krish, 2026-12-03)')
    expect(read('config/ghostwriter.json') + reference).not.toMatch(/\u2014/)
  })
})
