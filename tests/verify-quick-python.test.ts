// The quick verify and the full verify both run the Python tests no vitest test starts. Until 23 Dec 2026 a pull request
// that changed the pinned Python ran every vitest test and no Python test, and the full verify after merge ran none of
// them either: tests/story_wall_test.py was broken on main and both were green. Naming a test in a comment, as this one
// does, starts nothing: until 24 Dec 2026 it counted, and that test was skipped again. A test file nothing starts fails
// scripts/check-tests-run.mjs, which is one of the guards of every pull request.
import { execFileSync, spawnSync } from 'node:child_process'
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join, resolve } from 'node:path'
import { afterAll, describe, expect, it } from 'vitest'
// @ts-expect-error plain ESM script without types
import { startsOnPull } from '../scripts/check-tests-run.mjs'

const SCRIPT = resolve('scripts/verify-quick.mjs')
const dir = mkdtempSync(join(tmpdir(), 'verify-quick-'))
const git = (...args: string[]) => execFileSync('git', ['-c', 'user.name=t', '-c', 'user.email=t@example.com', ...args], { cwd: dir, encoding: 'utf8' }).trim()
const plan = (...args: string[]) => execFileSync('node', [SCRIPT, '--plan', ...args], { cwd: dir, encoding: 'utf8', env: { ...process.env, VERIFY_BASE: base } })
let base = ''

mkdirSync(join(dir, 'tests'))
writeFileSync(join(dir, 'package.json'), JSON.stringify({ scripts: { verify: 'npm run typecheck && npm run typecheck:two && npm run test' } }))
writeFileSync(join(dir, 'requirements-ci.txt'), 'one==1\n')
writeFileSync(join(dir, 'tests/alone_test.py'), 'import sys\nsys.exit(0)\n')
writeFileSync(join(dir, 'tests/started_test.py'), 'import sys\nsys.exit(0)\n')
writeFileSync(join(dir, 'tests/spoken_of_test.py'), 'import sys\nsys.exit(0)\n')
writeFileSync(join(dir, 'tests/starts.test.ts'), "// tests/spoken_of_test.py is only spoken of here\nrun('tests/started_test.py')\n")
writeFileSync(join(dir, 'vitest.config.ts'), "export default { test: { include: ['tests/**/*.test.ts'] } }\n")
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
    expect(said).toContain('> python tests/spoken_of_test.py')
    expect(said).not.toContain('started_test.py')
    expect(said).not.toContain('vitest')
    expect(readFileSync('.github/workflows/full-verify.yml', 'utf8')).toContain('node scripts/verify-quick.mjs --python')
  })
})

describe('every test file is started by something', () => {
  const check = (cwd: string) => spawnSync('node', [resolve('scripts/check-tests-run.mjs')], { cwd, encoding: 'utf8' })
  // One planted file at a time, in the stand-in repository: what the check says about it, then the file is removed.
  const planted = (file: string, body: string) => {
    mkdirSync(join(dir, file, '..'), { recursive: true })
    writeFileSync(join(dir, file), body)
    try { return check(dir) } finally { rmSync(join(dir, file)) }
  }

  it('holds for this repository, and is one of the guards a pull request runs', () => {
    const r = check(resolve('.'))
    expect(r.status, r.stderr).toBe(0)
    expect(JSON.parse(readFileSync('package.json', 'utf8')).scripts.verify).toContain('npm run check:tests-run')
  })

  it('passes a stand-in repository whose tests are all started', () => {
    const r = check(dir)
    expect(r.status, r.stderr).toBe(0)
  })

  for (const [what, file, body] of [
    ['a Python test in a folder below tests', 'tests/sub/hidden_test.py', 'sys.exit(0)\n'],
    ['a Python test under another name', 'tests/test_hidden.py', 'sys.exit(0)\n'],
    ['a TestCase in a file not named as a test', 'scripts/hidden.py', 'class T(unittest.TestCase): pass\n'],
    ['a Python test that runs nothing when started as a file', 'tests/hidden_test.py', 'def test_x(): pass\n'],
    ['a TestCase declared after discovery', 'tests/hidden_test.py', 'if __name__ == "__main__":\n    unittest.main()\n\nclass Late(unittest.TestCase): pass\n'],
    ['a browser test no workflow names', 'tests/hidden_test.py', 'from playwright.sync_api import sync_playwright\nsys.exit(0)\n'],
    ['a vitest file no include pattern matches', 'packages/x/hidden.test.ts', ''],
    ['a database test no workflow names', 'tests/hidden-db.mjs', ''],
    ['a .spec file', 'tests/hidden.spec.ts', ''],
    ['a script in a folder below tests', 'tests/sub/hidden.mjs', ''],
    ['an end-to-end script no workflow names', 'tests/integration/hidden-e2e.ts', ''],
    ['a Python test named in the plural', 'tests/hidden_tests.py', 'sys.exit(0)\n'],
    ['a Python test named with a hyphen', 'tests/hidden-test.py', 'sys.exit(0)\n'],
    ['a Python file under tests that no test uses', 'tests/hidden.py', 'sys.exit(0)\n'],
    ['a TestCase imported by its bare name', 'scripts/hidden.py', 'from unittest import TestCase\nclass A(TestCase): pass\n'],
  ] as const) {
    it(`fails naming ${what}`, () => {
      const r = planted(file, body)
      expect(r.status).toBe(1)
      expect(r.stderr).toContain(file)
    })
  }

  it('passes a helper that a started test uses', () => {
    writeFileSync(join(dir, 'tests/helped.test.ts'), "import { a } from './helper'\n")
    try { expect(planted('tests/helper.ts', '').status).toBe(0) } finally { rmSync(join(dir, 'tests/helped.test.ts')) }
  })

  it('knows what a pull request can start', () => {
    expect(startsOnPull('tests/cutgates_test.py')).toBe(true)
    expect(startsOnPull('tests/auto-merge-pick.test.ts')).toBe(true)
    expect(startsOnPull('tests/engine-leases-db.mjs')).toBe(true)
    expect(startsOnPull('npm run check:named-files')).toBe(true)
    expect(startsOnPull('tests/series_skins_test.py')).toBe(false)
    expect(startsOnPull('tests/gone_test.py')).toBe(false)
    expect(startsOnPull('npm run test')).toBe(false)
  })

  it('reads a workflow step and never its comment', () => {
    mkdirSync(join(dir, '.github/workflows'), { recursive: true })
    const workflow = (line: string) => writeFileSync(join(dir, '.github/workflows/db.yml'), `jobs:\n  x:\n    steps:\n      ${line}\n`)
    workflow('# node tests/hidden-db.mjs')
    expect(planted('tests/hidden-db.mjs', '').status).toBe(1)
    workflow('- run: node tests/hidden-db.mjs')
    expect(planted('tests/hidden-db.mjs', '').status).toBe(0)
  })
})
