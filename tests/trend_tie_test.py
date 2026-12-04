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

    def test_object_valued_or_free_text_fields_never_pass_through(self):
        bad = {'status': 'ok', 'run_id': 'Run one: the top model will win', 'reported_at': '2026-12-03 and a claim',
               'reading': {'as_of': '2026-12-01',
                           'domains': [{'domain': 'money_power', 'observations': {'claim': 'The top model will score above 70.'},
                                        'momentum': 0.4},
                                       {'domain': 'Spend is moving to inference.', 'observations': 3}],
                           'movers': [{'key': 'nvidia', 'domain': {'note': 'Guidance raised.'}, 'direction': 'up: guidance raised',
                                       'momentum': 1.2}],
                           'series': [{'series_key': 'aa.intelligence.top', 'points': [0.6, 'probability'],
                                       'last_observed_on': 'soon, probably'},
                                      {'series_key': 'aa.top', 'points': 2.5}],
                           'calls_summary': {'open': {'claim': 'x'}, 'due': True, 'resolved': 1.5, 'not_checkable': 0}}}
        got = trend_tie.ai_trends_counts(bad)
        self.assertEqual(got['domains'], [{'domain': 'money_power', 'observations': None, 'momentum': 0.4}])
        self.assertEqual(got['movers'], [{'key': 'nvidia', 'domain': None, 'direction': None, 'momentum': 1.2}])
        self.assertEqual([s['points'] for s in got['series']], [None, None])
        self.assertEqual(got['series'][0]['last_observed_on'], None)
        self.assertEqual(got['calls_count'], {'not_checkable': 0})
        self.assertIsNone(got['run_id'])
        self.assertIsNone(got['reported_at'])
        text = repr(got)
        for leak in ('claim', 'probability', 'Guidance', 'Spend', 'top model', 'guidance raised', 'soon'):
            self.assertNotIn(leak, text, leak)

    def test_the_reader_calls_only_its_own_read_only_route_on_its_own_key(self):
        calls = []
        none = trend_tie.read_ai_trends(lambda *a: calls.append(a), environ={})
        self.assertEqual(none['status'], 'not_read')
        self.assertIn('ENGINE_OPERATOR_TOKEN', none['reason'])
        self.assertEqual(calls, [], 'no key, no call')
        got = trend_tie.read_ai_trends(lambda u, t: calls.append((u, t)) or (200, {'ok': True, 'ai_trends': FULL}),
                                       environ={'ENGINE_OPERATOR_TOKEN': 'k'})
        self.assertEqual(calls, [('https://controlcenter.krishraja.com/api/trends/content-engine', 'k')])
        self.assertEqual(got, trend_tie.ai_trends_counts(FULL))
        for status in (401, 403, 500, None):
            bad = trend_tie.read_ai_trends(lambda u, t: (status, {}), environ={'ENGINE_OPERATOR_TOKEN': 'k'})
            self.assertEqual(bad['status'], 'not_read')
        self.assertFalse(hasattr(trend_tie, '_get_directive'), 'a growth engine directive is never fetched')
