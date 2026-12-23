// The quick verify and the full verify both run the Python tests no vitest test starts. Until 23 Dec 2026 a pull request
// that changed the pinned Python ran every vitest test and no Python test, and the full verify after merge ran none of
// them either: tests/story_wall_test.py was broken on main and both were green.
import { execFileSync } from 'node:child_process'
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join, resolve } from 'node:path'
import { afterAll, describe, expect, it } from 'vitest'

const SCRIPT = resolve('scripts/verify-quick.mjs')
const dir = mkdtempSync(join(tmpdir(), 'verify-quick-'))
const git = (...args: string[]) => execFileSync('git', ['-c', 'user.name=t', '-c', 'user.email=t@example.com', ...args], { cwd: dir, encoding: 'utf8' }).trim()
const plan = (...args: string[]) => execFileSync('node', [SCRIPT, '--plan', ...args], { cwd: dir, encoding: 'utf8', env: { ...process.env, VERIFY_BASE: base } })
let base = ''

mkdirSync(join(dir, 'tests'))
writeFileSync(join(dir, 'package.json'), JSON.stringify({ scripts: { verify: 'npm run typecheck && npm run typecheck:two && npm run test' } }))
writeFileSync(join(dir, 'requirements-ci.txt'), 'one==1\n')
writeFileSync(join(dir, 'tests/alone_test.py'), 'print("ok")\n')
writeFileSync(join(dir, 'tests/started_test.py'), 'print("ok")\n')
writeFileSync(join(dir, 'tests/starts.test.ts'), "// runs tests/started_test.py itself\n")
git('init', '-q'); git('add', '-A'); git('commit', '-q', '-m', 'base')
base = git('rev-parse', 'HEAD')

afterAll(() => rmSync(dir, { recursive: true, force: true }))

describe('verify:quick and the Python tests', () => {
  it('runs them too when the pinned Python changed, less the ones a vitest test starts', () => {
    writeFileSync(join(dir, 'requirements-ci.txt'), 'one==2\n')
    const said = plan()
    expect(said).toContain('test (whole suite)')
    expect(said).toContain('> python tests/alone_test.py')
    expect(said).not.toContain('> python tests/started_test.py')
  })

  it('names every one of them alone for the full verify after merge', () => {
    const said = plan('--python')
    expect(said).toContain('> python tests/alone_test.py')
    expect(said).not.toContain('started_test.py')
    expect(said).not.toContain('vitest')
    expect(readFileSync('.github/workflows/full-verify.yml', 'utf8')).toContain('node scripts/verify-quick.mjs --python')
  })
})
