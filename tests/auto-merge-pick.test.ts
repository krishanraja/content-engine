import { spawnSync } from 'node:child_process'
import { mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'

// Security lane APP-2 (14 Nov 2026): this repository is public, and auto-merge merged any green pull request on the
// branch name a CI run reported, a fork's included. The real jq rule (.github/scripts/auto-merge-pick.jq) against
// six fixtures, as control-center's tests/api/autoMergeGuard.test.ts does.
const ROOT = join(__dirname, '..')
const RULE = join(ROOT, '.github/scripts/auto-merge-pick.jq')
const SHA = 'a'.repeat(40)
const hasJq = spawnSync('jq', ['--version']).status === 0

function pick(prs: unknown[]) {
  const r = spawnSync('jq', ['-r', '--arg', 'sha', SHA, '--arg', 'owner', 'krishanraja', '-f', RULE], { input: JSON.stringify(prs), encoding: 'utf8' })
  expect(r.status, r.stderr).toBe(0)
  return r.stdout.trim()
}
const pr = (over: Record<string, unknown> = {}) => ({ number: 7, headRefOid: SHA, isDraft: false, isCrossRepository: false,
  author: { login: 'krishanraja' }, headRepositoryOwner: { login: 'krishanraja' }, ...over })

describe.skipIf(!hasJq)('auto-merge picks only our own pull request', () => {
  it('ours and the Actions bot merge', () => {
    expect(pick([pr()])).toBe('7')
    expect(pick([pr({ author: { login: 'app/github-actions' } })])).toBe('7')
  })
  it('a fork, a foreign owner, a stranger, a draft or another commit never merge', () => {
    expect(pick([pr({ isCrossRepository: true })])).toBe('')
    expect(pick([pr({ headRepositoryOwner: { login: 'someone' } })])).toBe('')
    expect(pick([pr({ author: { login: 'stranger' } })])).toBe('')
    expect(pick([pr({ isDraft: true })])).toBe('')
    expect(pick([pr({ headRefOid: 'b'.repeat(40) })])).toBe('')
    expect(pick([pr({ labels: [{ name: 'keep' }] })])).toBe('')
    expect(pick([pr({ labels: [{ name: 'docs' }] })])).toBe('7')
  })
  it('the workflow uses the rule from main and skips a fork run before any step', () => {
    const wf = readFileSync(join(ROOT, '.github/workflows/auto-merge.yml'), 'utf8')
    expect(wf).toContain("github.event.workflow_run.head_repository.full_name == github.repository")
    expect(wf).toContain('-f .auto-merge-pick/.github/scripts/auto-merge-pick.jq')
    expect(wf).toContain('ref: ${{ github.event.repository.default_branch }}')
  })
})

// No check on the head commit may be failed or still running, whatever its name (AGENTS.md, "Authority"; Rulings,
// Krish, 2026-11-18, 2026-11-24 and 2026-12-07). Until 22 Dec 2026 only runs named "CI" were counted, so the closeout
// check in "Repository operating context" could be red and the pull request still merged. These run the workflow's own
// merge step, its real shell and jq, against a stand-in `gh` that records what it is asked.
const WORKFLOWS = join(ROOT, '.github/workflows')
const WORKFLOW = readFileSync(join(WORKFLOWS, 'auto-merge.yml'), 'utf8').replace(/\r\n/g, '\n')
// Every workflow that runs on a pull request here, read from the files, and none has a path filter: each always runs.
const ON_PULL_REQUESTS = readdirSync(WORKFLOWS).map((f) => readFileSync(join(WORKFLOWS, f), 'utf8').replace(/\r\n/g, '\n'))
  .filter((text) => /\n {2}pull_request:/.test(text))
const NAMES = ON_PULL_REQUESTS.map((text) => /^name: (.+)$/m.exec(text)![1]!.trim()).sort()
const REQUIRED = /\n {10}REQUIRED: '(\[[^\n]*\])'\n/.exec(WORKFLOW)?.[1] ?? ''

interface Run { name: string; event: string; status: string; conclusion: string | null; completed_at?: string | null }
interface Look { runs?: Run[]; checks?: Run[]; statuses?: { context: string; state: string }[]; more?: number; unread?: string }
const run = (name: string, conclusion: string | null = 'success', event = 'pull_request', status = 'completed'): Run => ({ name, event, status, conclusion })
const green = () => NAMES.map((name) => run(name))
const vercel = (state: string) => [{ context: 'Vercel', state }]

/** Runs the merge step. `looks` is what GitHub answers on each look at the checks; the last one repeats. */
function mergeStep(looks: Look | Look[], over: Record<string, unknown> = {}) {
  const dir = mkdtempSync(join(tmpdir(), 'auto-merge-'))
  try {
    const all = [looks].flat()
    const script = /\n {6}- name: Merge the pull request[\s\S]*?\n {8}run: \|\n((?: {10}[^\n]*\n|\n)+)/.exec(WORKFLOW)![1]!.replace(/^ {10}/gm, '')
    writeFileSync(join(dir, 'step.sh'), script.replaceAll('.auto-merge-pick/', `${ROOT}/`))
    writeFileSync(join(dir, 'prs.json'), JSON.stringify([pr(over)]))
    all.forEach((look, i) => {
      const { runs = green(), checks = [], statuses = [], more = 0 } = look
      writeFileSync(join(dir, `runs.${i}`), JSON.stringify({ total_count: runs.length + more, workflow_runs: runs }))
      writeFileSync(join(dir, `checks.${i}`), JSON.stringify({ total_count: checks.length, check_runs: checks }))
      writeFileSync(join(dir, `status.${i}`), JSON.stringify({ state: 'x', total_count: statuses.length, statuses }))
      if (look.unread) writeFileSync(join(dir, `${look.unread}.${i}`), '')
    })
    // `sleep` moves GitHub on to its next answer.
    writeFileSync(join(dir, 'look'), '0')
    writeFileSync(join(dir, 'sleep'), `#!/bin/sh\nn=$(cat "${dir}/look"); echo slept >> "${dir}/calls"\n[ "$n" -ge ${all.length - 1} ] || echo $((n + 1)) > "${dir}/look"\n`, { mode: 0o755 })
    writeFileSync(join(dir, 'gh'), `#!/bin/sh
echo "$*" >> "${dir}/calls"
n=$(cat "${dir}/look")
case "$1 $2" in
  "pr list") cat "${dir}/prs.json" ;;
  "api "*)
    case "$2" in *actions/runs*) page=runs ;; *check-runs*) page=checks ;; *) page=status ;; esac
    [ -s "${dir}/$page.$n" ] || { echo '{"message":"Server Error"}'; exit 1; }
    q=.; while [ $# -gt 0 ]; do [ "$1" = --jq ] && q=$2; shift; done; jq -r "$q" "${dir}/$page.$n" ;;
esac
`, { mode: 0o755 })
    const r = spawnSync('bash', ['-e', join(dir, 'step.sh')], { encoding: 'utf8', env: { ...process.env, PATH: `${dir}:${process.env.PATH}`,
      GH_TOKEN: 'none', REPO: 'krishanraja/repo', SHA, BRANCH: 'claude/x', OWNER: 'krishanraja', REQUIRED, GITHUB_OUTPUT: join(dir, 'output') } })
    const calls = readFileSync(join(dir, 'calls'), 'utf8')
    return { merge: calls.split('\n').find((c) => c.startsWith('pr merge')) ?? null, slept: calls.split('\n').filter((c) => c === 'slept').length,
      steward: calls.includes('workflow run docs-steward.yml'), said: r.stdout, status: r.status }
  } finally { rmSync(dir, { recursive: true, force: true }) }
}

describe.skipIf(!hasJq || process.platform === 'win32')('auto-merge waits for every check on the head commit', () => {
  it('merges when every check is finished and green, pinned to the commit checked', () => {
    const plain = mergeStep({})
    expect(plain.merge).toBe(`pr merge 7 -R krishanraja/repo --merge --match-head-commit ${SHA}`)
    expect(plain.steward).toBe(true)
    expect(mergeStep({ runs: [...green(), run('CI', 'success', 'workflow_dispatch'), run('Another check', 'neutral')],
      checks: [run('fold', 'skipped'), run('Vercel Preview Comments')], statuses: vercel('success') }).merge).not.toBeNull()
  })
  it('never merges past a red check, whatever its name', () => {
    for (const conclusion of ['failure', 'cancelled', 'timed_out', 'action_required', 'startup_failure', 'stale', null]) {
      for (const name of ['Another check', ...NAMES]) {
        const r = mergeStep({ runs: [...green().filter((c) => c.name !== name), run(name, conclusion)] })
        expect(r.merge, `${name} ${conclusion}`).toBeNull()
        expect(r.said).toContain(`${name}: ${conclusion ?? 'no conclusion'}`)
      }
    }
    expect(mergeStep({ checks: [run('Outside app', 'failure')] }).merge).toBeNull()
    expect(mergeStep({ statuses: vercel('failure') }).merge).toBeNull()
    expect(mergeStep({ statuses: vercel('error') }).merge).toBeNull()
  }, 60_000)
  it('leaves a workflow still running to the run that finishes last, without waiting for it', () => {
    for (const status of ['queued', 'in_progress', 'waiting', 'pending', 'requested']) {
      const r = mergeStep({ runs: [...green(), run('Another check', null, 'pull_request', status)], checks: [run('job', null, 'x', status)] })
      expect(r.merge, status).toBeNull()
      expect(r.slept, status).toBe(0)
    }
  }, 60_000)
  it('waits for an outside check still running, then merges on green and never on red', () => {
    const waited = mergeStep([{ statuses: vercel('pending') }, { checks: [run('Outside app', null, 'x', 'in_progress')] }, { statuses: vercel('success') }])
    expect(waited.slept).toBe(2)
    expect(waited.merge).not.toBeNull()
    expect(mergeStep([{ statuses: vercel('pending') }, { statuses: vercel('failure') }]).merge).toBeNull()
    const never = mergeStep({ statuses: vercel('pending') })
    expect(never.merge).toBeNull()
    expect(never.slept).toBe(30)
    expect(never.status).toBe(0)
  }, 60_000)
  it('judges a check run left in_progress by its conclusion once it has finished', () => {
    // #1065: now-md-untouched ended in success and still said in_progress three weeks later.
    const left = (conclusion: string | null, completed_at: string | null = '2026-12-01T21:57:48Z'): Run =>
      ({ ...run('Left running', conclusion, 'x', 'in_progress'), completed_at })
    for (const conclusion of ['success', 'skipped', 'neutral']) {
      const r = mergeStep({ checks: [left(conclusion)] })
      expect(r.merge, conclusion).not.toBeNull()
      expect(r.slept, conclusion).toBe(0)
    }
    for (const conclusion of ['failure', 'cancelled', 'timed_out', 'action_required', 'startup_failure', 'stale']) {
      const r = mergeStep({ checks: [left(conclusion)] })
      expect(r.merge, conclusion).toBeNull()
      expect(r.said, conclusion).toContain(`\nLeft running: ${conclusion}`)
    }
    // With no conclusion, or no time it ended, it is still running; so is a workflow run, which GitHub gives no such time.
    for (const running of [left(null), left(''), left(null, null), left('success', null)]) {
      const r = mergeStep({ checks: [running] })
      expect(r.merge, JSON.stringify(running)).toBeNull()
      expect(r.said).toContain('waiting: Left running: in_progress')
    }
    expect(mergeStep({ runs: [...green(), left('success')] }).merge).toBeNull()
  }, 60_000)
  it('needs every workflow that always checks a pull request to have run on it and succeeded', () => {
    expect(mergeStep({ runs: [] }).merge).toBeNull()
    for (const name of NAMES) {
      const others = green().filter((c) => c.name !== name)
      expect(mergeStep({ runs: others }).merge, `${name} missing`).toBeNull()
      expect(mergeStep({ runs: [...others, run(name, 'success', 'workflow_dispatch')] }).merge, `${name} by hand alone`).toBeNull()
      expect(mergeStep({ runs: [...others, run(name, 'skipped')] }).merge, `${name} skipped`).toBeNull()
      expect(mergeStep({ runs: [...green(), run(name, 'failure', 'workflow_dispatch')] }).merge, `one copy of ${name} red`).toBeNull()
    }
  }, 60_000)
  it('holds when it cannot read every check', () => {
    expect(mergeStep({ more: 1 }).merge).toBeNull()
    for (const unread of ['runs', 'checks', 'status']) expect(mergeStep({ unread }).merge, unread).toBeNull()
  })
  it('leaves a pull request labelled keep for Krish', () => {
    expect(mergeStep({}, { labels: [{ name: 'keep' }] }).merge).toBeNull()
  })
})

describe('auto-merge knows every workflow that checks a pull request', () => {
  it('starts after each of them and requires each of them', () => {
    expect(NAMES.length).toBeGreaterThan(1)
    expect(/\n {4}workflows: \[([^\n]*)\]\n/.exec(WORKFLOW)![1]!.split(',').map((n) => n.trim()).sort()).toEqual(NAMES)
    expect((JSON.parse(REQUIRED || '[]') as string[]).sort()).toEqual(NAMES)
    for (const text of ON_PULL_REQUESTS) expect(/\n {2}pull_request:\n(?: {4}[^\n]*\n)* {4}(?:paths|paths-ignore|branches|branches-ignore):/.test(text)).toBe(false)
  })
})
