"""The trend gate (Ruling, Krish, 2026-11-28): every open idea, memes and carousels included, follows a dated trend."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts' / 'post-pack'))
import trend_tie  # noqa: E402

WEEK = '2026-12-14'
GOOD = {'lane': 'money', 'line': 'AI companies are buying whole languages instead of training them, and paying for it.',
        'source_url': 'https://example.com/elevenlabs-kotoba', 'date': '2026-12-02'}


def hero(i, **kw):
    return dict({'id': f'{i}0000000-aaaa', 'so_what': 'What the story means for the reader.', 'trend': dict(GOOD)}, **kw)


def board(mon=None, off=None):
    return {'days': {'mon': mon if mon is not None else [hero(1), hero(2)], 'wed': [hero(3)], 'fri': [hero(4)]},
            'offdays': off if off is not None else {'tue': [{'id': 'meme1', 'kind': 'meme', 'trend': dict(GOOD)}],
                                                    'sat': [{'id': 'goodnews', 'kind': 'good_news'}]}}


class Tie(unittest.TestCase):
    def test_a_board_that_follows_dated_trends_passes(self):
        self.assertEqual(trend_tie.trend_findings(board(), WEEK), [])

    def test_before_the_rule_nothing_is_checked(self):
        self.assertEqual(trend_tie.trend_findings(board(mon=[{'id': 'x'}]), '2026-12-07'), [])

    def test_a_hero_or_a_meme_with_no_trend_is_refused_and_good_news_is_not(self):
        got = trend_tie.trend_findings(board(mon=[hero(1), {'id': 'nolane', 'so_what': 'x'}], off={'thu': [{'id': 'meme2', 'kind': 'meme'}], 'sat': [{'id': 'goodnews', 'kind': 'good_news'}]}), WEEK)
        refs = [f['ref'] for f in got]
        self.assertIn('mon-2 (nolane)', refs)
        self.assertIn('off-thu-meme2', refs)
        self.assertNotIn('off-sat-goodnews', refs)
        self.assertTrue(all(f['code'] == 'trend' for f in got))

    def test_an_old_or_future_trend_a_made_up_lane_or_a_repeated_so_what_is_refused(self):
        cases = {'date': '2026-11-01', 'lane': 'vibes', 'source_url': 'http://insecure.example', 'line': 'too short'}
        for k, v in cases.items():
            t = dict(GOOD, **{k: v})
            self.assertTrue(trend_tie.problems({'trend': t}, WEEK), k)
        self.assertTrue(trend_tie.problems({'trend': dict(GOOD, date='2026-12-20')}, WEEK), 'after the week starts')
        same = hero(9, so_what=GOOD['line'])
        self.assertTrue(any('so_what' in p for p in trend_tie.problems(same, WEEK)))

    def test_his_own_ideas_are_never_checked(self):
        mine = [{'id': 'his1', 'source_kind': 'his'}, {'id': 'tick1', 'from_inspiration': True}]
        self.assertEqual(trend_tie.trend_findings(board(mon=mine), WEEK), [])


if __name__ == '__main__':
    unittest.main()


FULL = {'status': 'ok', 'scope': 'full', 'run_id': 'run-1', 'reported_at': '2026-12-03T06:00:00Z', 'reading': {
    'as_of': '2026-12-01',
    'domains': [{'domain': 'money_power', 'observations': 41, 'momentum': 0.4, 'summary': 'Spend is moving to inference.'}],
    'movers': [{'key': 'nvidia', 'domain': 'money_power', 'direction': 'up', 'momentum': 1.2, 'note': 'Guidance raised.'}],
    'series': [{'series_key': 'aa.intelligence.top', 'points': 30, 'last_observed_on': '2026-11-30', 'momentum': 0.1}],
    'calls_summary': {'open': 12, 'due': 2, 'resolved': 5, 'not_checkable': 0, 'brier': 0.18, 'baseline_brier': 0.22},
    'calls': [{'call_id': 7, 'series_key': 'aa.intelligence.top', 'claim': 'The top model will score above 70.', 'probability': 0.6, 'due_on': '2027-01-01'}]}}


class AiTrends(unittest.TestCase):
    """Plan-week reads the AI observatory's reading as momentum and counts only: never a call (Ruling, Krish, 2026-12-03)."""

    def test_a_full_reading_keeps_only_momentum_and_counts(self):
        got = trend_tie.ai_trends_counts(FULL)
        self.assertEqual(got['status'], 'ok')
        self.assertEqual(got['as_of'], '2026-12-01')
        self.assertEqual(got['domains'], [{'domain': 'money_power', 'observations': 41, 'momentum': 0.4}])
        self.assertEqual(got['movers'], [{'key': 'nvidia', 'domain': 'money_power', 'direction': 'up', 'momentum': 1.2}])
        self.assertEqual(got['calls_count'], {'open': 12, 'due': 2, 'resolved': 5, 'not_checkable': 0})
        text = repr(got)
        for leak in ('claim', 'probability', 'brier', 'summary', 'note', 'The top model', 'Guidance raised', 'Spend is moving', "'calls'"):
            self.assertNotIn(leak, text, leak)

    def test_unknown_is_said_never_an_empty_reading(self):
        self.assertEqual(trend_tie.ai_trends_counts({'status': 'none', 'reason': 'no_reading_yet'}),
                         {'status': 'none', 'reason': 'no_reading_yet'})
        self.assertEqual(trend_tie.ai_trends_counts(None)['status'], 'not_read')
        self.assertEqual(trend_tie.ai_trends_counts({'status': 'ok'})['status'], 'not_read')

    def test_the_reader_needs_a_bearer_and_reads_the_directive(self):
        calls = []
        none = trend_tie.read_ai_trends(lambda *a: calls.append(a), environ={})
        self.assertEqual(none['status'], 'not_read')
        self.assertIn(trend_tie.AI_TRENDS_TOKEN_ENV, none['reason'])
        self.assertEqual(calls, [], 'no bearer, no call')
        env = {trend_tie.AI_TRENDS_TOKEN_ENV: 'k'}
        got = trend_tie.read_ai_trends(lambda path, token, e: calls.append((path, token)) or {'directive': {'ai_trends': FULL}}, environ=env)
        self.assertEqual(calls, [('/api/growth/engines/makeyourmindup/directive', 'k')])
        self.assertEqual(got['status'], 'ok')
        self.assertNotIn('claim', repr(got))

    def test_an_unreachable_route_is_a_reason_not_a_crash(self):
        def boom(*_a):
            raise OSError('unreachable')
        got = trend_tie.read_ai_trends(boom, environ={trend_tie.AI_TRENDS_TOKEN_ENV: 'k'})
        self.assertEqual(got['status'], 'not_read')
        self.assertIn('unreachable', got['reason'])
