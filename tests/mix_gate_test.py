"""The curation mix on the Sunday board: the gate's 'mix' lines and the shortlist that fills the hero slots by the shares.

Ruling (Krish, 2026-12-04): sliders replace the bans; the reader is business leaders broadly, and one curation mix of
bucket shares, set by him and versioned, steers every stage.

Every option and mix here is invented. No engine is called: the mix reads go through fakes."""
import importlib.util
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts' / 'post-pack'))
import curation  # noqa: E402
import idea_checks as ic  # noqa: E402
import mix_gate  # noqa: E402

WEEK = mix_gate.FROM            # the mix's first board: the gate compares the week from here
BEFORE = '2026-11-30'           # a board made before the mix: never re-judged
TOL = curation.CONFIG['selection']['tolerance_slots']


def mix_with(version=3, **shares):
    """A mix Krish saved: the defaults with these shares moved, total kept at 100 by the caller."""
    m = curation.default_mix()
    m['shares'] = dict(m['shares'], **shares)
    m.update(version=version, decided_by='Krish', source='engine')
    return m


def opt(oid, bucket, **more):
    """A hero option carrying a current tag, so the test reads the gate and not the classifier."""
    return dict({'id': oid, 'title': f'option {oid}', 'curation': {'bucket': bucket, 'sectors': [], 'rev': curation.REV}}, **more)


def board(buckets_by_day):
    return {'days': {day: [opt(f'{day}{n}', b) for n, b in enumerate(bs, 1)] for day, bs in buckets_by_day.items()}}


def board_of(mix, n_per_day=4):
    """A board whose 12 hero options hold exactly the mix's whole-slot shares."""
    want = curation.allocate(mix['shares'], 3 * n_per_day)
    flat = [b for b in curation.BUCKET_IDS for _ in range(want[b])]
    days = {}
    for i, day in enumerate(mix_gate.HERO_DAYS):
        days[day] = flat[i * n_per_day:(i + 1) * n_per_day]
    return board(days)


class Findings(unittest.TestCase):
    def setUp(self):
        self.mix = mix_with()

    def test_a_board_that_holds_the_shares_passes(self):
        self.assertEqual(mix_gate.findings(board_of(self.mix), WEEK, self.mix), [])

    def test_a_bucket_over_its_share_is_named_with_how_many_and_its_options(self):
        ideas = board({'mon': ['capabilities'] * 4, 'wed': ['capabilities'] * 4, 'fri': ['capabilities'] * 4})
        lines = [f['line'] for f in mix_gate.findings(ideas, WEEK, self.mix)]
        want = curation.allocate(self.mix['shares'], 12)
        over = [l for l in lines if '(capabilities)' in l]
        self.assertEqual(len(over), 1)
        self.assertIn(f'has 12 of the week\'s 12 hero options and the curation mix version 3 wants {want["capabilities"]}', over[0])
        self.assertIn(f'over by {12 - want["capabilities"]}', over[0])
        self.assertIn('[mon-1, mon-2, mon-3, mon-4, wed-1', over[0])
        short = [l for l in lines if '(economics)' in l]
        self.assertEqual(len(short), 1)
        self.assertIn(f'short by {want["economics"]}', short[0])
        self.assertIn('add options in Economics & macro', short[0])
        self.assertTrue(all(f['code'] == 'mix' for f in mix_gate.findings(ideas, WEEK, self.mix)))

    def test_a_bucket_within_tolerance_is_not_a_finding(self):
        ideas = board_of(self.mix)
        # Move one option from one bucket to another: each is one slot off, inside tolerance_slots.
        ideas['days']['fri'][-1] = opt('fri4', 'policy' if TOL >= 1 else 'economics')
        self.assertEqual(mix_gate.findings(ideas, WEEK, self.mix), [])

    def test_his_slider_moves_what_is_short(self):
        # Krish slides policy up from 0: a board with no policy option is short by what he gave it.
        slid = mix_with(version=4, policy=20, capabilities=0, trends=0)
        lines = [f['line'] for f in mix_gate.findings(board_of(self.mix), WEEK, slid)]
        want = curation.allocate(slid['shares'], 12)['policy']
        self.assertTrue(any('(policy) has 0 of' in l and f'short by {want}' in l and 'version 4' in l for l in lines), lines)
        self.assertEqual(mix_gate.short_buckets(lines).get('policy'), want)

    def test_options_with_no_bucket_past_tolerance_are_named(self):
        ideas = board_of(self.mix)
        for o in ideas['days']['mon']:
            o['curation'] = {'bucket': None, 'sectors': [], 'rev': curation.REV}
        lines = [f['line'] for f in mix_gate.findings(ideas, WEEK, self.mix)]
        self.assertTrue(any(l.startswith('mix: 4 of the week\'s 12 hero options carry no bucket') and '[mon-1, mon-2, mon-3, mon-4]' in l
                            for l in lines), lines)

    def test_a_board_before_the_mix_is_never_re_judged(self):
        ideas = board({'mon': ['capabilities'] * 4, 'wed': ['capabilities'] * 4, 'fri': ['capabilities'] * 4})
        self.assertEqual(mix_gate.findings(ideas, BEFORE, self.mix), [])
        self.assertEqual(mix_gate.findings(ideas, None, self.mix), [])

    def test_an_unread_mix_is_said_and_never_passed_as_his(self):
        unread = dict(curation.default_mix(), source='unread')
        lines = [f['line'] for f in mix_gate.findings(board_of(unread), WEEK, unread)]
        self.assertEqual(len(lines), 1)
        self.assertIn('could not be read', lines[0])
        self.assertIn('not the mix Krish set', lines[0])
        # No mix at all is read as unread too.
        self.assertTrue(any('could not be read' in f['line'] for f in mix_gate.findings(board_of(unread), WEEK, None)))

    def test_his_own_options_the_weekly_series_and_recordings_are_never_counted(self):
        ideas = board_of(self.mix)
        ideas['days']['mon'] += [opt('tick', 'capabilities', from_inspiration=True),
                                 opt('said', 'capabilities', source_kind='his'),
                                 opt('wk', 'capabilities', weekly=True),
                                 opt('rec', 'capabilities', kind='recorded')]
        self.assertEqual(mix_gate.findings(ideas, WEEK, self.mix), [])
        self.assertEqual(len(mix_gate.hero_options(ideas)), 12)

    def test_off_days_are_not_hero_options(self):
        ideas = board_of(self.mix)
        ideas['days']['tue'] = [opt('t1', 'capabilities'), opt('t2', 'capabilities')]
        self.assertEqual(len(mix_gate.hero_options(ideas)), 12)

    def test_an_option_is_tagged_from_its_words_when_it_carries_no_tag(self):
        ideas = {'days': {'mon': [{'id': 'm1', 'title': 'OpenAI launches GPT-6 with a new reasoning model',
                                   'story': 'The release adds voice mode and a bigger context window.'}]}}
        self.assertEqual(mix_gate.gap(ideas, self.mix)['by_ref'], {'mon-1': 'capabilities'})

    def test_the_gate_reads_mix_as_a_failing_code_and_idea_checks_does_not(self):
        import board_feed
        self.assertIn('mix', board_feed.GATE_CODES)
        self.assertNotIn('mix', ic.GATE_CODES)
        self.assertEqual(mix_gate.CODE, 'mix')


class ShortBuckets(unittest.TestCase):
    def test_reads_only_the_short_lines(self):
        lines = ["mix: Economics & macro (economics) has 0 of the week's 12 hero options and the curation mix version 3 wants 3, short by 3 (more than 1 away); add options in Economics & macro",
                 "mix: Capabilities, models & tools (capabilities) has 6 of the week's 12 hero options and the curation mix version 3 wants 1, over by 5 (more than 1 away); swap one for a bucket that is short [mon-1]",
                 "mix: 3 of the week's 12 hero options carry no bucket, so they fill no share; give each a story one of the mix's buckets reads [fri-1]",
                 'story: mon carries 1 option(s) that pass every floor']
        self.assertEqual(mix_gate.short_buckets(lines), {'economics': 3})
        self.assertEqual(mix_gate.short_buckets([]), {})
        self.assertEqual(mix_gate.short_buckets(None), {})


class WeekMix(unittest.TestCase):
    def test_the_stamp_in_sources_wins_and_the_engine_is_not_asked(self):
        stamped = mix_gate.stamp(mix_with(version=7))
        asked = []
        got = mix_gate.week_mix({'curation_mix': stamped}, reader=lambda: asked.append(1) or mix_with(version=8))
        self.assertEqual((got['version'], got['source'], asked), (7, 'engine', []))

    def test_no_stamp_asks_the_reader(self):
        got = mix_gate.week_mix({}, reader=lambda: mix_with(version=8))
        self.assertEqual(got['version'], 8)

    def test_a_reader_with_no_mix_gives_the_defaults_said_as_unread(self):
        got = mix_gate.week_mix({}, reader=lambda: {'nothing': True})
        self.assertEqual((got['version'], got['source'], got['decided_by']), (0, 'unread', 'default'))

    def test_an_unread_stamp_stays_unread(self):
        got = mix_gate.week_mix({'curation_mix': mix_gate.stamp(dict(curation.default_mix(), source='unread'))})
        self.assertEqual(got['source'], 'unread')

    def test_read_via_takes_the_engine_answer(self):
        seen = []
        got = mix_gate.read_via(lambda path: seen.append(path) or {'ok': True, 'mix': mix_with(version=5)})
        self.assertEqual(seen, ['/api/board/mix?venture=publication'])
        self.assertEqual((got['version'], got['source']), (5, 'engine'))

    def test_read_via_says_a_failed_read_as_unread(self):
        def boom(_path):
            raise OSError('the engine did not answer')
        for get in (boom, lambda _p: {'ok': False}, lambda _p: None):
            got = mix_gate.read_via(get)
            self.assertEqual((got['source'], got['version']), ('unread', 0))

    def test_the_stamp_keeps_the_version_who_decided_and_the_source(self):
        s = mix_gate.stamp(mix_with(version=6))
        self.assertEqual((s['version'], s['decided_by'], s['source'], s['rev']), (6, 'Krish', 'engine', curation.REV))
        self.assertEqual(set(s['shares']), set(curation.BUCKET_IDS))
        self.assertEqual(mix_gate.label(s), 'curation mix version 6')
        self.assertEqual(mix_gate.label(curation.default_mix()), 'curation mix version 0 (the defaults)')


class Shortlist(unittest.TestCase):
    def cands(self):
        out = []
        for b in curation.BUCKET_IDS:
            for day in mix_gate.HERO_DAYS:
                for k in range(3):
                    out.append({'id': f'{b}-{day}-{k}', 'day': day, 'bucket': b, 'sectors': [], 'score': 50 + k})
        return out

    def test_fills_the_week_by_the_shares(self):
        mix = mix_with()
        out = mix_gate.shortlist(self.cands(), mix)
        self.assertEqual(out['short'], 0)
        self.assertEqual(out['want'], curation.allocate(mix['shares'], 12))
        self.assertEqual({b: n for b, n in out['got'].items() if n}, {b: n for b, n in out['want'].items() if n})
        self.assertEqual({d: len(ids) for d, ids in out['days'].items()}, {'mon': 4, 'wed': 4, 'fri': 4})

    def test_a_bucket_at_0_never_fills_a_slot(self):
        out = mix_gate.shortlist(self.cands(), mix_with())
        self.assertEqual(out['got'].get('policy', 0), 0)
        self.assertFalse(any(i.startswith('policy-') for ids in out['days'].values() for i in ids))

    def test_his_slider_brings_a_bucket_in(self):
        out = mix_gate.shortlist(self.cands(), mix_with(version=4, policy=20, capabilities=0, trends=0))
        self.assertGreater(out['got'].get('policy', 0), 0)
        self.assertEqual(out['got'].get('capabilities', 0), 0)

    def test_inside_a_bucket_the_higher_score_goes_first(self):
        only = mix_with(economics=100, investors=0, leaders=0, practical=0, capabilities=0, trends=0, creativity=0, policy=0)
        out = mix_gate.shortlist(self.cands(), only, {'mon': 2})
        self.assertEqual(out['days']['mon'], ['economics-mon-2', 'economics-mon-1'])

    def test_too_few_candidates_is_said_as_short(self):
        out = mix_gate.shortlist([{'id': 'a', 'day': 'mon', 'bucket': 'economics', 'score': 1}], mix_with())
        self.assertEqual(out['short'], 11)

    def test_a_candidate_with_no_bucket_is_tagged_from_its_words(self):
        c = [{'id': 'x', 'day': 'mon', 'title': 'Fed warns AI capex boom is propping up GDP growth',
              'story': 'Economists say data centre spending added half a point to growth this quarter.', 'score': 1}]
        out = mix_gate.shortlist(c, mix_with(), {'mon': 1})
        self.assertEqual((out['days']['mon'], out['got']['economics']), (['x'], 1))


class Cli(unittest.TestCase):
    def test_check_prints_the_lines_and_fails_on_them(self):
        import contextlib, io, json, tempfile
        mix = mix_with()
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d)
            (p / 'ideas.json').write_text(json.dumps(board({'mon': ['capabilities'] * 4, 'wed': ['capabilities'] * 4,
                                                             'fri': ['capabilities'] * 4})))
            (p / 'sources.json').write_text(json.dumps({'curation_mix': mix_gate.stamp(mix)}))
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = mix_gate.main(['check', WEEK, '--ideas', str(p / 'ideas.json'), '--sources', str(p / 'sources.json')])
            self.assertEqual(code, 1)
            body = json.loads(out.getvalue())
            self.assertEqual(body['mix']['version'], 3)
            self.assertTrue(any('(capabilities)' in l for l in body['lines']))


if __name__ == '__main__':
    unittest.main()
