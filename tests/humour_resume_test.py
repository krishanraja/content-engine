"""scripts/post-pack/humour_resume.py: a week held only by unread humour lines is finished in the same run, once the daily
cap has reset, and a week held for anything else is left alone. Nothing here calls a model."""
import json
import shutil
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


class Resume(unittest.TestCase):
    def setUp(self):
        self.plans = Path(tempfile.mkdtemp())
        self.folder = self.plans / f'{WEEK}-week'
        shutil.copytree(REAL, self.folder)
        (self.folder / 'gate.txt').write_text(UNREAD, encoding='utf-8')
        # The board as the run left it: no off-day line read.
        reads = {k: {'fact': None, 'line': None, 'angles': {}} for k, *_ in ss.board(json.loads((REAL / 'ideas.json').read_text(encoding='utf-8')))}
        (self.folder / 'story' / 'reads.json').write_text(json.dumps(reads), encoding='utf-8')
        self.calls, self.slept, self.capped = [], [], False

    def tearDown(self):
        shutil.rmtree(self.plans, ignore_errors=True)

    def run_score(self, argv):
        self.calls.append(argv[0])

        def read(_req):
            if self.capped:
                raise RuntimeError('controlcenter_daily_humour_cap_reached')
            return analysis()
        extra = ['--ledger', str(self.plans / 'l.jsonl')] if argv[0] == 'humour' else []
        return ss.main([*argv, *extra], kill=CLEAN, today='2026-12-19', read=read)

    def go(self, hour, minute=0, **kw):
        def sleep(seconds):
            self.slept.append(round(seconds / 60))
            self.capped = False
        return hr.resume(WEEK, plans=self.plans, run=self.run_score, sleep=sleep,
                         now=lambda: datetime(2026, 12, 19, hour, minute, tzinfo=timezone.utc), **kw)

    def floors(self):
        doc = json.loads((self.folder / 'ideas.json').read_text(encoding='utf-8'))
        return [f for opts in doc['offdays'].values() for o in opts for f in (o.get('story_score') or {}).get('floors_failed') or []]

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

    def test_a_week_held_for_anything_else_is_not_read_for(self):
        (self.folder / 'gate.txt').write_text('gate: REFUSED:\n  mix: money is one short\n', encoding='utf-8')
        self.assertEqual(self.go(19), hr.NOTHING)
        self.assertEqual(self.calls, [])

    def test_a_rerun_of_some_days_never_orders_blind(self):
        with self.assertRaises(SystemExit):
            hr.main([WEEK, '--days', 'tue'])


class Workflow(unittest.TestCase):
    """The Sunday run asks for it after its last gate, gates again only when it ran, and keeps the last answer."""

    def test_the_order_of_the_steps_and_whose_answer_counts(self):
        at = [WORKFLOW.index(x) for x in ('id: gate2', 'id: reads', 'id: gate3', "- name: Keep the week's ideas")]
        self.assertEqual(at, sorted(at))
        self.assertIn('GATE: ${{ steps.gate3.outputs.passed || steps.gate2.outputs.passed || steps.gate.outputs.passed }}', WORKFLOW)
        self.assertIn("(steps.gate3.outputs.passed || steps.gate2.outputs.passed || steps.gate.outputs.passed) == 'true'", WORKFLOW)
        self.assertIn("steps.reads.outputs.ran == 'true'", WORKFLOW)


if __name__ == '__main__':
    unittest.main()
