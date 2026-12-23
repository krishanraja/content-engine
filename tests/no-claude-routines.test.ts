import { spawnSync } from 'node:child_process'
import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs'
import { join, relative } from 'node:path'
import { describe, expect, it } from 'vitest'

// Ruling (Krish, 2026-10-29): "FYI, I want zero Claude routines. No Claude schedules of any kind in this
// architecture". Then: "Could you not get Github to trigger Claude subscription to do something and then update the
// content.krishraja.com board?", and "happy with $15 a week".
// So nothing in a workflow or a skill creates or fires a Claude routine (a claude.ai scheduled or fired trigger), and
// Claude Code in a GitHub Actions job runs on his subscription (CLAUDE_CODE_OAUTH_TOKEN, from `claude setup-token`),
// never on an API key.

const ROOT = join(__dirname, '..')
const read = (path: string) => readFileSync(join(ROOT, path), 'utf8')

function files(dir: string, keep: (path: string) => boolean): string[] {
  const out: string[] = []
  const walk = (at: string) => {
    for (const name of readdirSync(at)) {
      const path = join(at, name)
      if (statSync(path).isDirectory()) walk(path)
      else if (keep(path)) out.push(relative(ROOT, path).replace(/\\/g, '/'))
    }
  }
  if (existsSync(join(ROOT, dir))) walk(join(ROOT, dir))
  return out.sort()
}

const WORKFLOWS = files('.github/workflows', (p) => /\.ya?ml$/.test(p))
const SKILLS = [...files('.agents/skills', () => true), ...files('.claude/skills', () => true)]
// Code that could call the triggers API itself: the scripts and the engine's routes.
const CODE = [...files('scripts', (p) => /\.(py|ts|mts|mjs|cjs|js|ps1|sh|cmd|bat)$/.test(p) && !/node_modules/.test(p)),
  ...files('apps/control-plane/api', (p) => /\.(ts|mts|js)$/.test(p))]
// The only secrets a workflow that runs Claude Code may name: his subscription, the board, and GitHub's own token.
const CLAUDE_SECRETS = new Set(['CLAUDE_CODE_OAUTH_TOKEN', 'ENGINE_OPERATOR_TOKEN', 'GITHUB_TOKEN'])
// The cycle's connector key (config/cycle.json, scripts/post-pack/touch.py): a harness emitter key, named only in the two
// runs that make pieces of the cycle. Unset until Krish adds the secret (his call); without it touch.py queues, never sends.
const CYCLE_SECRET: Record<string, string> = {
  '.github/workflows/sunday-ideas.yml': 'CC_HARNESS_KEY', '.github/workflows/make-piece.yml': 'CC_HARNESS_KEY',
}
// A paid source's key may sit in a workflow that runs Claude only inside one named step of its own, which the Claude
// step cannot read (a step's env is its own). Ruling (Krish, 2026-11-17): "run Apify weekly in the Sunday ideas run".
const STEP_SECRETS: Record<string, Array<{ secret: string; step: string }>> = {
  '.github/workflows/sunday-ideas.yml': [{ secret: 'APIFY_TOKEN', step: 'Trending meme videos through Apify, once a week (costed, his standing approval)' }],
}
/** The text of each step in a workflow, by its name. */
const stepsOf = (text: string) => text.split(/\n(?=\s+- name: )/).map((block) => ({ name: (block.match(/- name: (.+)/) || [])[1]?.trim() ?? '', block }))
const runsClaude = (text: string) => /anthropics\/claude-code-action|\bclaude\s+(?:-p|--print)\b|npx\s+@anthropic-ai\/claude-code/.test(text)

// What creates, changes or fires a Claude routine: the claude.ai triggers API and its tools, and the routine id the
// old "Make it in Claude Code" press fired.
const ROUTINE = [
  /\/v1\/code\/triggers/i,
  /claude\.ai\/api\/[^\s'"]*trigger/i,
  /CLAUDE_MAKE_ROUTINE_ID/,
  /\b(?:create|fire|update|delete)_trigger\b/,
  /\bsend_later\b/,
  /\bRemoteTrigger\b/,
  /\bCron(?:Create|Delete)\b/,
]
// Claude Code on an API key instead of his subscription.
const API_KEY = [/ANTHROPIC_API_KEY/, /\banthropic_api_key\s*:/i, /CLAUDE_API_KEY/]

describe('zero Claude routines (Krish, 2026-10-29)', () => {
  it('finds the workflows and skills it guards, so a clean result means something', () => {
    expect(WORKFLOWS).toEqual(expect.arrayContaining(['.github/workflows/sunday-ideas.yml', '.github/workflows/make-piece.yml']))
    expect(SKILLS).toEqual(expect.arrayContaining(['.agents/skills/plan-week/SKILL.md', '.agents/skills/make-piece/SKILL.md',
      '.agents/skills/plan-week/references/sunday-room.md', '.claude/skills/plan-week/SKILL.md']))
    // The patterns catch what they are for: the two lines the Sunday room's reference held until 29 October.
    const old = 'the routine it fires (`CLAUDE_MAKE_ROUTINE_ID`) ... fire the make routine with `fire_trigger`'
    expect(ROUTINE.filter((p) => p.test(old))).toHaveLength(2)
    expect(ROUTINE.some((p) => p.test('POST https://api.anthropic.com/v1/code/triggers/trig_1/run'))).toBe(true)
  })

  it('no workflow or skill creates, changes or fires a Claude routine, nor does a script or an engine route', () => {
    expect(CODE).toEqual(expect.arrayContaining(['scripts/engine.py', 'scripts/sunday_ideas.py', 'apps/control-plane/api/week/options.ts']))
    const found: string[] = []
    for (const path of [...WORKFLOWS, ...SKILLS, ...CODE]) {
      const text = read(path)
      for (const pattern of ROUTINE) if (pattern.test(text)) found.push(`${path}: ${pattern}`)
    }
    expect(found).toEqual([])
  })

  it('every workflow that runs Claude Code runs it on CLAUDE_CODE_OAUTH_TOKEN, never an API key', () => {
    const claude = WORKFLOWS.filter((path) => runsClaude(read(path)))
    expect(claude).toEqual(expect.arrayContaining(['.github/workflows/sunday-ideas.yml', '.github/workflows/make-piece.yml']))
    for (const path of WORKFLOWS) {
      const text = read(path)
      for (const pattern of API_KEY) expect(text, `${path} names ${pattern}`).not.toMatch(pattern)
    }
    for (const path of claude) {
      const text = read(path)
      const uses = text.match(/uses:\s*anthropics\/claude-code-action@\S+/g) || []
      const tokens = text.match(/claude_code_oauth_token:\s*\$\{\{\s*secrets\.CLAUDE_CODE_OAUTH_TOKEN\s*\}\}/g) || []
      expect(uses.length, path).toBeGreaterThan(0)
      expect(tokens.length, `${path}: each Claude Code step takes the subscription token`).toBe(uses.length)
      // Without the token it fails at once, naming the one setup step, before anything is installed or run.
      expect(text).toContain("One setup step for Krish: run 'claude setup-token'")
      expect(text.indexOf('if [ -z "$CLAUDE_CODE_OAUTH_TOKEN" ]')).toBeLessThan(text.indexOf('anthropics/claude-code-action'))
      // Never permissions bypassed in an unattended run.
      expect(text).not.toMatch(/dangerously-skip-permissions|bypassPermissions/)
      // No other secret reaches it: a key under another name would pass the API_KEY patterns.
      const named = [...text.matchAll(/secrets\.([A-Za-z0-9_]+)/g)].map((m) => m[1]!)
      const fenced = STEP_SECRETS[path] ?? []
      expect(named.filter((name) => !CLAUDE_SECRETS.has(name) && name !== CYCLE_SECRET[path] && !fenced.some((f) => f.secret === name)), path).toEqual([])
      // A fenced key appears only in its own step, never in the Claude step or any other.
      for (const { secret, step } of fenced) {
        const holding = stepsOf(text).filter((st) => st.block.includes(`secrets.${secret}`)).map((st) => st.name)
        expect(holding, `${path}: ${secret}`).toEqual([step])
        expect(stepsOf(text).find((st) => st.name === step)?.block ?? '', `${path}: ${step}`).not.toMatch(/claude-code-action/)
      }
    }
  })

  it('an unattended Claude step is fenced by permissions: no bare Bash, Write or Edit, no /proc, no kept GitHub credential', () => {
    const claude = WORKFLOWS.filter((path) => runsClaude(read(path)))
    expect(claude.length).toBeGreaterThan(0)
    for (const path of claude) {
      const text = read(path)
      const lists = [...text.matchAll(/--allowedTools\s+"([^"]*)"/g)].map((m) => m[1]!)
      expect(lists.length, `${path}: each Claude Code step names its tools`).toBe((text.match(/uses:\s*anthropics\/claude-code-action@/g) || []).length)
      for (const list of lists) {
        const tools = list.split(',').map((tool) => tool.trim())
        // A bare Bash lets a prompt injection on a fetched page run curl with the step's secrets, or git push.
        for (const bare of ['Bash', 'Write', 'Edit', 'MultiEdit', 'NotebookEdit']) expect(tools, `${path}: bare ${bare}`).not.toContain(bare)
        expect(tools.filter((tool) => /^Bash\((?:curl|wget|sh|bash|env|printenv|git push|git config|gh|npx|npm|node -e|python3? -c)\b/.test(tool)), path).toEqual([])
      }
      expect(text, path).toContain('--disallowedTools "Read(//proc/**)"')
      // Every checkout leaves no token in .git/config for Claude to push with.
      const checkouts = text.match(/uses:\s*actions\/checkout@\S+/g) || []
      expect((text.match(/^\s+persist-credentials:\s*false\s*$/gm) || []).length, path).toBe(checkouts.length)
    }
    // The check catches what it is for: the tool list both runs had until 29 October.
    const old = 'Bash,Read,Write,Edit,Glob,Grep,WebSearch,WebFetch,Task,TodoWrite'.split(',')
    expect(['Bash', 'Write', 'Edit'].filter((bare) => old.includes(bare))).toHaveLength(3)
  })

  it('a make run starts CI on its branch, since a push with GitHub\'s own token starts none', () => {
    expect(read('.github/workflows/ci.yml')).toMatch(/^\s+workflow_dispatch:/m)
    const text = read('.github/workflows/make-piece.yml')
    expect(text).toContain('gh workflow run ci.yml --ref "$BRANCH"')
    expect(text).toMatch(/permissions:[\s\S]*actions: write/)
    expect(text).not.toMatch(/gh pr merge/)
  })

  it('a merge starts the docs steward as a dry run only: no Claude run as github-actions[bot] on every merge', () => {
    // claude-code-action refuses a run a bot started ("Workflow initiated by non-human actor"), so a merge that started
    // the full steward was red on every merge from 3 Nov to 12 Nov 2026. A merge runs the deterministic half, the
    // digest and the validator; the writing half is the nightly run.
    const text = read('.github/workflows/auto-merge.yml')
    const starts = [...text.matchAll(/gh workflow run docs-steward\.yml[^\n]*/g)].map((m) => m[0])
    expect(starts).toHaveLength(1)
    expect(starts[0]).toContain('-f dry_run=true')
    expect(read('.github/workflows/docs-steward.yml')).toContain('dry_run: ${{ inputs.dry_run || false }}')
  })

  it('the Sunday ideas run is idempotent, fires early on Saturday, and can be started by hand', () => {
    const text = read('.github/workflows/sunday-ideas.yml')
    const crons = [...text.matchAll(/cron:\s*'([^']+)'/g)].map((m) => m[1]!)
    expect(crons.length).toBeGreaterThan(0)
    for (const cron of crons) {
      const [minute, hour, , , weekday] = cron.split(/\s+/)
      expect(weekday, cron).toBe('6')  // Saturday, UTC
      // Five hours late plus a four-hour run still lands before 06:00 Sunday New York (10:00 UTC in summer time).
      expect(Number(hour) * 60 + Number(minute) + 9 * 60, cron).toBeLessThan((24 + 10) * 60)
    }
    expect(text).toContain('workflow_dispatch:')
    expect(text).toContain('python3 scripts/sunday_ideas.py built')
    // The 13 Nov run could not open its pull request ("Resource not accessible by integration") and `|| true` hid it.
    expect(text).toMatch(/^permissions:\n(?:  .*\n)*  pull-requests: write$/m)
    expect(text).not.toMatch(/gh pr create(?:[^\n]*\\\n)*[^\n]*\|\| true/)
    expect(text).toContain('python3 scripts/sunday_ideas.py why "$MONDAY"')
    const why = spawnSync('python3', ['-c', `
import sys; sys.path.insert(0, 'scripts')
from sunday_ideas import missing, view_has_ideas
opt = lambda i: {'doc_id': i}
gn = {'doc_id': 'off-sat-goodnews', 'stories_fresh': False, 'stories_due': '2026-11-13'}
v = {'days': [{'day': 'mon', 'options': [opt('mon-1')]}, {'day': 'wed', 'options': [opt('held-x')]}, {'day': 'fri', 'options': [opt('fri-1')]}, {'day': 'sat', 'options': [gn]}]}
print(view_has_ideas(v)); print('|'.join(missing(v)))
v['days'][1]['options'].append(opt('wed-1')); gn['stories_fresh'] = True
print(view_has_ideas(v)); print('|'.join(missing(v)) or 'none')
`], { cwd: ROOT, encoding: 'utf8' })
    expect(why.stdout.trim().split(/\r?\n/)).toEqual(['False', "wed: no options|good news: this week's stories are not in (stories_due 2026-11-13); saturday-goodnews.yml finds them", 'True', 'none'])
    expect(text).toMatch(/if: steps\.guard\.outputs\.go == 'true'\n\s+uses: anthropics\/claude-code-action/)
    expect(text).toContain('Stop\n            after step 7.')
  })

  it('the Sunday run finishes a week researched ahead of it and never starts it again', () => {
    // ideas.json head_start (plan-week references/head-start.md). What the guard answers is tried in tests/head_start_test.py.
    const text = read('.github/workflows/sunday-ideas.yml')
    const steps = stepsOf(text)
    const at = (part: string) => steps.findIndex((s) => s.block.includes(part))
    const head = 'bash scripts/head_start_before.sh "$MONDAY" "${HELD:-false}"'
    const his = steps.find((s) => s.name === 'His presses read again, now the run has stopped')!
    // The week as he sees it and his answers are kept before anything is paid for, and read again once Claude has stopped.
    expect(steps[at(head)]!.block).toContain("if: steps.guard.outputs.head_start == 'true'")
    expect([at(head), at('secrets.APIFY_TOKEN'), at('uses: anthropics/claude-code-action'), steps.indexOf(his)]).toEqual(
      [at(head), at('secrets.APIFY_TOKEN'), at('uses: anthropics/claude-code-action'), steps.indexOf(his)].sort((a, b) => a - b))
    expect(his.block).toContain("|| steps.guard.outputs.head_start == 'true')")
    // Every gate, the one after a re-gather and the one after the humour reads included, checks it as a head start.
    const gates = steps.filter((s) => s.block.includes('bash scripts/post-pack/ideas_gate.sh'))
    expect(gates).toHaveLength(3)
    for (const gate of gates) {
      expect(gate.block, gate.name).toContain('HEAD_START: ${{ steps.guard.outputs.head_start }}')
      expect(gate.block, gate.name).toContain('ENGINE_OPERATOR_TOKEN: ${{ secrets.ENGINE_OPERATOR_TOKEN }}')
    }
    // Both Claude steps are told, by the same guard, and are given the check they will be held to.
    const claude = steps.filter((s) => /uses: anthropics\/claude-code-action/.test(s.block))
    expect(claude).toHaveLength(2)
    for (const step of claude) {
      expect(step.block, step.name).toContain("A head start on this week: ${{ steps.guard.outputs.head_start == 'true' && 'yes' || 'none' }}.")
      for (const said of ['plan-week/references/head-start.md', 'head_start.dropped', 'head_start.changed', '--head-start', 'board_feed.py head-start <Monday>']) {
        expect(step.block.replace(/\s+/g, ' '), `${step.name}: ${said}`).toContain(said)
      }
      // GitHub refuses a workflow whose text with an expression in it is longer than 21,000 characters.
      expect(step.block.length, step.name).toBeLessThan(21_000)
    }
    expect(steps.find((s) => s.block.includes('humour_resume.py "${args[@]}"'))!.block).toMatch(
      /if \[ "\$HEAD_START" = "true" \]; then args\+=\(--status "\$RUNNER_TEMP\/status\.json" "\$RUNNER_TEMP\/status-after\.json" --before "\$RUNNER_TEMP\/ideas-before\.json"\); fi/)
    // The public log: counts and dates only. The check's findings go to a file beside the ideas, never to the log.
    const gate = read('scripts/post-pack/ideas_gate.sh').replace(/\r\n/g, '\n')  // a Windows checkout ends its lines in CRLF
    expect(gate).toMatch(/board_feed\.py head-start "\$MONDAY"[^\n]*\\\n[^\n]*> "\$folder\/gate\.txt" 2>&1; then/)
    expect(gate).not.toMatch(/\b(?:cat|tail|head) "\$folder/)
  })

  it('the weekly failure loop runs on Sunday off the hour, outside the morning rush, deterministic first, and a hand run is a dry run', () => {
    // Krish, 2026-11-04: "yes, build part 1 and the weekly loop". GitHub is the scheduler; it builds no board.
    const text = read('.github/workflows/engine-learning-weekly.yml')
    const crons = [...text.matchAll(/cron:\s*'([^']+)'/g)].map((m) => m[1]!)
    expect(crons).toHaveLength(1)
    const [minute, hour, , , weekday] = crons[0]!.split(/\s+/)
    expect(weekday).toBe('0')
    expect(Number(minute)).not.toBe(0)
    // 06:00 to 09:00 Pacific is 13:00 to 17:00 UTC across both clock changes.
    expect(Number(hour) < 13 || Number(hour) >= 17).toBe(true)
    expect(text).toMatch(/dry_run:[\s\S]*?default: true/)
    expect(text).toContain(`if [ "$EVENT" = "schedule" ] || [ "$DRY" = "false" ]; then echo "apply=true"`)
    expect(text.indexOf('loop.py weekly deterministic')).toBeLessThan(text.indexOf('anthropics/claude-code-action'))
    expect(text).toMatch(/if: steps\.det\.outputs\.model == 'true'\n\s+uses: anthropics\/claude-code-action/)
    expect(text).toContain('gh workflow run ci.yml -R "$REPO" --ref "$branch"')
    expect(text).not.toMatch(/week_board\.py|board_web\.py|gh pr merge/)
  })

  it('a make runs once per piece, only when started, never on a schedule', () => {
    const text = read('.github/workflows/make-piece.yml')
    expect(text).not.toMatch(/^\s*schedule:/m)
    expect(text).toContain('repository_dispatch:\n    types: [make-piece]')
    expect(text).toMatch(/group: make-piece-\$\{\{ github\.event\.inputs\.piece_id \|\| github\.event\.client_payload\.piece_id \}\}/)
    expect(text).toContain('cancel-in-progress: false')
    expect(text).toContain('every question for Krish goes on the live board')
  })

  it('a ticked inspiration card starts its piece run only on his press, never on a schedule, and never places a piece', () => {
    // Ruling (Krish, 2026-11-12): an inspiration card he ticks is an instruction that jumps the queue. His press is the
    // only start: no cron, so the scheduled jobs that touch a board stay the ones below.
    const text = read('.github/workflows/inspiration-piece.yml')
    expect(text).not.toMatch(/^\s*schedule:|cron:/m)
    expect(text).toContain('repository_dispatch:\n    types: [inspiration-piece]')
    expect(text).toMatch(/group: inspiration-piece-\$\{\{ github\.event\.inputs\.action_id \|\| github\.event\.client_payload\.action_id \}\}/)
    expect(text).not.toMatch(/content-ideas\/[^\s]*\/schedule|gh pr merge|publish-web|week_board\.py/)
    // Never silent: a run that did not draft says why on his card.
    expect(text).toContain('report "$ACTION" --state failed')
    expect(text).toMatch(/if: steps\.guard\.outputs\.ready == 'true'\n\s+uses: anthropics\/claude-code-action/)
    // His tick outranks an older refusal (Ruling, Krish, 2026-11-12): the gate answers only for what the run added, prints
    // every line it read, and a hold says which refusal matched; it never blames his idea for the week's own options.
    expect(text).toContain('board_feed.py gate "$MONDAY" "${base[@]}"')
    expect(text).toContain('cat ".scratch/inspiration/gate.txt"')
    expect(text).toContain('why="${GATE_WHY:-')
    expect(text).not.toContain('an option offers a subject he refused')
  })

  it('exactly two scheduled jobs may touch a publish board, and only one of them is Claude: the Sunday ideas run', () => {
    // Ruling (Krish, 2026-11-11): the ideas board fills once a week in full, Saturday's good news included; the Thursday
    // good-news schedule is retired. The other, the Monday final board, is built by code from the overnight runner,
    // never by a workflow on a timer.
    const scheduled = WORKFLOWS.filter((path) => /^\s*schedule:/m.test(read(path)))
    const boards = scheduled.filter((path) => /board_web\.py|board_feed\.py/.test(read(path)))
    expect(boards).toEqual(['.github/workflows/sunday-ideas.yml'])
    expect(read('.github/workflows/saturday-goodnews.yml')).not.toMatch(/^\s*schedule:|cron:/m)
    // Every other scheduled job that runs Claude Code builds no board.
    for (const path of scheduled.filter((p) => runsClaude(read(p)) && !boards.includes(p))) {
      expect(read(path), path).not.toMatch(/board_web\.py|board_feed\.py/)
    }
    const agents = read('AGENTS.md')
    expect(agents).toContain('Exactly two scheduled jobs may touch a publish board')
    expect(agents).toContain('Ruling (Krish, 2026-11-11): the ideas board fills once a week in full')
  })

  it('the Sunday run finds Saturday\'s good news with the week\'s ideas; the good-news job stays, by hand only, idempotent', () => {
    const sunday = read('.github/workflows/sunday-ideas.yml')
    expect(sunday).toContain('"The Saturday good news"')
    expect(sunday).toContain('stories_due set to today\'s date')
    expect(sunday).toContain('Bash(python3 scripts/post-pack/copy_lint.py:*)')
    const text = read('.github/workflows/saturday-goodnews.yml')
    expect(text).not.toMatch(/cron:/)
    expect(text).toMatch(/workflow_dispatch:\n\s+inputs:\n\s+week:/)
    expect(text).toContain('repository_dispatch:\n    types: [saturday-goodnews]')
    expect(text).toContain('python3 scripts/saturday_goodnews.py "$@" >> "$GITHUB_OUTPUT"')
    expect(text).toContain('EVENT: ${{ github.event_name }}')
    expect(text).toMatch(/if: steps\.guard\.outputs\.go == 'true'\n\s+uses: anthropics\/claude-code-action/)
    expect(text).toContain('"The Saturday good news"')
    expect(text).not.toMatch(/gh pr merge/)

    const py = (code: string) => spawnSync('python3', ['-c', code], { cwd: ROOT, encoding: 'utf8' })
    const run = py(`
import sys, json, tempfile, datetime as dt
from pathlib import Path
sys.path.insert(0, 'scripts'); sys.path.insert(0, 'scripts/post-pack')
import saturday_goodnews as g
d = dt.date.fromisoformat
print(g.goodnews_monday(d('2026-11-19')), g.goodnews_monday(d('2026-11-21')), g.goodnews_monday(d('2026-11-15')))
with tempfile.TemporaryDirectory() as t:
    folder = Path(t) / '2026-11-16-week'; folder.mkdir()
    opt = {'id': 'goodnews', 'weekly': 'good_news', 'stories_due': '2026-11-07'}
    (folder / 'ideas.json').write_text(json.dumps({'offdays': {'sat': [opt]}}))
    m = d('2026-11-16')
    live = lambda monday: False
    print(g.ideas_run_of(m), g.decide(m, d('2026-11-08'), 'workflow_dispatch', False, Path(t), live)[0], g.decide(m, d('2026-11-08'), 'schedule', False, Path(t), live)[0])
    print(g.decide(m, d('2026-11-08'), 'workflow_dispatch', False, Path(t), lambda monday: True)[0])
    (folder / 'ideas.json').write_text(json.dumps({'offdays': {'sat': [dict(opt, stories=[{}] * 5)]}}))
    print(g.decide(m, d('2026-11-12'), 'workflow_dispatch', False, Path(t), live)[0], g.decide(m, d('2026-11-12'), 'workflow_dispatch', True, Path(t), live)[0])
    # Stories found before the week's ideas run were found for another week.
    (folder / 'ideas.json').write_text(json.dumps({'offdays': {'sat': [dict(opt, stories_due='2026-11-06', stories=[{}] * 5)]}}))
    print(g.decide(m, d('2026-11-12'), 'workflow_dispatch', False, Path(t), live)[0])
    view = {'days': [{'day': 'sat', 'options': [{'id': 'goodnews', 'stories': [{}] * 5, 'stories_due': '2026-11-07', 'stories_fresh': True}]}]}
    print(g.view_has_stories(view, '2026-11-16'), g.view_has_stories({'days': [{'options': [{'stories': [{}] * 5, 'stories_due': '2026-11-06'}]}]}, '2026-11-16'))
`)
    expect(run.stderr).toBe('')
    // A run by hand serves the week whose Saturday comes next; Sunday serves the week that starts the next day.
    // Due whenever the week's stories are missing; never on a schedule; not again once live; force finds them again.
    expect(run.stdout.trim().split(/\r?\n/)).toEqual(['2026-11-16 2026-11-16 2026-11-16', '2026-11-07 True False', 'False', 'False True', 'True', 'True False'])
    // The live board is Control Centre's: the guard asks the view, the stories go on the week's branch the view reads,
    // the week's change signal is bumped, and nothing rebuilds or publishes the archive (Ruling, Krish, 2026-11-11).
    expect(read('scripts/saturday_goodnews.py')).toContain("/api/board/{monday}/view")
    expect(text).toContain('bash scripts/week_branch_keep.sh "$MONDAY"')
    expect(text).toContain('board_web.py touch "$MONDAY" --source goodnews')
    expect(text).not.toMatch(/publish-web|week_board\.py/)
  })

  it('the guard plans the week eight days after the recording Sunday and takes only a typed Monday', () => {
    const py = (code: string) => spawnSync('python3', ['-c', code], { cwd: ROOT, encoding: 'utf8' })
    const run = py(`
import sys, datetime as dt
sys.path.insert(0, 'scripts'); sys.path.insert(0, 'scripts/post-pack')
import sunday_ideas as s
for d in ('2026-10-31', '2026-11-01', '2026-10-27'):
    print(s.target_monday(dt.date.fromisoformat(d)).isoformat())
print(s.monday_arg('2026-11-09').isoformat())
for typed in ('20261109', '2026-W46-1', '2026-11-10', ''):
    try:
        s.monday_arg(typed); print('taken', typed)
    except ValueError:
        print('refused')
`)
    expect(run.stderr).toBe('')
    expect(run.stdout.trim().split(/\r?\n/)).toEqual(['2026-11-09', '2026-11-09', '2026-11-09', '2026-11-09',
      'refused', 'refused', 'refused', 'refused'])
    // The workflow puts the normalised Monday, never the typed text, into its output.
    expect(read('.github/workflows/sunday-ideas.yml')).toContain('monday=$(python3 scripts/sunday_ideas.py week --date "$WEEK")')
  })

  it('the guard reads the ideas board as built only when it is full: each publishing day\'s options and Saturday\'s stories', () => {
    // Ruling (Krish, 2026-11-11): the ideas board fills once a week in full, Saturday's good news included.
    const run = spawnSync('python3', ['-c', `
import sys
sys.path.insert(0, 'scripts'); sys.path.insert(0, 'scripts/post-pack')
import sunday_ideas as s
day = lambda d, opts: {'day': d, 'options': opts}
series = [day(d, [{'id': 'x'}]) for d in ('mon', 'wed', 'fri')]
gn = lambda fresh: day('sat', [{'id': 'goodnews', 'stories': [], 'stories_fresh': fresh}])
print(s.view_has_ideas({'days': series}), s.view_has_ideas({'days': series + [gn(False)]}), s.view_has_ideas({'days': series + [gn(True)]}), s.view_has_ideas({'days': series[:2]}))
`], { cwd: ROOT, encoding: 'utf8' })
    expect(run.stderr).toBe('')
    expect(run.stdout.trim()).toBe('True False True False')
  })
})
