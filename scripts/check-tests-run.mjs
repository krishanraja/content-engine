#!/usr/bin/env node
// Every test file is started by something, and this check fails naming one that is not.
//
//   npm run check:tests-run               # the repository as it stands
//   npm run check:tests-run -- --list     # and what starts each test
//
// Until 23 Dec 2026, 124 Python tests ran only when a change named a file they name (6d758032). That fix then skipped
// six, tests/story_wall_test.py among them, because a vitest test names them in a comment. Three vitest files and one
// browser test were outside every pattern that starts one. What starts a test:
//   - tests/<name>_test.py: a vitest test whose code names it, or `verify-quick.mjs --python` after a merge
//   - the same, importing Playwright: a workflow step that names it, in the browser job
//   - *.test.ts and *.test.tsx: a pattern under `include` in vitest.config.ts
//   - any other script under tests/: a workflow step that names it, or a started test that uses it as a helper
//   - a Python test anywhere else: the vitest test, or the written reason, in ELSEWHERE below
// Under tests/ every code file is read, whatever it is called. Outside it a test is known by its name (.test, .spec,
// _test, -test, _tests, -e2e, test_*.py) or by a TestCase class; one with neither is not seen.
// verify-quick.mjs reads its list of Python tests from here, so the two cannot disagree.
import { execFileSync } from 'node:child_process'
import { existsSync, readdirSync, readFileSync, realpathSync, statSync } from 'node:fs'
import { basename } from 'node:path'
import { fileURLToPath } from 'node:url'

// A card's own acceptance runs only with its device named (`python tests/ve_port_acceptance_test.py <device>`), by the
// card and by `ve verify-card`; run bare it fails by design, so it is never picked by name.
export const CARD_ONLY_PY = new Set(['tests/ve_port_acceptance_test.py'])

// Python tests kept outside tests/: the vitest test that starts each one, or why it is run by hand.
export const ELSEWHERE = {
  'scripts/quick-edit/mix_test.py': { by: 'tests/quick-edit-mix.test.ts' },
  'docs/ve/cards/library/test_locking.py': { hand: 'draws the Library with resvg, fontTools and FFmpeg, which requirements-ci.txt does not hold (docs/ve/cards/library/ROUND-12.md)' },
}

// A Python test that imports Playwright belongs to the browser job, which installs it and runs after merge
// (full-verify.yml). Such a test skips without Playwright and fails on purpose when CI is set, so the quick job, which
// installs no browser, never picks it (series_skins_test.py did on 14 Nov 2026 and turned a green change red).
const BROWSER_PY = /^\s*(?:from\s+playwright[.\s]|import\s+playwright\b)/m
const SKIP = new Set(['node_modules', 'dist', 'build'])
const JS_TEST = /(?:\.(?:test|spec)|(?<!self)[-_](?:tests?|e2e))\.[cm]?[jt]sx?$/
const PY_TEST = /(?:^|\/)(?:test_[^/]*|[^/]*[-_]tests?)\.py$/
const TEST_CASE = /^\s*class\s+\w+\([^)]*\bTestCase\b/m

const text = new Map()
export const read = (p) => { if (!text.has(p)) text.set(p, readFileSync(p, 'utf8')); return text.get(p) }
export const browserOnly = (f) => BROWSER_PY.test(read(f))

export function walk(dir, keep, out = []) {
  if (!existsSync(dir)) return out
  for (const name of readdirSync(dir)) {
    if (SKIP.has(name) || name.startsWith('.')) continue
    const p = `${dir}/${name}`
    if (statSync(p).isDirectory()) walk(p, keep, out)
    else if (keep(p)) out.push(p)
  }
  return out
}

// Code without its comments, so a test named in a sentence does not count as started. A `//` inside a string is cut
// too: the test it names is then run a second time, never missed.
export const code = (source) => source.replace(/\/\*[\s\S]*?\*\//g, ' ').replace(/\/\/.*$/gm, ' ')
const steps = (yaml) => yaml.replace(/(^|\s)#.*$/gm, '$1')

export const vitestFiles = () => [
  ...walk('tests', (p) => p.endsWith('.test.ts')),
  ...walk('apps/renderer/src/engine', (p) => /\.test\.tsx?$/.test(p)),
  ...walk('packages', (p) => p.endsWith('.test.ts')),
]
export const pythonTests = () => readdirSync('tests').filter((n) => n.endsWith('_test.py')).map((n) => `tests/${n}`)
  .filter((f) => !CARD_ONLY_PY.has(f) && !browserOnly(f))
// The Python tests that nothing else starts: `npm run test` runs vitest alone, and some vitest tests run a Python test
// themselves.
export function pythonAlone(ts = vitestFiles()) {
  // Strip comments once per source file, even when hundreds of Python tests need checking.
  const sources = ts.map((t) => code(read(t)))
  return pythonTests().filter((f) => !sources.some((source) => source.includes(basename(f))))
}

// A vitest include pattern as a regular expression: ** any folders, * within a name, {a,b} either.
export function globRegex(glob) {
  const body = glob.replace(/[.+^$()|[\]\\]/g, '\\$&')
    .replace(/\{([^}]*)\}/g, (_, list) => `(?:${list.split(',').join('|')})`)
    .replace(/\*\*\//g, '\u0001').replace(/\*/g, '[^/]*').replace(/\u0001/g, '(?:[^/]+/)*')
  return new RegExp(`^${body}$`)
}
function includes() {
  const list = code(read('vitest.config.ts').replace(/\*\*\//g, '\u0002')).match(/\binclude:\s*\[([^\]]*)\]/)
  return list ? [...list[1].replace(/\u0002/g, '**/').matchAll(/['"]([^'"]+)['"]/g)].map((m) => globRegex(m[1])) : []
}

function files() {
  const out = execFileSync('git', ['ls-files', '--cached', '--others', '--exclude-standard'], { encoding: 'utf8', maxBuffer: 1 << 28 })
  return out.split('\n').filter((f) => f && existsSync(f))
}

const workflowsOf = (all) => all.filter((f) => /^\.github\/workflows\/[^/]+\.ya?ml$/.test(f)).map((f) => [f, steps(read(f))])

// Whether a test's code brings in a file kept beside it: by import, or by its file name.
function uses(user, file) {
  const name = basename(file)
  const stem = name.replace(/\.[^.]+$/, '').replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
  const body = user.endsWith('.py') ? steps(read(user)) : code(read(user))
  if (body.includes(name)) return true
  if (user.endsWith('.py')) return new RegExp(`^\\s*(?:from|import)\\b.*\\b${stem}\\b`, 'm').test(body)
  return new RegExp(`/${stem}(?:\\.[cm]?js)?['"\`]`).test(body)
}

/** What starts each test file: { file, by } or { file, missing }. */
export function routes() {
  const all = files()
  const workflows = workflowsOf(all)
  const inWorkflow = (f) => workflows.find(([, body]) => body.includes(f))?.[0]
  const patterns = includes()
  const alone = new Set(pythonAlone())
  const rows = []
  let beside = []
  for (const f of all) {
    const js = /\.[cm]?[jt]sx?$/.test(f)
    if (js && JS_TEST.test(f) && patterns.some((p) => p.test(f))) {
      rows.push({ file: f, by: 'vitest.config.ts' })
    } else if (js && JS_TEST.test(f)) {
      rows.push(inWorkflow(f) ? { file: f, by: inWorkflow(f) } : { file: f, missing: 'no pattern under include in vitest.config.ts matches it, and no workflow step names it' })
    } else if (f.endsWith('.py') && (PY_TEST.test(f) || TEST_CASE.test(read(f)))) {
      const other = ELSEWHERE[f]
      if (CARD_ONLY_PY.has(f)) rows.push({ file: f, by: 've verify-card, with its device named' })
      else if (other?.hand) rows.push({ file: f, by: `by hand: ${other.hand}` })
      else if (other?.by) rows.push(existsSync(other.by) && code(read(other.by)).includes(basename(f)) ? { file: f, by: other.by } : { file: f, missing: `${other.by} no longer starts it` })
      else if (!/^tests\/[^/]+_test\.py$/.test(f)) rows.push({ file: f, missing: 'it is not tests/<name>_test.py, the only name the runner picks up' })
      // Direct execution starts discovery immediately. Test cases declared below main never make it into the run.
      else if (/^[ \t]*unittest\.main\([ \t]*\)[ \t]*(?:#.*)?\r?\n[\s\S]*?^class\s+\w+\([^)]*\bTestCase\b/m.test(read(f))) {
        rows.push({ file: f, missing: 'a TestCase follows unittest.main(). Move the runner below every class' })
      }
      else if (browserOnly(f)) rows.push(inWorkflow(f) ? { file: f, by: inWorkflow(f) } : { file: f, missing: 'it needs a browser and no workflow step names it' })
      else if (!/__main__|\bsys\.exit\(/.test(read(f))) rows.push({ file: f, missing: 'run as a file it runs no test: it needs unittest.main() under __main__' })
      else rows.push({ file: f, by: alone.has(f) ? 'verify-quick.mjs --python' : 'a vitest test' })
    } else if (f.startsWith('tests/') && (js || /\.(?:py|sh)$/.test(f))) {
      if (inWorkflow(f)) rows.push({ file: f, by: inWorkflow(f) })
      else beside.push(f)
    }
  }
  // What is left under tests/ is a helper when a started test uses it, or a helper of one does.
  let users = rows.filter((r) => r.by).map((r) => r.file)
  while (users.length && beside.length) {
    const used = beside.filter((f) => users.some((u) => uses(u, f)))
    beside = beside.filter((f) => !used.includes(f))
    users = used
  }
  for (const f of beside) rows.push({ file: f, missing: 'no workflow step names it and no test that runs uses it' })
  // A row left behind by a deleted test. Asked only here: this file's own tests run it in a small stand-in repository.
  if (all.includes('scripts/check-tests-run.mjs')) for (const f of Object.keys(ELSEWHERE)) if (!all.includes(f)) rows.push({ file: f, missing: 'listed under ELSEWHERE in scripts/check-tests-run.mjs and gone from the repository' })
  return rows
}

/** Whether a pull request can start this test file or `npm run` guard: the tests verify-quick.mjs picks from, its guards,
 *  and what a workflow that starts on pull requests names. */
let known
export function startsOnPull(name) {
  const guard = name.match(/^npm run ([\w:.-]+)$/)?.[1]
  if (guard && JSON.parse(read('package.json')).scripts.verify.split('&&').some((s) => s.trim() === `npm run ${guard}` && guard !== 'test')) return true
  if (!guard && existsSync(name)) {
    known ??= routes()
    const row = known.find((r) => r.file === name)
    if (row && ['vitest.config.ts', 'verify-quick.mjs --python', 'a vitest test', ELSEWHERE[name]?.by].includes(row.by)) return true
  }
  return workflowsOf(files()).some(([, body]) => /^\s+pull_request:/m.test(body) && body.includes(name))
}

if (process.argv[1] && realpathSync(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const rows = routes()
  const missing = rows.filter((r) => r.missing)
  if (process.argv.includes('--list')) for (const r of rows) console.log(`${r.file}  ${r.by ?? `NOT STARTED: ${r.missing}`}`)
  if (missing.length) {
    console.error(`${missing.length} test file(s) that nothing starts:`)
    for (const r of missing) console.error(`  ${r.file}: ${r.missing}`)
    process.exit(1)
  }
  const hand = rows.filter((r) => r.by.startsWith('by hand')).length
  console.log(`tests: ${rows.length} test files, ${rows.length - hand} started by a check, ${hand} by hand (named in scripts/check-tests-run.mjs).`)
}
