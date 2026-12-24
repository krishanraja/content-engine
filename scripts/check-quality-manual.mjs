#!/usr/bin/env node
// Fails when the quality manual says something about this repository that is not true.
//
//   node scripts/check-quality-manual.mjs [path/to/QUALITY_MANUAL.md]
//   node scripts/check-quality-manual.mjs --self-test
//
// It proves four things about every part under "## The parts":
//   1. the part has every field a person needs to improve it;
//   2. every repository path and npm script it names exists;
//   3. a check said to block the merge is run by a workflow that starts on pull requests, and so is every test and
//      npm script named beside it (`npm run verify:quick` alone says nothing, since every part could claim it);
//      a check said to run after the merge is run by some workflow;
//   4. a part with no check says "None yet", with what the check should be.
// It does not judge quality, and it cannot see a job-level `if:`. A reader still checks both.
import { existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { startsOnPull } from './check-tests-run.mjs';

const FIELDS = ['Bar', 'Good', 'Bad', 'Check', 'Judge', 'Last result', 'Raise it', 'Stop when'];
const STATES = ['Blocks the merge:', 'Runs after the merge:', 'Run by hand:', 'None yet:'];
const HOMES = ['docs/QUALITY_MANUAL.md', 'docs/current/quality-manual.md', 'project-documentation/08_QUALITY_MANUAL.md', 'project-documentation/QUALITY_MANUAL.md',
  'docs-internal/QUALITY_MANUAL.md', 'QUALITY_MANUAL.md'];

// The command a pull request waits on. It starts many checks, so a part that names it must name its own check too.
const QUICK = 'npm run verify:quick';
const isCheck = (t) => /^npm run [\w:.-]+$/.test(t) || /(?:_test\.py|\.test\.tsx?|-db\.mjs)$/.test(t);

const ticks = (text) => [...text.matchAll(/`([^`\n]+)`/g)].map((m) => m[1].trim());

function scriptsOf(root) {
  const file = join(root, 'package.json');
  return existsSync(file) ? JSON.parse(readFileSync(file, 'utf8')).scripts ?? {} : {};
}

// Workflow text with every npm script it calls written out, so a check inside `npm run verify` is found.
function expand(text, scripts) {
  const seen = new Set();
  let out = text;
  let queue = [text];
  while (queue.length) {
    const next = [];
    for (const chunk of queue) {
      for (const m of chunk.matchAll(/\bnpm (?:run |run-script )?(?:-s |--silent )?([a-zA-Z][\w:.-]*)/g)) {
        const name = m[1];
        if (seen.has(name) || !scripts[name]) continue;
        seen.add(name);
        out += `\n${scripts[name]}`;
        next.push(scripts[name]);
      }
    }
    queue = next;
  }
  return out;
}

function workflows(root, scripts) {
  const dir = join(root, '.github/workflows');
  if (!existsSync(dir)) return { onPull: '', any: '' };
  const files = readdirSync(dir).filter((f) => /\.ya?ml$/.test(f))
    // Comments are not commands: a check named only in a comment does not run.
    .map((f) => readFileSync(join(dir, f), 'utf8').replace(/^\s*#.*$/gm, ''));
  const onPull = files.filter((t) => /^\s*(?:-\s*)?["']?pull_request["']?\s*:?|on:\s*\[?[^\n]*pull_request/m.test(t));
  return { onPull: expand(onPull.join('\n'), scripts), any: expand(files.join('\n'), scripts) };
}

const isPath = (t) => /^[\w.@-]+(?:\/[\w.@\[\]-]+)+\/?$/.test(t) && !/^(?:https?:|krishanraja\/|origin\/)/.test(t);

export function check(root, rel, onPull = () => true) {
  const problems = [];
  const file = join(root, rel);
  if (!existsSync(file)) return [`${rel}: there is no quality manual here`];
  const body = readFileSync(file, 'utf8');
  const scripts = scriptsOf(root);
  const flows = workflows(root, scripts);

  for (const token of new Set(ticks(body))) {
    const run = token.match(/^npm run ([\w:.-]+)/);
    if (run && !scripts[run[1]]) problems.push(`names \`${token}\`, but package.json has no script "${run[1]}"`);
    if (isPath(token) && !existsSync(join(root, token))) problems.push(`names \`${token}\`, which does not exist`);
  }
  for (const m of body.matchAll(/\]\(([^)#\s]+)(?:#[^)]*)?\)/g)) {
    if (/^[a-z]+:/i.test(m[1])) continue;
    if (!existsSync(resolve(dirname(file), decodeURIComponent(m[1])))) problems.push(`links to ${m[1]}, which does not exist`);
  }

  const start = body.search(/^## The parts\s*$/m);
  if (start < 0) return [...problems, 'has no "## The parts" section'];
  const rest = body.slice(start).replace(/^## The parts\s*$/m, '');
  const end = rest.search(/^## /m);
  const parts = (end < 0 ? rest : rest.slice(0, end)).split(/^### /m).slice(1);
  if (!parts.length) problems.push('lists no parts');
  for (const part of parts) {
    const name = part.split('\n', 1)[0].trim();
    const field = (label) => part.match(new RegExp(`^- \\*\\*${label}\\.\\*\\*\\s*([\\s\\S]*?)(?=^- \\*\\*|(?![\\s\\S]))`, 'm'))?.[1].trim();
    for (const label of FIELDS) if (!field(label)) problems.push(`"${name}" has no ${label}`);
    const text = field('Check');
    if (!text) continue;
    const state = STATES.find((s) => text.startsWith(s));
    if (!state) { problems.push(`"${name}": Check must start with one of: ${STATES.join(' ')}`); continue; }
    if (state === 'None yet:') continue;
    // Only the first sentence group makes the claim; a later "None yet:" or "Run by hand:" line may follow it.
    const claim = text.slice(state.length).split(/(?:Blocks the merge|Runs after the merge|Run by hand|None yet):/)[0];
    const named = ticks(claim);
    if (!named.length) { problems.push(`"${name}": Check names no command or file`); continue; }
    const where = state === 'Blocks the merge:' ? flows.onPull : state === 'Runs after the merge:' ? flows.any : null;
    if (where !== null && !named.some((t) => where.includes(t))) {
      problems.push(`"${name}": says "${state.slice(0, -1).toLowerCase()}", but no such workflow runs ${named.map((t) => `\`${t}\``).join(' or ')}`);
    }
    if (state !== 'Blocks the merge:') continue;
    const own = named.filter((t) => t !== QUICK && isCheck(t));
    if (named.includes(QUICK) && !own.length) problems.push(`"${name}": names \`${QUICK}\` and no check of its own that it runs`);
    for (const t of own) if ((t.startsWith('npm ') || existsSync(join(root, t))) && !onPull(t)) problems.push(`"${name}": says \`${t}\` blocks the merge, but no pull request starts it`);
  }
  return problems.map((p) => (p.startsWith(rel) ? p : `${rel}: ${p}`));
}

function selfTest() {
  const good = ['# Manual', '', '## The parts', '', '### The page', '', '- **Bar.** Readable.', '- **Good.** One.', '- **Bad.** Two.',
    '- **Check.** Blocks the merge: `npm run qa:page`.', '- **Judge.** A reader.', '- **Last result.** Not run.', '- **Raise it.** Fix the worst.',
    '- **Stop when.** It passes twice.', '', '## After', ''].join('\n');
  const flow = 'on:\n  pull_request:\njobs:\n  a:\n    steps:\n      - run: npm run verify\n';
  const quick = flow.replace('npm run verify', 'npm run verify:quick');
  const cases = [
    ['a true manual', good, flow, null],
    ['a missing field', good.replace('- **Bad.** Two.\n', ''), flow, 'has no Bad'],
    ['a blocking claim nothing runs', good, flow.replace('npm run verify', 'npm run other'), 'no such workflow runs'],
    ['a blocking claim that runs only on main', good, flow.replace('pull_request', 'push'), 'no such workflow runs'],
    ['a check named only in a comment', good, flow.replace('- run: npm run verify', '- run: npm run other\n      # npm run verify'), 'no such workflow runs'],
    ['a script that does not exist', good.replace('qa:page', 'qa:gone'), flow, 'has no script "qa:gone"'],
    ['a file that does not exist', good.replace('Readable.', 'See `src/gone.ts`.'), flow, 'does not exist'],
    ['a vague check', good.replace('Blocks the merge: `npm run qa:page`', 'We look at it'), flow, 'Check must start with'],
    ['verify:quick and nothing of its own', good.replace('`npm run qa:page`', '`npm run verify:quick` runs nothing'), quick, 'no check of its own'],
    ['a test only the full run starts, beside verify:quick', good.replace('`npm run qa:page`', '`npm run verify:quick` runs `tests/late_test.py`'), quick, 'no pull request starts it'],
    ['a test a pull request starts, beside verify:quick', good.replace('`npm run qa:page`', '`npm run verify:quick` runs `tests/early_test.py`'), quick, null],
    ['no parts', '# Manual\n\n## The parts\n', flow, 'lists no parts'],
  ];
  let failed = 0;
  for (const [name, manual, workflow, want] of cases) {
    const root = mkdtempSync(join(tmpdir(), 'quality-manual-'));
    try {
      mkdirSync(join(root, '.github/workflows'), { recursive: true });
      mkdirSync(join(root, 'docs'));
      mkdirSync(join(root, 'tests'));
      for (const test of ['early', 'late']) writeFileSync(join(root, `tests/${test}_test.py`), '');
      writeFileSync(join(root, 'package.json'), JSON.stringify({ scripts: { verify: 'npm run qa:page', 'qa:page': 'node page.mjs', other: 'node other.mjs', 'verify:quick': 'node quick.mjs' } }));
      writeFileSync(join(root, '.github/workflows/ci.yml'), workflow);
      writeFileSync(join(root, 'docs/QUALITY_MANUAL.md'), manual);
      const found = check(root, 'docs/QUALITY_MANUAL.md', (t) => t !== 'tests/late_test.py');
      const ok = want === null ? found.length === 0 : found.some((p) => p.includes(want));
      if (!ok) { failed += 1; console.error(`FAIL ${name}: wanted ${want ?? 'no problem'}, got ${JSON.stringify(found)}`); }
    } finally { rmSync(root, { recursive: true, force: true }); }
  }
  console.log(`${cases.length - failed} of ${cases.length} self-test cases passed`);
  return failed;
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
  if (process.argv.includes('--self-test')) process.exit(selfTest() ? 1 : 0);
  const rel = process.argv[2] ?? HOMES.find((h) => existsSync(join(root, h))) ?? HOMES[0];
  process.chdir(root);  // check-tests-run.mjs reads the repository from here
  const problems = check(root, rel, startsOnPull);
  for (const p of problems) console.error(p);
  if (problems.length) process.exit(1);
  console.log(`${rel}: every part is complete, and every path and script it names exists. Each test and script said to block the merge can start on a pull request.`);
}
