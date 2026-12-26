"""scripts/post-pack/humour_resume.py: a week held only by unread humour lines is finished in the same run, once the daily
cap has reset, and a week held for anything else is left alone. Nothing here calls a model."""
import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts' / 'post-pack'))
sys.path.insert(0, str(ROOT / 'tests'))
import humour_resume as hr  # noqa: E402
import story_score as ss  # noqa: E402
from story_score_test import CLEAN, analysis  # noqa: E402

WEEK = '2026-12-28'
REAL = ROOT / 'docs' / 'plans' / f'{WEEK}-week'
UNREAD = ("gate: REFUSED:\n  story_floor: off-tue-a fails its floor (a meme's humour reads as supported (not read); a meme never needs "
          'explaining (not read)); replace it or fix what the floor names\n')
WORKFLOW = (ROOT / '.github' / 'workflows' / 'sunday-ideas.yml').read_text(encoding='utf-8')


class HeldForReads(unittest.TestCase):
    def test_only_a_week_held_by_unread_lines_alone_is_resumed(self):
        self.assertEqual(hr.held_for_reads(UNREAD), 1)
        read = UNREAD.replace("supported (not read)", 'supported')
        self.assertIsNone(hr.held_for_reads(read), 'a line that was read and does not land is not a missing read')
        self.assertIsNone(hr.held_for_reads(UNREAD + '  mix: money is one short\n'))
        self.assertIsNone(hr.held_for_reads('gate: passed\n'))
        self.assertIsNone(hr.held_for_reads(''))

    def test_a_meme_with_no_total_because_its_lines_are_unread_is_still_held_for_reads_alone(self):
        # The gate of run 51984252943, word for word: four options, three named twice.
        gate = (
            'gate: REFUSED:\n'
            "  story_floor: off-thu-googly-eyes fails its floor (a short leads on humour the engine can read (not read); a short's joke never needs explaining (not read)); replace it or fix what the floor names\n"
            '  story: off-thu-tplfallinghouse has a story score with no total (too few axes read); read the missing axes or replace it\n'
            "  story_floor: off-thu-tplfallinghouse fails its floor (a meme's humour reads as supported (not read); a meme never needs explaining (not read)); replace it or fix what the floor names\n"
            'head start: 35 option(s) on it\n')
        self.assertEqual(hr.held_for_reads(gate), 2)
        alone = '  story: off-thu-tpltrack has a story score with no total (too few axes read); read the missing axes or replace it\n'
        self.assertIsNone(hr.held_for_reads(gate + alone), 'no total with no unread floor line of its own is another refusal')
        self.assertIsNone(hr.held_for_reads(alone))


class Resume(unittest.TestCase):
    def setUp(self):
        self.plans = Path(tempfile.mkdtemp())
        self.folder = self.plans / f'{WEEK}-week'
        shutil.copytree(REAL, self.folder)
        (self.folder / 'gate.txt').write_text(UNREAD, encoding='utf-8')
        self.sheet({'source': 'sheet', 'warnings': []})
        # The board as the run left it: no off-day line read.
        reads = {k: {'fact': None, 'line': None, 'angles': {}} for k, *_ in ss.board(json.loads((REAL / 'ideas.json').read_text(encoding='utf-8')))}
        (self.folder / 'story' / 'reads.json').write_text(json.dumps(reads), encoding='utf-8')
        self.calls, self.args, self.slept, self.capped, self.refused = [], [], [], False, False

    def tearDown(self):
        shutil.rmtree(self.plans, ignore_errors=True)

    def sheet(self, given):
        (self.folder / 'lookalike-input.json').write_text(json.dumps(given), encoding='utf-8')

    def run_score(self, argv):
        self.calls.append(argv[0])
        self.args.append(argv)

        def read(_req):
            if self.capped:
                raise RuntimeError('controlcenter_daily_humour_cap_reached')
            if self.refused:  # a reply came, and the humour engine's validator would not accept it
                return {'comic_reading': None, 'errors': [{'code': 'interpretation_rejected'}, {'code': 'reading_unsupported'}],
                        'task_results': [{'errors': [{'code': 'no_valid_interpretation'}]}]}
            return analysis()
        extra = ['--ledger', str(self.plans / 'l.jsonl')] if argv[0] == 'humour' else []
        return ss.main([*argv, *extra], kill=CLEAN, today='2026-12-19', read=read)

    def go(self, hour, minute=0, **kw):
        def sleep(seconds):
            self.slept.append(round(seconds / 60))
            self.capped = False
        return hr.resume(WEEK, plans=self.plans, run=self.run_score, sleep=sleep,
                         now=lambda: datetime(2026, 12, 19, hour, minute, tzinfo=timezone.utc), **kw)

    def log(self, *at):
        """What the run says in the public log (the workflow shows only these lines). No line may name an option."""
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(self.go(*at), 0)
        lines = [ln for ln in out.getvalue().splitlines() if ln.startswith('Humour reads: ')]
        self.assertIn('"unread"', out.getvalue(), "the reads' own output is still kept beside these lines")
        for key, *_ in ss.board(json.loads((REAL / 'ideas.json').read_text(encoding='utf-8'))):
            self.assertNotIn(key, ' '.join(lines))
        return ' '.join(lines)

    def floors(self):
        doc = json.loads((self.folder / 'ideas.json').read_text(encoding='utf-8'))
        return [f for opts in doc['offdays'].values() for o in opts for f in (o.get('story_score') or {}).get('floors_failed') or []]

    def test_a_warning_from_the_sheet_read_again_is_said_in_the_week(self):
        stale = 'Stale sheet: the newest Published row is 2026-12-17.'
        self.sheet({'source': 'sheet', 'warnings': [stale]})
        self.assertEqual(self.go(19), 0)
        hr.carry_warnings(self.folder)
        self.assertEqual(json.loads((self.folder / 'ideas.json').read_text(encoding='utf-8'))['_about'].count(stale), 1)

    def test_an_unspent_cap_is_read_at_once_and_the_floors_hold(self):
        self.assertEqual(self.go(19), 0)
        self.assertEqual((self.calls, self.slept), (['humour', 'score', 'order'], []))
        self.assertEqual([f for f in self.floors() if 'not read' in f], [])

    def test_a_spent_cap_is_waited_out_when_midnight_is_near(self):
        self.capped = True
        self.assertEqual(self.go(22, 32), 0)
        self.assertEqual((self.calls, self.slept), (['humour', 'humour', 'score', 'order'], [90]))
        self.assertEqual([f for f in self.floors() if 'not read' in f], [])

    def test_a_spent_cap_far_from_midnight_waits_for_nothing_and_the_floors_still_refuse(self):
        self.capped = True
        self.assertEqual(self.go(12), 0)
        self.assertEqual((self.calls, self.slept), (['humour', 'score', 'order'], []))
        self.assertGreater(len([f for f in self.floors() if 'not read' in f]), 0, 'an unread line is never a pass')

    def test_a_reply_the_validator_refused_is_said_as_that_and_not_waited_for(self):
        # 22 Dec 2026: the log said the daily cap was reached, while the engine's validator had refused the replies.
        self.refused = True
        said = self.log(22, 32)
        self.assertEqual((self.calls, self.slept), (['humour', 'score', 'order'], []), 'midnight changes nothing for it')
        self.assertRegex(said, r"still short, and not for the daily cap, .*Unread: \d+ answered, and the reply refused by the humour engine's validator\.")
        self.assertNotRegex(said, r'resets in|Waiting')
        self.assertGreater(len([f for f in self.floors() if 'not read' in f]), 0, 'an unread line is never a pass')

    def test_a_spent_cap_is_said_as_the_cap(self):
        self.capped = True
        said = self.log(12)
        self.assertRegex(said, r"Unread: \d+ refused by Control Center's daily cap\. The cap resets in 722 minutes, past this run's wait of 150\.")
        self.assertNotIn('validator', said)

    def test_after_the_cap_resets_what_is_left_is_said_for_its_own_reason(self):
        self.capped = self.refused = True
        said = self.log(22, 32)
        self.assertEqual((self.calls, self.slept), (['humour', 'humour', 'score', 'order'], [90]))
        self.assertRegex(said, r"daily cap\. Waiting 90 minutes for the cap to reset\.")
        self.assertRegex(said, r"still short after the cap reset\. Unread: \d+ answered, and the reply refused by the humour engine's validator\.")

    def test_each_reason_is_counted_and_a_run_that_says_nothing_is_not_called_the_cap(self):
        rows = ['tue/a line: no reading: interpretation_rejected, no_valid_interpretation', 'tue/b fact: no reading: malformed_output',
                'wed/c line: no reading: provider_unreachable', 'wed/d line: humour engine failed: RuntimeError (controlcenter_daily_humour_cap_reached)',
                'thu/e line: not asked for: no reading: controlcenter_daily_humour_cap_reached']
        self.assertEqual(hr.stopped_by(json.dumps({'unread': rows, 'capped': True}, indent=1)), (True, (
            "Unread: 2 answered, and the reply refused by the humour engine's validator; 1 no reading: provider_unreachable; "
            "2 refused by Control Center's daily cap")))
        spent = 'tue/a line: humour_read would pass the budget of $3 ($3 spent): no call made'
        self.assertEqual(hr.stopped_by(json.dumps({'unread': [spent], 'capped': False})),
                         (False, 'Unread: 1 not asked for, the spend limit being reached'))
        for nothing in ('', 'no ideas here', '{"reads": 0}', '[]'):
            self.assertEqual(hr.stopped_by(nothing), (False, 'The reads ended without saying why'))

    def test_a_week_held_for_anything_else_is_not_read_for(self):
        (self.folder / 'gate.txt').write_text('gate: REFUSED:\n  mix: money is one short\n', encoding='utf-8')
        self.assertEqual(self.go(19), hr.NOTHING)
        self.assertEqual(self.calls, [])

    def test_a_sheet_that_cannot_be_read_leaves_the_week_held_as_it_was(self):
        # The gate would refuse every option for the post it names, and the next firing would build the week again.
        before = {p: p.read_bytes() for p in self.folder.rglob('*') if p.is_file() and p.name != 'lookalike-input.json'}
        fallback = {'source': 'feed_fallback', 'warnings': ['Feed fallback: the Instagram inspo sheet could not be read (HTTP 503).']}
        for given in (fallback, None):
            if given:
                self.sheet(given)
            else:
                (self.folder / 'lookalike-input.json').unlink()
            self.assertEqual(self.go(19), hr.NOTHING)
            self.assertEqual(self.calls, [], 'no read is paid for that the gate could not use')
            after = {p: p.read_bytes() for p in self.folder.rglob('*') if p.is_file() and p.name != 'lookalike-input.json'}
            self.assertEqual(after, before)
            self.assertEqual(hr.held_for_reads((self.folder / 'gate.txt').read_text(encoding='utf-8')), 1)

    def test_a_week_written_from_the_feed_is_finished_beside_that_feed(self):
        said = 'Feed fallback: the Instagram inspo sheet could not be read (HTTP 503).'
        ideas = json.loads((self.folder / 'ideas.json').read_text(encoding='utf-8'))
        ideas['_about'] = f'{ideas.get("_about") or ""} {said}'
        (self.folder / 'ideas.json').write_text(json.dumps(ideas), encoding='utf-8')
        self.sheet({'source': 'feed_fallback', 'warnings': [said]})
        self.assertEqual(self.go(19), 0)
        self.assertEqual(self.calls, ['humour', 'score', 'order'])

    def test_a_rerun_of_some_days_never_orders_blind(self):
        with self.assertRaises(SystemExit):
            hr.main([WEEK, '--days', 'tue'])

    def test_a_week_finished_from_a_head_start_keeps_the_places_he_answered_on(self):
        ideas = json.loads((self.folder / 'ideas.json').read_text(encoding='utf-8'))
        tue = [o['id'] for o in ideas['offdays']['tue']]
        ideas['offdays']['tue'].reverse()  # the head start's own order, which its scores would not give
        for o in ideas['offdays']['tue']:
            o['story_score'] = {'total': None, 'floors_failed': ["a meme's humour reads as supported (not read)"]}
        (self.folder / 'ideas.json').write_text(json.dumps(ideas), encoding='utf-8')
        status, before = self.plans / 'status.json', self.plans / 'before.json'
        shutil.copy(self.folder / 'ideas.json', before)
        said = {f'off:tue:{tue[0]}': 'approved'}
        status.write_text(json.dumps({'status': {f'off:tue:{i}': said.get(f'off:tue:{i}', 'open') for i in tue}}), encoding='utf-8')
        self.assertEqual(self.go(19, status=[str(status)], before=str(before)), 0)
        self.assertEqual(self.args[-1][-6:], ['--status', str(status), '--before', str(before), '--head-start', '--write'])
        after = json.loads((self.folder / 'ideas.json').read_text(encoding='utf-8'))
        self.assertEqual([o['id'] for o in after['offdays']['tue']], tue[::-1])
        self.assertEqual(next(o for o in after['offdays']['tue'] if o['id'] == tue[0]), next(o for o in ideas['offdays']['tue'] if o['id'] == tue[0]), 'what he answered is untouched')
        unread = lambda doc: [f for o in doc['offdays']['tue'] if o['id'] != tue[0] for f in o['story_score']['floors_failed'] if 'not read' in f]
        self.assertEqual((len(unread(ideas)), unread(after)), (len(tue) - 1, []), 'the open ones beside it take the reads just made')

    def test_a_re_run_of_some_days_is_ordered_as_it_was(self):
        status = self.plans / 'status.json'
        status.write_text(json.dumps({'status': {}}), encoding='utf-8')
        self.assertEqual(self.go(19, days='tue', status=[str(status)]), 0)
        self.assertEqual(self.args[-1][-3:], ['--status', str(status), '--write'])
        self.args.clear()
        (self.folder / 'gate.txt').write_text(UNREAD, encoding='utf-8')
        self.assertEqual(self.go(19), 0)
        self.assertEqual(self.args[-1][-2:], ['--fresh', '--write'], 'and a week with no head start is ordered fresh')

    def test_a_week_whose_answers_were_not_kept_is_not_read_for(self):
        kept = self.plans / 'status.json'
        kept.write_text('{}', encoding='utf-8')
        for argv in (['--status', str(self.plans / 'gone.json')], ['--status', str(kept), '--before', str(self.plans / 'gone.json')]):
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(hr.main([WEEK, *argv]), hr.NOTHING)
            self.assertIn('were not kept', out.getvalue())


class FindHeld(unittest.TestCase):
    """A later firing finishes the week the last run left held for unread lines, from wherever that run was kept."""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.folder = self.root / 'docs' / 'plans' / f'{WEEK}-week'
        self.clock = 1_766_000_000
        self.git('init', '-q', '-b', 'main')
        (self.root / 'a').write_text('a', encoding='utf-8')
        self.commit('first')

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def git(self, *args):
        when = f'{self.clock} +0000'
        env = {**os.environ, 'GIT_COMMITTER_DATE': when, 'GIT_AUTHOR_DATE': when}
        return subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@example.com', '-c', 'commit.gpgsign=false', *args],
                              cwd=self.root, check=True, capture_output=True, text=True, env=env).stdout

    def commit(self, words):
        self.clock += 60
        self.git('add', '-A')
        self.git('commit', '-q', '--allow-empty', '-m', words)

    def keep(self, gate, ideas='{}', branch=None):
        """A run's folder on a run branch, as the keep step leaves it (or on main, as a session merges it)."""
        if branch:
            self.git('switch', '-q', '-c', 'run')
        self.folder.mkdir(parents=True, exist_ok=True)
        (self.folder / 'gate.txt').write_text(gate, encoding='utf-8')
        (self.folder / 'ideas.json').write_text(ideas, encoding='utf-8')
        self.commit('a run')
        if branch:
            self.git('update-ref', f'refs/remotes/origin/{branch}', 'HEAD')
            self.git('switch', '-q', 'main')
            self.git('branch', '-q', '-D', 'run')

    def find(self):
        return hr.find_held(WEEK, root=self.root)

    def test_no_run_yet_is_nothing_to_finish(self):
        self.assertFalse(self.find())

    def test_a_held_week_on_its_run_branch_is_brought_into_the_checkout(self):
        self.keep(UNREAD, '{"n": 1}', branch=f'sunday-ideas/{WEEK}-1')
        self.assertFalse(self.folder.exists())
        self.assertTrue(self.find())
        self.assertEqual((self.folder / 'ideas.json').read_text(encoding='utf-8'), '{"n": 1}')

    def test_a_held_week_a_session_merged_is_finished_from_main(self):
        self.keep(UNREAD)
        self.assertTrue(self.find())

    def test_the_newest_run_answers_not_an_older_held_one(self):
        self.keep(UNREAD, '{"n": 1}', branch=f'sunday-ideas/{WEEK}-1')
        self.keep('gate: REFUSED:\n  mix: money is one short\n', '{"n": 2}', branch=f'sunday-ideas/{WEEK}-2')
        self.assertFalse(self.find())
        self.assertFalse(self.folder.exists(), 'nothing is brought in for a week that must be built again')

    def test_another_week_is_never_taken(self):
        self.keep(UNREAD, branch='sunday-ideas/2026-12-21-1')
        self.assertFalse(self.find())

    def test_a_head_start_no_run_has_finished_is_never_taken_as_held(self):
        # Its lines are unread because it was made before its run: more than its humour is left, so the run finishes it whole.
        mark = {'made_on': '2026-12-10', 'why': 'Early.', 'left': ['humour'], 'finished_on': None}
        self.keep(UNREAD, json.dumps({'head_start': mark}))
        self.assertFalse(self.find())
        self.keep(UNREAD, json.dumps({'head_start': mark, 'n': 1}), branch=f'sunday-ideas/{WEEK}-1')
        self.assertFalse(self.find(), 'nor from a run that did not finish it')
        self.keep(UNREAD, json.dumps({'head_start': dict(mark, finished_on='2026-12-19')}), branch=f'sunday-ideas/{WEEK}-2')
        self.assertTrue(self.find(), 'finished, and held for its last reads, it is held as any week is')
        self.assertEqual(json.loads((self.folder / 'ideas.json').read_text(encoding='utf-8'))['head_start']['finished_on'], '2026-12-19')

    def test_a_week_already_on_the_live_branch_is_left_alone(self):
        self.keep(UNREAD, branch=f'sunday-ideas/{WEEK}-1')
        self.git('update-ref', f'refs/remotes/origin/offday-revise/{WEEK}', 'HEAD')
        self.assertFalse(self.find())


class Workflow(unittest.TestCase):
    """The Sunday run asks for it after its last gate, gates again only when it ran, and keeps the last answer."""

    def test_a_held_week_is_finished_without_building_another(self):
        self.assertIn('if [ "$FORCE" != "true" ]; then held=$(python3 scripts/post-pack/humour_resume.py "$monday" --find); fi', WORKFLOW)
        steps = {b.split('\n', 1)[0].removeprefix('name: '): b for b in re.split(r'\n      - ', WORKFLOW)}
        uses_held = [n for n, b in steps.items() if re.search(r"^        if: .*held == 'true'", b, re.M)]
        self.assertEqual(uses_held, ['uses: actions/setup-node@v4', 'Install the tools the skill runs',
                                     'The humour reads the daily cap refused, finished in this run', "Keep the week's ideas for the Sunday room",
                                     'The options are on the live board'])
        for name, body in steps.items():
            if 'claude-code-action' in body and 'uses: anthropics' in body:
                self.assertRegex(body, r"if: (always\(\) && )?steps\.guard\.outputs\.go == 'true'", name)
        reads = steps['The humour reads the daily cap refused, finished in this run']
        self.assertLess(reads.index('lookalike.py prepare "$MONDAY"'), reads.index('if python3 scripts/post-pack/humour_resume.py'))
        self.assertRegex(reads, r'for i in 1 2 3; do\n\s+python3 scripts/post-pack/lookalike\.py prepare', 'one short outage is not the answer')
        self.assertIn('is still held for its humour reads."; exit 1', steps["Keep the week's ideas for the Sunday room"])

    def test_the_order_of_the_steps_and_whose_answer_counts(self):
        at = [WORKFLOW.index(x) for x in ('id: gate2', 'id: reads', 'id: gate3', "- name: Keep the week's ideas")]
        self.assertEqual(at, sorted(at))
        self.assertIn('GATE: ${{ steps.gate3.outputs.passed || steps.gate2.outputs.passed || steps.gate.outputs.passed }}', WORKFLOW)
        self.assertIn("(steps.gate3.outputs.passed || steps.gate2.outputs.passed || steps.gate.outputs.passed) == 'true'", WORKFLOW)
        self.assertIn("steps.reads.outputs.ran == 'true'", WORKFLOW)


if __name__ == '__main__':
    unittest.main()
