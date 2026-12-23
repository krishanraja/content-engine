"""The Sunday ideas run's "built" check (scripts/sunday_ideas.py): what the live board's view must carry before the
run says the week's options are on it, and a week researched before its run (ideas.json head_start), never built until
that run has finished it."""
import contextlib
import datetime as dt
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import sunday_ideas as si  # noqa: E402


def view(goodnews_fresh=False, tue=True):
    opt = lambda i: {'doc_id': f'x-{i}', 'title': f'Idea {i}'}
    days = [{'day': d, 'options': [opt(d)]} for d in ('mon', 'wed', 'fri')]
    if tue:
        days.append({'day': 'tue', 'options': [opt('tue')]})
    days.append({'day': 'thu', 'options': [{'doc_id': 'held-thu-1', 'title': 'Held back: a return'}]})
    days.append({'day': 'sat', 'options': [{'doc_id': 'off-sat-goodnews', 'stories_fresh': goodnews_fresh, 'stories_due': '2026-11-19'}]})
    return {'days': days}


class BuiltTest(unittest.TestCase):

    def test_the_whole_board_waits_for_the_good_news(self):
        self.assertFalse(si.view_has_ideas(view()))
        self.assertTrue(any(line.startswith('good news:') for line in si.missing(view())))
        self.assertTrue(si.view_has_ideas(view(goodnews_fresh=True)))

    def test_a_re_run_of_some_days_answers_for_those_days_only(self):
        # Run 43866949707 (16 Nov) made Tue and Thu again and failed for Saturday's stories, still to be found.
        self.assertEqual(si.missing(view(), ['tue']), [])
        self.assertTrue(si.view_has_ideas(view(), ['tue']))
        self.assertEqual(si.missing(view(), ['thu']), ['thu: no options'], 'a held-back line is not an idea')
        self.assertTrue(any(line.startswith('good news:') for line in si.missing(view(), ['tue', 'sat'])), 'Saturday made again answers for its stories')
        self.assertEqual(si.missing(view(tue=False), ['tue', '']), ['tue: no options'])
        self.assertEqual(si.missing(view(goodnews_fresh=True), ['']), [], 'an empty days value is the whole board')


WEEK = '2027-01-04'  # its own run fires on Saturday 26 December 2026
MARK = {'made_on': '2026-12-22', 'why': 'A sentence that is nobody\'s business here.', 'left': ['humour', 'angles', 'good_news'], 'finished_on': None}


class HeadStartTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, True)
        self.git('init', '-q', '-b', 'main')

    def git(self, *args):
        subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', *args], cwd=self.root, check=True, capture_output=True)

    def week(self, mark, branch=False):
        """The week's ideas.json in the checkout, or on offday-revise/<Monday> as the clone last fetched it."""
        path = self.root / 'docs' / 'plans' / f'{WEEK}-week' / 'ideas.json'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({'days': {}, **({'head_start': mark} if mark is not None else {})}), encoding='utf-8')
        if branch:
            self.git('add', '-A')
            self.git('commit', '-q', '--allow-empty', '-m', 'the branch')
            self.git('update-ref', f'refs/remotes/origin/offday-revise/{WEEK}', 'HEAD')

    def run_main(self, *argv, today='2026-12-26', view_=None):
        out, err = io.StringIO(), io.StringIO()
        clock = mock.Mock(wraps=dt.datetime)
        clock.now.side_effect = lambda tz=None: dt.datetime.fromisoformat(f'{today}T12:17:00+00:00')
        with mock.patch.object(sys, 'argv', ['sunday_ideas.py', *argv]), mock.patch.object(si, 'read_view', lambda _m: view_ or view(goodnews_fresh=True)), \
                mock.patch.object(si, 'ROOT', self.root), mock.patch.object(si.dt, 'datetime', clock), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = si.main()
        return code, out.getvalue(), err.getvalue()

    def test_an_unfinished_head_start_is_never_built_and_the_log_names_no_idea(self):
        self.week(MARK)
        code, out, err = self.run_main('built', WEEK)
        self.assertEqual((code, out), (0, 'built=false\n'), 'the guard compares this one line whole')
        self.assertEqual(err, f'sunday ideas: the week of {WEEK} has a head start made on 2026-12-22 that no run has finished yet (3 thing(s) left to do), so it is not built\n')
        self.assertIn('no run has finished', self.run_main('why', WEEK)[1])

    def test_a_finished_one_answers_as_any_week_does(self):
        self.week(dict(MARK, finished_on='2026-12-26'))
        self.assertEqual(self.run_main('built', WEEK), (0, 'built=true\n', ''))
        self.assertEqual(self.run_main('built', WEEK, view_=view())[1], 'built=false\n', 'the good news still has to be in')
        self.assertEqual(self.run_main('head-start', WEEK)[1], 'head_start=false\n')
        self.assertEqual(self.run_main('why', WEEK)[1], '')

    def test_a_week_with_no_head_start_is_untouched(self):
        self.assertEqual(self.run_main('built', WEEK), (0, 'built=true\n', ''), 'no week folder yet')
        self.week(None)
        self.assertEqual(self.run_main('built', WEEK), (0, 'built=true\n', ''))
        self.assertEqual(self.run_main('head-start', WEEK)[1], 'head_start=false\n')

    def test_a_mark_with_a_slip_in_it_is_still_a_head_start(self):
        for mark in ({'made_on': 'today', 'left': 'humour'}, {'why': 'early'}, dict(MARK, finished_on='yes'), 'early'):
            self.week(mark)
            self.assertEqual(self.run_main('head-start', WEEK)[1], 'head_start=true\n', str(mark))
            self.assertEqual(self.run_main('built', WEEK)[1], 'built=false\n')

    def test_the_branch_the_live_board_reads_first_answers_too(self):
        self.week(dict(MARK, finished_on='2026-12-26'), branch=True)
        self.week(MARK)
        self.assertEqual(self.run_main('head-start', WEEK)[1], 'head_start=false\n', 'its run finished it there before main had it')
        self.week(MARK, branch=True)
        self.week(None)
        self.assertEqual(self.run_main('head-start', WEEK)[1], 'head_start=true\n', 'on the branch alone')
        self.week(dict(MARK, made_on='2026-12-20', finished_on='2026-12-21'), branch=True)
        self.week(MARK)
        self.assertEqual(self.run_main('head-start', WEEK)[1], 'head_start=true\n', 'made again since')

    def test_a_run_by_hand_before_its_good_news_can_be_found_is_early(self):
        self.week(MARK)
        self.assertEqual(self.run_main('head-start', WEEK, today='2026-12-23')[1], 'head_start=early\n')
        self.assertEqual(self.run_main('head-start', WEEK, today='2026-12-24')[1], 'head_start=true\n')
        self.assertEqual(self.run_main('built', WEEK, today='2026-12-23')[1], 'built=false\n')

    def test_a_re_run_of_some_days_is_never_a_head_start_run(self):
        self.week(MARK)
        self.assertEqual(self.run_main('built', WEEK, '--days', 'tue')[:2], (0, 'built=true\n'))
        self.assertEqual(self.run_main('built', WEEK, '--days', '')[1], 'built=false\n')

    def test_a_week_file_that_cannot_be_read_is_never_a_guess(self):
        self.week(MARK)
        (self.root / 'docs' / 'plans' / f'{WEEK}-week' / 'ideas.json').write_text('{', encoding='utf-8')
        for command in ('built', 'head-start'):
            self.assertEqual(self.run_main(command, WEEK)[:2], (1, ''))


if __name__ == '__main__':
    unittest.main()
