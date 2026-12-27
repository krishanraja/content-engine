"""A week of ideas its own quality gate refused never merges (scripts/check_refused_weeks.py).
Run: python3 tests/refused_weeks_test.py
"""
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / '.github' / 'workflows'
REFUSED = 'gate: REFUSED:\n  story_floor: off-thu-made-up fails its floor\nhead start: 1 option(s) on it\n'
PASSED = 'gate: nothing he refused is offered again\n'
GATE = 'docs/plans/2030-01-07-week/gate.txt'


class RefusedWeeks(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        self.git('init', '-q', '-b', 'main')
        self.commit('README.md', 'x\n')

    def git(self, *args):
        env = {**os.environ, 'GIT_AUTHOR_NAME': 't', 'GIT_AUTHOR_EMAIL': 't@example.com', 'GIT_COMMITTER_NAME': 't',
               'GIT_COMMITTER_EMAIL': 't@example.com'}
        subprocess.run(['git', '-c', 'commit.gpgsign=false', *args], cwd=self.repo, check=True, capture_output=True, env=env)

    def commit(self, path, text):
        file = self.repo / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding='utf-8', newline='\n')
        self.git('add', '-A')
        self.git('commit', '-q', '-m', path)

    def check(self, base='main'):
        r = subprocess.run([sys.executable, str(ROOT / 'scripts' / 'check_refused_weeks.py'), '--base', base], cwd=self.repo,
                           capture_output=True, text=True, encoding='utf-8')
        return r.returncode, r.stdout

    def test_a_refused_week_fails_and_a_passed_one_does_not(self):
        self.git('switch', '-q', '-c', 'run')
        self.commit(GATE, REFUSED)
        code, said = self.check()
        self.assertEqual(code, 1)
        self.assertIn(f'{GATE}: the ideas gate refused this week on 1 thing(s)', said)
        self.assertNotIn('made-up', said, 'the log is public, so it names no option')
        self.commit(GATE, PASSED)
        self.assertEqual(self.check()[0], 0)

    def test_what_an_earlier_run_left_before_the_answer_does_not_hide_a_refusal(self):
        self.git('switch', '-q', '-c', 'run')
        self.commit(GATE, 'on the board before this run: something\n' + REFUSED)
        self.assertEqual(self.check()[0], 1)

    def test_a_refusal_already_on_main_does_not_hold_a_later_change_to_the_week(self):
        self.commit(GATE, REFUSED)
        self.git('switch', '-q', '-c', 'later')
        self.commit('docs/plans/2030-01-07-week/ideas.json', '{}\n')
        self.assertEqual(self.check()[0], 0)

    def test_a_base_it_cannot_read_is_never_a_pass(self):
        self.assertNotEqual(self.check('no-such-ref')[0], 0)


class Wiring(unittest.TestCase):
    def test_every_pull_request_runs_it_whoever_opened_it(self):
        ci = (WORKFLOWS / 'ci.yml').read_text(encoding='utf-8')
        # The stray guard starts CI by hand on a branch, where there is no pull request to name the base.
        self.assertRegex(ci, r'run: python3 scripts/check_refused_weeks\.py --base "origin/\$\{\{ github\.base_ref \|\| \'main\' \}\}"')
        self.assertIn('fetch-depth: 0', ci)

    @unittest.skipIf(os.name == 'nt', 'the job runs on Linux, in bash')
    def test_a_run_that_ended_without_a_pass_always_says_refused(self):
        text = (WORKFLOWS / 'sunday-ideas.yml').read_text(encoding='utf-8')
        body = re.search(r'\n {10}(if \[ "\$GATE" != "true" \] && ! grep .*?\n {10}fi)\n', text, re.S)
        self.assertIsNotNone(body, 'the step that keeps the week writes the refusal')
        self.assertLess(text.index('git diff --cached --quiet'), body.start())
        self.assertLess(body.end(), text.index('git commit -q -m "Sunday ideas for the week'))
        folder = self.enterContext(tempfile.TemporaryDirectory())
        subprocess.run(['git', 'init', '-q', folder], check=True)
        gate = Path(folder) / 'gate.txt'
        script = re.sub(r'^ {10}', '', body.group(1), flags=re.M)
        for before, answer, refused in ((None, '', True), (PASSED, 'false', True), (REFUSED, 'false', True), (PASSED, 'true', False)):
            gate.unlink(missing_ok=True)
            if before:
                gate.write_text(before, encoding='utf-8')
            subprocess.run(['bash', '-euo', 'pipefail', '-c', script], cwd=folder, check=True, env={**os.environ, 'GATE': answer, 'folder': '.'})
            self.assertEqual('gate: REFUSED' in gate.read_text(encoding='utf-8'), refused, (before, answer))
            if before == REFUSED:
                self.assertEqual(gate.read_text(encoding='utf-8'), REFUSED, 'the gate\'s own reasons are kept')


if __name__ == '__main__':
    unittest.main()
