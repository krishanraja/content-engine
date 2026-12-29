"""A week researched before its own Sunday ideas run (ideas.json head_start) is finished by that run and never started again:
scripts/post-pack/board_feed.py head-start, scripts/sunday_ideas.py head-start and built, scripts/head_start_before.sh,
scripts/post-pack/ideas_gate.sh and scripts/week_branch_keep.sh. Nothing here calls a model or the network."""
import contextlib
import copy
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'scripts' / 'post-pack'))
sys.path.insert(0, str(ROOT / 'tests'))
import board_feed as bf  # noqa: E402
import humour_resume as hr  # noqa: E402
import idea_checks as ic  # noqa: E402
import regather  # noqa: E402
import story_score as ss  # noqa: E402
import saturday_goodnews as sg  # noqa: E402
import sunday_ideas as si  # noqa: E402
from story_score_test import CLEAN, analysis  # noqa: E402

WEEK = '2026-12-14'  # a real week that is over, so its folder stays as it is; its own run was due on Saturday 5 December
REAL = ROOT / 'docs' / 'plans' / f'{WEEK}-week'
MARK = {'made_on': '2026-11-24', 'why': 'Researched ahead of its own run.', 'left': ['humour', 'angles', 'good_news'], 'finished_on': None}
DONE = dict(MARK, finished_on='2026-12-05')


def quiet(argv, **kw):
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        return ss.main(argv, kill=CLEAN, today='2026-12-05', **kw)


def write(plans, ideas):
    (plans / f'{WEEK}-week' / 'ideas.json').write_text(json.dumps(ideas, ensure_ascii=False, indent=1), encoding='utf-8')


def read(plans):
    return json.loads((plans / f'{WEEK}-week' / 'ideas.json').read_text(encoding='utf-8'))


def finished(plans):
    """The real week as its run finishes it, every line read (by a stub), and marked finished."""
    folder = plans / f'{WEEK}-week'
    shutil.copytree(REAL, folder)
    ideas = read(plans)
    beats = [{'url': o['lookalike']['beats'], 'id': str(n)} for n, (*_, o) in enumerate(ic.board_raw(ideas)) if (o.get('lookalike') or {}).get('beats')]
    (folder / 'lookalike-input.json').write_text(json.dumps({'source': 'sheet', 'warnings': [], 'posts': beats, 'feed': beats}), encoding='utf-8')
    sources = json.loads((folder / 'sources.json').read_text(encoding='utf-8'))
    # A mix this week's own ideas meet: he had not set one when it was made, and it was over by two.
    sources['curation_mix']['shares'] = {b: 40 if b == 'capabilities' else 10 for b in sources['curation_mix']['shares'] if b != 'policy'}
    (folder / 'sources.json').write_text(json.dumps(sources), encoding='utf-8')
    at = [WEEK, '--plans', str(plans)]
    quiet(['humour', *at, '--ledger', str(plans / 'ledger.jsonl')], read=lambda _req: analysis())
    quiet(['score', *at])
    quiet(['order', *at, '--fresh', '--write'])
    write(plans, dict(read(plans), head_start=copy.deepcopy(DONE)))


def made_early(plans):
    """The same week as it is made ahead of its run: no angle judged, no humour read, no touch made, Saturday empty."""
    folder = plans / f'{WEEK}-week'
    for f in (folder / 'story' / 'angles.json', folder / 'story' / 'reads.json', folder / 'touches.jsonl'):
        f.unlink()
    ideas = read(plans)
    ideas['offdays']['sat'] = []
    write(plans, dict(ideas, head_start=copy.deepcopy(MARK)))
    at = [WEEK, '--plans', str(plans)]
    quiet(['score', *at])
    quiet(['order', *at, '--fresh', '--write'])


def setUpModule():
    """The real week made early and finished, once for every test here."""
    global KEPT
    KEPT = Path(tempfile.mkdtemp())
    unittest.addModuleCleanup(shutil.rmtree, KEPT, True)
    finished(KEPT / 'done')
    shutil.copytree(KEPT / 'done', KEPT / 'early')
    made_early(KEPT / 'early')


class Weeks(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def week(self, which):
        shutil.rmtree(self.tmp / which, ignore_errors=True)
        shutil.copytree(KEPT / which, self.tmp / which)
        return self.tmp / which


class AsItIsMade(Weeks):
    def made(self, change=None):
        plans = self.week('early')
        ideas = read(plans)
        if change:
            change(ideas)
        write(plans, ideas)
        return bf.head_start_made(WEEK, plans=plans)

    def test_only_what_left_names_waits_for_the_run(self):
        got = self.made()
        self.assertEqual(got['now'], [], 'every option is whole but for what waits')
        self.assertTrue(got['waits'])
        for line in got['waits']:
            self.assertRegex(line, r'\(not read\)|too few axes read|0 option\(s\) that pass every floor|sat |^touch ')
        # The real week held two ideas a day, a thin week: short, and for the run to fill.
        self.assertEqual([line.split(' option')[0] for line in got['fills']], [f'story: {day} carries 2' for day in ('mon', 'wed', 'fri')])

    def test_a_reading_left_out_of_left_is_not_waited_for(self):
        got = self.made(lambda d: d['head_start'].update(left=['good_news']))
        self.assertTrue(any('sound angle (not read)' in line for line in got['now']))
        self.assertTrue(any("meme's humour reads as supported (not read)" in line for line in got['now']))
        got = self.made(lambda d: d['head_start'].update(left=['humour', 'angles']))
        self.assertTrue(any(line.startswith('goodnews: sat') for line in got['fills']), 'an empty Saturday nobody named is said as short')

    def test_a_slip_in_the_mark_is_said(self):
        for change, said in ((lambda m: m.update(left=['angles judge']), 'left lists'), (lambda m: m.update(left=[]), 'left lists'), (lambda m: m.update(made_on='22 December'), 'made_on'),
                             (lambda m: m.pop('finished_on'), 'finished_on'), (lambda m: m.update(finished_on='2026-12-05'), 'finished_on'), (lambda m: m.update(why=''), 'why')):
            mark = copy.deepcopy(MARK)
            change(mark)
            self.assertIn(said, ' '.join(bf.head_start_mark_problems({'head_start': mark})))
        self.assertEqual(bf.head_start_mark_problems({'head_start': MARK}), [])
        self.assertEqual(len(bf.head_start_mark_problems({})), 1)

    def test_an_option_no_run_was_told_of_is_put_right_first(self):
        got = self.made(lambda d: d['offdays']['tue'][0].pop('trend'))
        self.assertEqual(len(got['now']), 1)
        self.assertTrue(got['now'][0].startswith('trend: off-tue-'))
        got = self.made(lambda d: d['days']['mon'][0]['story_score']['axes'].update(whys=None) or d['days']['mon'][0]['story_score']['floors_failed'].append(
            'a hero holds at least three documented whys before he picks (not read)'))
        self.assertTrue(any('three documented whys before he picks (not read)' in line for line in got['now']), 'a probe costs nothing, so it does not wait')

    def test_what_more_options_cannot_mend_is_put_right_first(self):
        # The run may take no option off for a full bucket, so a week over its share would be refused every Saturday.
        plans = self.week('early')
        sources = json.loads((plans / f'{WEEK}-week' / 'sources.json').read_text(encoding='utf-8'))
        sources['curation_mix']['shares'] = {b: 10 if b == 'capabilities' else 15 for b in sources['curation_mix']['shares']}
        (plans / f'{WEEK}-week' / 'sources.json').write_text(json.dumps(sources), encoding='utf-8')
        got = bf.head_start_made(WEEK, plans=plans)
        self.assertRegex(' '.join(got['now']), r'^mix: [^;]* over by \d \(more than 1 away\); swap one')
        self.assertFalse(any(line.startswith('mix:') and 'over by' in line for line in got['fills']))
        line = lambda text, ref='templates': bf.adding_mends({'ref': ref, 'line': text})
        few, many = (f'template: the week offers {n} meme templates; it offers 6 to 10 on Tuesday and Thursday' for n in (4, 11))
        self.assertEqual([line(few), line(many)], [True, False])
        self.assertFalse(line("mix: 3 of the week's 9 hero options carry no bucket, so they fill no share", 'bucket:none'))
        self.assertFalse(line('repeat: sources.json has no recent_posts (the gather predates them); gather again', 'sources'))
        self.assertTrue(line('mix: Trends (trends) has 0 of the week\'s 9 hero options and the mix wants 2, short by 2 (more than 1 away); add options', 'bucket:trends'))

    def test_the_command_says_ready_or_what_to_put_right(self):
        plans = self.week('early')
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(bf.main(['head-start', WEEK, '--plans', str(plans)]), 0)
        self.assertRegex(out.getvalue().splitlines()[-1], r'^head start: ready to go on main; \d+ line\(s\) wait for the run, 3 it fills$')
        write(plans, dict(read(plans), head_start=dict(MARK, left=['humor'])))
        with contextlib.redirect_stdout(out):
            self.assertEqual(bf.main(['head-start', WEEK, '--plans', str(plans)]), 1)
        self.assertIn('head start: NOT READY:', out.getvalue())


class Finished(unittest.TestCase):
    """head_start_problems on a small board: what a run may and may not do to the options it found there."""

    def setUp(self):
        idea = lambda n: {'id': f'0000000{n}-0000-4000-8000-000000000000', 'story': f'Story {n}.', 'fact': 'It cost $4 million.'}
        self.before = {'head_start': copy.deepcopy(MARK), 'days': {'mon': [idea(1), idea(2), idea(3)], 'wed': [idea(4)]},
                       'offdays': {'tue': [{'id': 'rugby', 'copy': 'A line.', 'hook': 'A hook.'}, {'id': 'lift', 'copy': 'Another line.'}], 'sat': []}}
        self.after = copy.deepcopy(self.before)
        self.after['head_start']['finished_on'] = '2026-12-05'
        self.after['offdays']['sat'] = [{'id': 'goodnews', 'weekly': 'good_news', 'copy': 'Good news.', 'stories_due': '2026-12-05', 'stories': [{'headline': str(n)} for n in range(4)]}]

    def problems(self, answered=None):
        return bf.head_start_problems(WEEK, self.before, self.after, answered)[0]

    def refused(self, *words, answered=None):
        got = self.problems(answered)
        self.assertEqual(len(got), 1, got)
        for w in words:
            self.assertIn(w, got[0])

    def test_every_option_kept_and_saturday_found_is_finished(self):
        self.assertEqual(self.problems(), [])
        self.assertEqual(bf.head_start_problems(WEEK, self.before, self.after)[1], {'on it': 6, 'kept': 6, 'changed': 0, 'dropped': 0, 'gone': 0, 'added': 1})

    def test_the_readings_a_run_makes_are_not_a_change(self):
        for *_, o in ic.board_raw(self.after):
            o.update(story_score={'total': 71.0}, recommended=True, read_back={'against': 9}, lookalike={'beats': 'https://www.instagram.com/p/new/'})
        self.after['days']['mon'].reverse()
        self.assertEqual(self.problems(), [], 'a new score, a new order and a post still in the feed are what the run is for')

    def test_an_option_leaves_only_for_one_of_the_four_reasons(self):
        gone = self.after['offdays']['tue'].pop(0)
        self.refused('off-tue-rugby is gone from its day', 'no real reason')
        for why in ('he refused it on Friday, on this board', 'repeats what went out on 5 December', 'no longer true: the firm withdrew the figure', 'fails its floor after one fix: two whys hold',
                    'it failed the hero whys floor after one honest fix'):
            self.after['head_start']['dropped'] = [{'id': gone['id'], 'reason': why}]
            self.assertEqual(self.problems(), [], why)
        self.assertEqual(bf.head_start_problems(WEEK, self.before, self.after)[1]['dropped'], 1)
        for why in ('', 'repeats', 'a stronger story came in this week', 'the mix is over on money this week', 'it is true but it is dull'):
            self.after['head_start']['dropped'] = [{'id': gone['id'], 'reason': why}]
            self.refused('off-tue-rugby is gone')
        self.after['head_start']['dropped'] = [{'id': 'lift', 'reason': 'no longer true: the firm withdrew the figure'}]
        self.refused('off-tue-rugby is gone')

    def test_an_option_keeps_its_day(self):
        self.after['days']['wed'].append(self.after['days']['mon'].pop())
        self.refused('mon-3 (00000003) is gone from its day')

    def test_an_option_keeps_its_words_or_the_run_says_what_it_put_right(self):
        self.after['days']['mon'][1]['fact'] = 'It cost $5 million.'
        self.refused('mon-2 (00000002) is not as the head start left it')
        self.after['head_start']['changed'] = [{'id': self.after['days']['mon'][1]['id'], 'what': 'fixed'}]
        self.refused('head_start.changed does not say')
        self.after['head_start']['changed'][0]['what'] = 'the firm corrected its own figure on 4 December'
        self.assertEqual(self.problems(), [])
        self.assertEqual(bf.head_start_problems(WEEK, self.before, self.after)[1]['changed'], 1)

    def test_what_he_answered_comes_back_as_he_answered_it(self):
        said = {f'idea:{self.before["days"]["mon"][1]["id"]}': 'approved', 'off:tue:rugby': 'approved'}
        self.after['days']['mon'][1]['story_score'] = {'total': 80.0}
        self.assertEqual(self.problems(said), [], 'its new score is not his answer')
        self.after['days']['mon'][1]['fact'] = 'It cost $5 million.'
        self.after['head_start']['changed'] = [{'id': self.after['days']['mon'][1]['id'], 'what': 'the firm corrected its own figure'}]
        self.refused('mon-2 (00000002) is approved', 'exactly as he answered it, in its place', answered=said)
        self.after['days'] = copy.deepcopy(self.before['days'])
        self.after['days']['mon'].reverse()
        self.assertEqual(self.problems(said), [], 'the second of three is still the second')
        self.after['days']['mon'].insert(0, {'id': '00000009-0000-4000-8000-000000000000'})
        self.refused('mon-2 (00000002) is approved', 'in its place', answered=said)

    def test_an_answered_option_leaves_only_when_he_rejected_an_off_day_one(self):
        self.after['head_start']['dropped'] = [{'id': o['id'], 'reason': 'he refused it on this board'} for *_, o in ic.board_raw(self.before)]
        self.after['offdays']['tue'].pop(0)
        self.assertEqual(self.problems({'off:tue:rugby': 'rejected'}), [])
        self.refused('off-tue-rugby is gone, and he has answered it (approved)', answered={'off:tue:rugby': 'approved'})
        self.after['offdays']['tue'] = copy.deepcopy(self.before['offdays']['tue'])
        self.after['days']['mon'].pop()
        self.refused('mon-3 (00000003) is gone, and he has answered it (rejected)', 'in its place', answered={f'idea:{self.before["days"]["mon"][2]["id"]}': 'rejected'})

    def test_the_good_news_is_found_in_its_own_week(self):
        good = self.after['offdays']['sat'][0]
        for change in ({'stories': good['stories'][:3], 'stories_short': 'only three were good enough'}, {'stories_due': '2026-12-02'}, {'stories_due': 'soon'}, {'stories': None}):
            self.after['offdays']['sat'] = [dict(good, **change)]
            self.refused("does not hold this week's stories")
        self.after['offdays']['sat'] = [dict(good, stories_due='2026-12-03')]
        self.assertEqual(self.problems(), [], 'a run by hand may find them from two days before its Saturday')
        self.after['offdays']['sat'] = []
        self.refused("weekly good news is not on the board")
        self.before['head_start']['left'] = ['humour']
        self.assertEqual(self.problems(), [], 'a head start that left no good news asks for none')

    def test_the_good_news_is_read_exactly_as_the_live_board_reads_it(self):
        # A week this check passed and the board did not read as built would be started again from nothing by the next firing.
        view = (ROOT / 'apps' / 'control-plane' / 'api' / 'board' / '_viewExtras.ts').read_text(encoding='utf-8')
        self.assertEqual(int(re.search(r'EARLY_RUN_DAYS = (\d+)', view)[1]), bf.EARLY_RUN_DAYS)
        items = int(re.search(r'GOOD_NEWS_FORMAT = \{[^}]*items: (\d+)', view)[1])
        good = {'weekly': 'good_news', 'stories': [{}] * items, 'stories_due': bf.goodnews_from(WEEK)}
        self.assertTrue(bf.goodnews_in(WEEK, good))
        monday = sg.dt.date.fromisoformat(WEEK)
        self.assertTrue(sg.stories_fresh(monday, good))
        self.assertFalse(sg.stories_fresh(monday, dict(good, stories=[{}] * (items - 1))))
        self.assertFalse(sg.stories_fresh(monday, dict(good, stories_due='2026-12-02')))
        self.assertFalse(bf.goodnews_in(WEEK, dict(good, stories=[{}] * (items - 1))))
        self.assertEqual(bf.goodnews_from('2027-01-04'), '2026-12-24')

    def test_a_good_news_he_answered_takes_its_stories_and_keeps_its_words(self):
        good = self.after['offdays']['sat'][0]
        self.before['offdays']['sat'] = [dict(good, stories=[], stories_due='2026-12-05')]
        self.assertEqual(self.problems({'off:sat:goodnews': 'approved'}), [])
        good['copy'] = 'Other words.'
        self.assertEqual(self.problems(), [])
        self.refused('off-sat-goodnews is approved', 'with its stories beside them', answered={'off:sat:goodnews': 'approved'})

    def test_a_version_that_did_not_finish_says_so(self):
        for mark in (None, {}, dict(MARK), dict(MARK, finished_on='yes'), dict(MARK, finished_on='2026-02-30')):
            self.after['head_start'] = mark
            self.refused('finished_on is not a date')

    def test_no_line_carries_an_idea(self):
        self.after['days'] = {'mon': [], 'wed': []}
        self.after['offdays'] = {'tue': [], 'sat': []}
        said = ' '.join(self.problems())
        for *_, o in ic.board_raw(self.before):
            for words in (o.get('story'), o.get('copy'), o.get('hook'), o.get('fact')):
                if words:
                    self.assertNotIn(words, said)


class TheWholeGate(Weeks):
    """The Sunday gate itself on the real week, finished from the same week made early."""

    def setUp(self):
        super().setUp()
        self.done = self.week('done')
        self.before = self.tmp / 'before.json'
        shutil.copy(KEPT / 'early' / f'{WEEK}-week' / 'ideas.json', self.before)

    def gate(self, status=None):
        path = self.tmp / 'status.json'
        path.write_text(json.dumps({'status': status or {}}), encoding='utf-8')
        return bf.head_start_gate(WEEK, self.before, [path], plans=self.done)

    def test_a_week_finished_from_a_head_start_passes_the_sunday_gate(self):
        got = self.gate()
        self.assertEqual(got['problems'], [])
        self.assertEqual((got['counts']['gone'], got['counts']['changed'], got['counts']['added']), (0, 0, 5))
        self.assertEqual(bf.gate(WEEK, plans=self.done)[0], [], 'and the gate every other week meets')

    def test_what_the_gate_refuses_is_refused_here_too(self):
        ideas = read(self.done)
        ideas['offdays']['tue'][0].pop('trend')
        ideas['head_start']['changed'] = [{'id': ideas['offdays']['tue'][0]['id'], 'what': 'took its trend off'}]
        write(self.done, ideas)
        self.assertEqual([p.split(' has ')[0] for p in self.gate()['problems']], [f'trend: off-tue-{ideas["offdays"]["tue"][0]["id"]}'])

    def test_an_option_the_run_added_never_passes_unread(self):
        ideas = read(self.done)
        new = dict(copy.deepcopy(ideas['offdays']['thu'][0]), id='brandnew')
        new.pop('story_score')
        ideas['offdays']['thu'].append(new)
        write(self.done, ideas)
        self.assertTrue(any('off-thu-brandnew has no story score' in p for p in self.gate()['problems']))

    def test_a_line_about_an_option_he_answered_is_reported_and_never_failed(self):
        ideas, was = read(self.done), json.loads(self.before.read_text(encoding='utf-8'))
        oid = ideas['offdays']['tue'][0]['id']
        for board in (ideas, was):
            next(o for o in board['offdays']['tue'] if o['id'] == oid).pop('aim')
        write(self.done, ideas)
        self.before.write_text(json.dumps(was), encoding='utf-8')
        got = self.gate({f'off:tue:{oid}': 'approved'})
        self.assertEqual(got['problems'], [])
        self.assertTrue(any(line.startswith(f'aim: off-tue-{oid}') for line in got['his']))
        self.assertTrue(self.gate({f'off:tue:{oid}': 'open'})['problems'], 'open, it is the run\'s to put right')

    def test_what_it_writes_is_read_by_the_steps_after_it(self):
        # The humour resume takes a week held for unread lines alone, and the re-gather a short hero day, both from gate.txt.
        def gate_txt(day, group, floor):
            ideas = read(self.week('done'))
            o = ideas[group][day][-1]  # the last of its day, where an option under its floor stands
            o['story_score'] = dict(o['story_score'], floors_failed=[floor], floored=True)
            write(self.done, ideas)
            status = self.tmp / 'status.json'
            status.write_text(json.dumps({'status': {}}), encoding='utf-8')
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(bf.main(['head-start', WEEK, '--before', str(self.before), '--status', str(status), '--plans', str(self.done)]), 1)
            return out.getvalue()
        unread = gate_txt('tue', 'offdays', "a meme's humour reads as supported (not read)")
        self.assertEqual(hr.held_for_reads(unread), 1)
        self.assertEqual(regather.short_days(unread), [])
        failed = gate_txt('mon', 'days', 'a hero holds at least three documented whys before he picks')
        self.assertIsNone(hr.held_for_reads(failed))
        self.assertEqual(regather.short_days(failed), ['mon'])

    def test_a_status_that_could_not_be_read_is_never_a_pass(self):
        path = self.tmp / 'status.json'
        path.write_text(json.dumps({'error': 'the engine did not answer'}), encoding='utf-8')
        with contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(bf.main(['head-start', WEEK, '--before', str(self.before), '--status', str(path), '--plans', str(self.done)]), 2)
        self.assertIn('could not read the week', err.getvalue())


@unittest.skipIf(os.name == 'nt', 'the job runs on Linux, in bash')
class TheGuard(unittest.TestCase):
    """The workflow's own first step, run as it is written, with sunday_ideas.py and humour_resume.py answering from here."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        text = (ROOT / '.github' / 'workflows' / 'sunday-ideas.yml').read_text(encoding='utf-8')
        step = next(b for b in re.split(r'\n      - ', text) if '\n        id: guard\n' in b)
        (self.tmp / 'guard.sh').write_text(textwrap.dedent(step.split('        run: |\n', 1)[1]), encoding='utf-8')

    def guard(self, built='false', head='false', held='false', **env):
        """({output: value}, the public log) of one firing."""
        stub = self.tmp / 'python3'
        stub.write_text(f"""#!/bin/sh
echo "$2" >> "{self.tmp}/asked"
case "$1 $2" in
  "scripts/sunday_ideas.py week") echo {WEEK} ;;
  "scripts/sunday_ideas.py built") echo built={built} ;;
  "scripts/sunday_ideas.py head-start") echo head_start={head} ;;
  "scripts/post-pack/humour_resume.py {WEEK}") echo held={held} ;;
  *) exit 9 ;;
esac
""", encoding='utf-8')
        stub.chmod(0o755)
        out = self.tmp / 'output'
        out.write_text('', encoding='utf-8')
        got = subprocess.run(['bash', '-e', str(self.tmp / 'guard.sh')], capture_output=True, text=True, env={
            **os.environ, 'PATH': f'{self.tmp}{os.pathsep}{os.environ["PATH"]}', 'GITHUB_OUTPUT': str(out), 'WEEK': '', 'FORCE': '', 'DAYS': '', **env})
        self.assertEqual(got.returncode, 0, got.stderr)
        rows = [line.split('=', 1) for line in out.read_text(encoding='utf-8').splitlines()]
        self.assertEqual(len(rows), len(dict(rows)), 'no output is written twice')
        return dict(rows), got.stdout

    def test_an_unfinished_head_start_starts_the_run_and_is_named(self):
        got, log = self.guard(head='true')
        self.assertEqual(got, {'monday': WEEK, 'days': '', 'head_start': 'true', 'go': 'true'})
        self.assertIn('This run finishes it', log)
        self.assertEqual(self.guard(head='true', FORCE='true')[0], got, 'force never starts it again from nothing')

    def test_one_finished_but_for_its_last_reads_is_only_read(self):
        self.assertEqual(self.guard(head='true', held='true')[0], {'monday': WEEK, 'days': '', 'head_start': 'true', 'held': 'true', 'go': 'false'})

    def test_one_started_by_hand_too_soon_spends_nothing(self):
        got, log = self.guard(head='early')
        self.assertEqual((got['go'], got['head_start']), ('false', 'early'))
        self.assertIn('Nothing was started', log)
        self.assertEqual(self.guard(head='early', FORCE='true')[0]['go'], 'false')

    def test_some_days_again_is_that_re_run_whatever_the_week_carries(self):
        got, _ = self.guard(head='true', DAYS='tue,thu')
        self.assertEqual((got['head_start'], got['days'], got['go']), ('false', 'tue,thu', 'true'))
        self.assertNotIn('head-start', (self.tmp / 'asked').read_text(encoding='utf-8'))

    def test_a_week_with_no_head_start_is_decided_as_before(self):
        for given, go, held in (({}, 'true', None), ({'built': 'true'}, 'false', None), ({'built': 'true', 'FORCE': 'true'}, 'true', None),
                                ({'held': 'true'}, 'false', 'true'), ({'held': 'true', 'FORCE': 'true'}, 'true', None)):
            got, log = self.guard(**given)
            self.assertEqual((got['go'], got.get('held'), got['head_start']), (go, held, 'false'), str(given))
            self.assertNotIn('head start', log)


@unittest.skipIf(os.name == 'nt', 'the job runs on Linux, in bash')
class FromMainToTheLiveBoard(Weeks):
    """The job's own steps in a throwaway repository: main carries a head start, a run finishes it (or loses an option), and
    only a version the gate passed reaches offday-revise/<Monday>, the branch the live board reads before main."""
    FILE = f'docs/plans/{WEEK}-week/ideas.json'
    BRANCH = f'offday-revise/{WEEK}'

    def setUp(self):
        super().setUp()
        self.repo, self.temp = self.tmp / 'job', self.tmp / 'runner'
        self.temp.mkdir()
        (self.tmp / 'bin').mkdir()
        # board_feed.py reads the status from the live board, so that one command answers from a file; the rest run as they are.
        stub = self.tmp / 'bin' / 'python3'
        stub.write_text(f"""#!/bin/sh
case "$2" in
  status) [ -f "{self.tmp}/answers.json" ] && cp "{self.tmp}/answers.json" "$5" ;;
  head-start) shift; exec "{sys.executable}" "{ROOT}/scripts/post-pack/board_feed.py" "$@" --plans docs/plans ;;
  *) exit 9 ;;
esac
""", encoding='utf-8')
        stub.chmod(0o755)
        self.he_answered({})
        self.git('init', '-q', '--bare', '-b', 'main', str(self.tmp / 'origin.git'), at=self.tmp)
        self.git('clone', '-q', str(self.tmp / 'origin.git'), str(self.repo), at=self.tmp)
        self.git('switch', '-q', '-C', 'main')
        self.take('early')
        self.commit('The week made early')
        self.git('push', '-q', 'origin', 'main')

    def git(self, *args, at=None):
        return subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', *args], cwd=at or self.repo, check=True, capture_output=True, text=True).stdout

    def bash(self, script, *args, **env):
        return subprocess.run(['bash', str(ROOT / script), *args], cwd=self.repo, capture_output=True, text=True, env={
            **os.environ, 'PATH': f'{self.tmp / "bin"}{os.pathsep}{os.environ["PATH"]}', 'MONDAY': WEEK, 'DAYS': '', 'HEAD_START': 'true', 'RUNNER_TEMP': str(self.temp),
            'GITHUB_OUTPUT': str(self.temp / 'output'), 'GIT_AUTHOR_NAME': 't', 'GIT_AUTHOR_EMAIL': 't@t', 'GIT_COMMITTER_NAME': 't', 'GIT_COMMITTER_EMAIL': 't@t', **env})

    def he_answered(self, status):
        (self.tmp / 'answers.json').write_text(json.dumps({'status': status}), encoding='utf-8')

    def take(self, which):
        folder = self.repo / 'docs' / 'plans' / f'{WEEK}-week'
        shutil.rmtree(folder, ignore_errors=True)
        shutil.copytree(KEPT / which / f'{WEEK}-week', folder)

    def ideas(self, change=None):
        got = json.loads((self.repo / self.FILE).read_text(encoding='utf-8'))
        if change:
            change(got)
            (self.repo / self.FILE).write_text(json.dumps(got, ensure_ascii=False, indent=1), encoding='utf-8')
        return got

    def commit(self, words):
        self.git('add', '--', 'docs')
        self.git('commit', '-q', '-m', words)

    def job(self, change=None):
        """The steps before and after the Claude step: (gate passed, the public log)."""
        begun = self.bash('scripts/head_start_before.sh', WEEK, 'false')
        self.assertEqual(begun.returncode, 0, begun.stderr)
        shown = json.loads((self.temp / 'ideas-before.json').read_text(encoding='utf-8'))
        self.take('done')
        words = {o['id']: o for *_, o in ic.board_raw(shown)}
        # A run keeps the words it found, which an Improve may have changed since the head start was made.
        self.ideas(lambda d: [o.update({k: v for k, v in words[o['id']].items() if k not in bf.RUN_READS}) for *_, o in ic.board_raw(d) if o['id'] in words])
        if change:
            self.ideas(change)
        (self.temp / 'output').unlink(missing_ok=True)
        gate = self.bash('scripts/post-pack/ideas_gate.sh')
        self.assertEqual(gate.returncode, 0, gate.stderr)
        self.commit('The run')
        passed = 'passed=true' in (self.temp / 'output').read_text(encoding='utf-8')
        if passed:
            kept = self.bash('scripts/week_branch_keep.sh', WEEK, self.git('rev-parse', 'HEAD').strip())
            self.assertEqual(kept.returncode, 0, kept.stderr)
        return passed, begun.stdout + begun.stderr + gate.stdout + gate.stderr

    def live(self):
        """The week as the live board reads it: its branch before main."""
        self.git('fetch', '-q', 'origin')
        for ref in (f'origin/{self.BRANCH}', 'origin/main'):
            got = subprocess.run(['git', 'show', f'{ref}:{self.FILE}'], cwd=self.repo, capture_output=True, text=True)
            if got.returncode == 0:
                return json.loads(got.stdout)

    def test_a_finished_week_lands_on_the_live_board_and_is_built(self):
        self.git('fetch', '-q', 'origin')
        self.assertEqual(si.head_start(WEEK, self.repo)['made_on'], MARK['made_on'], 'until then its run has it to finish')
        passed, log = self.job()
        self.assertTrue(passed, log)
        self.assertEqual(self.live()['head_start']['finished_on'], '2026-12-05')
        self.assertEqual({o['id'] for *_, o in ic.board_raw(json.loads((self.temp / 'ideas-before.json').read_text(encoding='utf-8')))} - {o['id'] for *_, o in ic.board_raw(self.live())}, set())
        self.git('checkout', '-q', 'origin/main')
        self.assertIsNone(si.head_start(WEEK, self.repo), 'finished on its branch, before main has it')

    def test_a_version_that_lost_an_option_never_reaches_the_live_board(self):
        on_main = self.live()
        passed, log = self.job(lambda d: d['offdays']['thu'].pop())
        self.assertFalse(passed)
        self.assertIn('::error::The gate refused', log)
        self.assertRegex(log, r'head start: \d+ option\(s\) on it, \d+ kept \(0 of them put right\), 0 dropped with a reason, 1 gone without one; 5 added')
        self.assertEqual(self.live(), on_main, 'the head start stays on the board as it was')
        self.git('checkout', '-q', 'origin/main')
        self.assertIsNotNone(si.head_start(WEEK, self.repo), 'and the next firing has it to finish')

    def test_the_public_log_names_no_idea(self):
        _, log = self.job(lambda d: d['offdays']['thu'].pop())
        self.assertTrue(log)
        for *_, o in ic.board_raw(self.ideas()):
            for words in (o['id'], o.get('hook'), o.get('copy'), (o.get('source') or {}).get('url')):
                if words:
                    self.assertNotIn(words, log)

    def test_his_improve_on_the_weeks_branch_is_what_the_run_starts_from(self):
        self.git('switch', '-q', '-c', self.BRANCH)
        self.ideas(lambda d: d['offdays']['tue'][0].update(copy='The words he asked for.'))
        self.commit('His Improve')
        self.git('push', '-q', 'origin', self.BRANCH)
        self.git('switch', '-q', 'main')
        self.he_answered({f'off:tue:{self.ideas()["offdays"]["tue"][0]["id"]}': 'revised'})
        passed, log = self.job()
        self.assertTrue(passed, log)
        live = self.live()
        self.assertIn('The words he asked for.', [o.get('copy') for o in live['offdays']['tue']])
        self.assertEqual(live['head_start']['finished_on'], '2026-12-05')
        self.git('update-ref', f'refs/remotes/origin/{self.BRANCH}', 'refs/remotes/origin/main')
        self.assertIsNone(si.head_start(WEEK, self.repo), "the run's own last step, whose copy of the branch is from before it began")

    def test_a_branch_that_does_not_merge_stops_the_run_before_it_spends(self):
        self.git('switch', '-q', '-c', self.BRANCH)
        self.ideas(lambda d: d.update(checked_on='one'))
        self.commit('One')
        self.git('push', '-q', 'origin', self.BRANCH)
        self.git('switch', '-q', 'main')
        self.ideas(lambda d: d.update(checked_on='another'))
        self.commit('Another')
        got = self.bash('scripts/head_start_before.sh', WEEK, 'false')
        self.assertEqual(got.returncode, 1)
        self.assertIn('::error::', got.stdout)
        self.assertFalse((self.temp / 'ideas-before.json').exists())
        self.assertEqual(self.git('status', '--porcelain', '--untracked-files=no').strip(), '')

    def test_an_answer_given_while_the_run_worked_is_read_before_the_gate_decides(self):
        first = self.ideas()['offdays']['thu'][0]

        def change(d):
            d['offdays']['thu'] = [dict(o, copy='Put right.') if o['id'] == first['id'] else o for o in d['offdays']['thu']]
            d['head_start']['changed'] = [{'id': first['id'], 'what': 'the firm corrected its figure'}]
            self.he_answered({f'off:thu:{first["id"]}': 'approved'})  # after the run began, before the gate
        self.assertFalse(self.job(change)[0], 'he answered the words he saw')

    def test_no_read_of_his_answers_is_no_pass(self):
        self.assertFalse(self.job(lambda _d: (self.tmp / 'answers.json').unlink())[0])


@unittest.skipIf(os.name == 'nt', 'the job runs on Linux, in bash')
class AnImproveBesideARefusedRun(unittest.TestCase):
    """His Improve on an off-day option (offday-revise.yml) starts from what the live board shows him, and lands where it reads."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.git('init', '-q', '-b', 'main')
        self.commit('a', 'a')
        text = (ROOT / '.github' / 'workflows' / 'offday-revise.yml').read_text(encoding='utf-8')
        step = next(b for b in re.split(r'\n      - ', text) if '\n        id: ref\n' in b)
        self.script = textwrap.dedent(step.split('        run: |\n', 1)[1])

    def git(self, *args):
        return subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', *args], cwd=self.tmp, check=True, capture_output=True, text=True).stdout

    def commit(self, path, text):
        (self.tmp / path).parent.mkdir(parents=True, exist_ok=True)
        (self.tmp / path).write_text(text, encoding='utf-8')
        self.git('add', '-A')
        self.git('commit', '-q', '-m', text)

    def on_branch(self, name, text):
        self.git('switch', '-q', '-c', 'run', 'main')
        self.commit(f'docs/plans/{WEEK}-week/ideas.json', text)
        self.git('update-ref', f'refs/remotes/origin/{name}', 'HEAD')
        self.git('switch', '-q', 'main')
        self.git('branch', '-q', '-D', 'run')

    def starts_from(self):
        """(the ideas.json it revises, the branch it lands on)."""
        self.git('update-ref', 'refs/remotes/origin/main', 'main')
        out = self.tmp / '.git' / 'output'
        got = subprocess.run(['bash', '-e', '-c', self.script], cwd=self.tmp, capture_output=True, text=True, env={**os.environ, 'WEEK': WEEK, 'GITHUB_OUTPUT': str(out)})
        self.assertEqual(got.returncode, 0, got.stdout + got.stderr)
        found = (self.tmp / 'docs' / 'plans' / f'{WEEK}-week' / 'ideas.json').read_text(encoding='utf-8')
        return found, out.read_text(encoding='utf-8').splitlines()[-1]

    def test_a_week_on_main_is_revised_as_he_sees_it_whatever_a_refused_run_left(self):
        self.commit(f'docs/plans/{WEEK}-week/ideas.json', 'the head start')
        self.on_branch(f'sunday-ideas/{WEEK}-1', 'the version the gate refused')
        self.assertEqual(self.starts_from(), ('the head start', f'to=offday-revise/{WEEK}'))

    def test_the_weeks_own_branch_comes_first(self):
        self.commit(f'docs/plans/{WEEK}-week/ideas.json', 'the head start')
        self.on_branch(f'offday-revise/{WEEK}', 'finished')
        self.on_branch(f'sunday-ideas/{WEEK}-1', 'the version the gate refused')
        self.assertEqual(self.starts_from(), ('finished', f'to=offday-revise/{WEEK}'))

    def test_a_week_main_does_not_hold_is_revised_where_its_run_left_it(self):
        self.on_branch(f'sunday-ideas/{WEEK}-1', 'the only version')
        self.assertEqual(self.starts_from(), ('the only version', f'to=sunday-ideas/{WEEK}-1'))


if __name__ == '__main__':
    unittest.main()
