import { spawnSync } from 'node:child_process'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'

// scripts/quick-edit/word_editor.py and clip_finder.py: edit a recording by its words, and find the Shorts in a long cut.
const ROOT = join(__dirname, '..')
const PY = process.platform === 'win32' ? 'python' : 'python3'

describe('the transcript editor and the Shorts finder', () => {
  it('struck words are gone from the sound, every other word is whole, and an unclean cut is refused by name', () => {
    const r = spawnSync(PY, [join(ROOT, 'tests', 'word_editor_test.py')], { encoding: 'utf8', env: { ...process.env, PYTHONIOENCODING: 'utf-8' } })
    expect(r.status, r.stdout + r.stderr).toBe(0)
  }, 120_000)
})
