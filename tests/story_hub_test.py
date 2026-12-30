"""The Sunday gather reads the week's stories from the daily news hub (content-engine #982), so a thin pool is never an
empty board (Ruling, Krish, 2026-11-26). Read by HTTP like the other gather reads; unreachable is skipped with its
reason, never a failed gather. Every story here is invented and every read is a fake: nothing leaves this machine."""
import sys
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts' / 'post-pack'))
import board_feed  # noqa: E402

WEEK = '2026-11-30'
ON_THE_DAY = date(2026, 11, 30)  # the old tests read as on the week's own Monday


def item(n, day, sub='music', url=None, coverage=1):
    return {'id': f'h{n}', 'subsector': sub, 'date': day, 'source': 'Music Week', 'url': url or f'https://musicweek.example/{n}',
            'headline': f'A label licenses its catalogue {n}', 'dek': 'd', 'why': 'w', 'companies': ['Warner Music'], 'tickers': [],
            'coverage': coverage, 'image': {'kind': None, 'url': None}}


class Hub(unittest.TestCase):
    def test_a_week_and_today_are_read_once_each_story(self):
        week = {'ok': True, 'days': [{'edition_date': '2026-11-24', 'items': [item(1, '2026-11-24'), item(2, '2026-11-25', 'sport', coverage=3)]},
                                     {'edition_date': '2026-11-20', 'items': [item(3, '2026-11-20')]}]}
        today = {'ok': True, 'version': 1, 'edition_date': '2026-11-29', 'items': [item(1, '2026-11-24'), item(4, '2026-11-29', 'film')]}
        reads = []

        def read(path):
            reads.append(path)
            return week if 'edition/news' in path else today
        got = board_feed.hub_source(WEEK, read, today=ON_THE_DAY)
        self.assertEqual(reads, ['/api/board/2026-11-23/edition/news', f'/api/board/{WEEK}/edition/news', '/api/hub/today'])
        self.assertIsNone(got['skipped'])
        self.assertEqual(sorted(i['id'] for i in got['items']), ['h1', 'h2', 'h4'], 'the same story once, the week before only')
        self.assertNotIn('image', got['items'][0], 'only what the session reads')

    def test_the_weeks_big_tech_moves_reach_the_sunday_ideas(self):
        # Ruling (Krish, 2026-12-17): the week's moves from the edition's news route join the Sunday pool, each once.
        move = {'id': 'radar-9', 'subsector': 'big_tech', 'date': '2026-11-26', 'source': 'openai.com', 'url': 'https://openai.com/index/x',
                'headline': 'New pricing for ChatGPT Business', 'dek': 'Seats cost less.', 'why': 'Cheaper seats.', 'coverage': 1,
                'company': 'openai', 'kind': 'pricing', 'tier': 1, 'primary': True}
        week = {'ok': True, 'days': [{'edition_date': '2026-11-24', 'items': [item(1, '2026-11-24')]}], 'radar': [move, dict(move)]}
        got = board_feed.hub_source(WEEK, lambda p: week if 'edition/news' in p else {'ok': True, 'items': []}, today=ON_THE_DAY)
        moves = [i for i in got['items'] if i['id'] == 'radar-9']
        self.assertEqual(len(moves), 1)
        self.assertEqual((moves[0]['kind'], moves[0]['tier'], moves[0]['company']), ('pricing', 1, 'openai'))

    def test_unreachable_is_skipped_with_its_reason(self):
        def read(path):
            raise ValueError(f'Board request failed: HTTP 404 (GET {path})')
        got = board_feed.hub_source(WEEK, read, today=ON_THE_DAY)
        self.assertEqual(got['items'], [])
        self.assertIn('the hub could not be read', got['skipped'])
        self.assertIn('HTTP 404', got['skipped'])

    def test_one_route_is_enough(self):
        def read(path):
            if 'edition/news' in path:
                raise ValueError('Board request failed: HTTP 404')
            return {'ok': True, 'items': [item(5, '2026-11-27')]}
        got = board_feed.hub_source(WEEK, read, today=ON_THE_DAY)
        self.assertEqual([i['id'] for i in got['items']], ['h5'])
        self.assertIsNone(got['skipped'])

    def test_an_empty_week_says_so(self):
        got = board_feed.hub_source(WEEK, lambda p: {'ok': True, 'items': [item(6, '2026-11-01')]}, today=ON_THE_DAY)
        self.assertEqual(got['items'], [])
        self.assertIn('no stories dated', got['skipped'])

    def test_a_plan_run_days_ahead_reads_the_latest_news_not_the_future(self):
        # 27 Nov 2026: the 7 Dec board asked the hub for 30 Nov to 7 Dec, which had not happened yet, so it was always empty.
        today = {'ok': True, 'items': [item(7, '2026-11-26'), item(8, '2026-11-22'), item(9, '2026-11-12')]}
        got = board_feed.hub_source('2026-12-07', lambda p: today, today=date(2026, 11, 27))
        self.assertEqual(sorted(i['id'] for i in got['items']), ['h7', 'h8'], 'the seven days up to the run, not the week ahead')
        self.assertIsNone(got['skipped'])


    def test_the_trend_lanes_come_with_their_stories_and_their_line(self):
        snap = {'ok': True, 'edition_date': '2026-11-26', 'items': [item(1, '2026-11-26')],
                'trends': [{'key': 'money', 'label': 'Money', 'moving': 'Spending on AI is rising.', 'why': 'Demand grew.',
                            'items': [dict(item(2, '2026-11-25', sub=None), trend='money')]},
                           {'key': 'behaviour', 'label': 'Behaviour', 'moving': None, 'why': None, 'items': []}]}
        got = board_feed.hub_source('2026-12-07', lambda p: snap, today=date(2026, 11, 27))
        self.assertEqual(sorted(i['id'] for i in got['items']), ['h1', 'h2'])
        self.assertEqual([i.get('trend') for i in got['items'] if i['id'] == 'h2'], ['money'])
        self.assertEqual([(t['key'], t['moving']) for t in got['trends']], [('money', 'Spending on AI is rising.')], 'a lane with no line is left out')
        old = dict(snap, edition_date='2026-11-01')
        self.assertEqual(board_feed.hub_source('2026-12-07', lambda p: old, today=date(2026, 11, 27))['trends'], [], 'only this week\'s lines')


class WeeklyChecks(unittest.TestCase):
    def test_questions_keep_only_pointers_and_need_separate_sources(self):
        import news_questions
        a = dict(item(1, '2026-11-23'), headline='AI agent costs secret')
        b = {'title': 'Agent audit findings secret', 'at': '2026-11-25', 'url': 'https://two.example/a'}
        gather = {'hub': {'items': [a]}, 'inspiration': {'feed': [b]}, 'series': []}
        result = news_questions.questions(gather, ON_THE_DAY)
        self.assertEqual(result[0]['sources'], ['hub.items[0]', 'inspiration.feed[0]'])
        self.assertNotIn('secret', str(result))
        b['title'] = 'Cloud testing environment breach'
        self.assertFalse(news_questions.questions(gather, ON_THE_DAY))
        b['title'] = 'Agent audit findings secret'
        b['url'] = a['url']
        self.assertFalse(news_questions.questions(gather, ON_THE_DAY))

    def test_observatory_keeps_both_pointers_once_across_pools(self):
        import news_questions
        row = dict(id='a', idea='What is the cost per fix?', inspiration_origin='observatory',
                   created_at='2026-11-24', observatory_angle='code', thesis='private',
                   source_links=['https://one.example/story', 'https://two.example/news'])
        gather = {'hub': {'items': []}, 'inspiration': {}, 'series': [{'pool': [row]}], 'unassigned': [row]}
        result = news_questions.questions(gather, ON_THE_DAY)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]['sources'], ['unassigned[0].source_links[0]', 'unassigned[0].source_links[1]'])
        self.assertNotIn('private', str(result))
        self.assertFalse(news_questions.questions(gather, date(2026, 12, 14)))
        row['source_links'].append('https://three.example/report')
        row['observatory_reports'] = [dict(host=s.split('/')[2], url=s, date='2026-11-24') for s in row['source_links']]
        row['observatory_brief'] = dict(question='Where?', decision='Wait?', rival='Scope', challenge='Units',
                                        check='Compare', watch='Rates', formats=[dict(kind=k) for k in news_questions.TREATMENTS])
        row['observatory_updates'] = [dict(change='weakens', date='2026-11-24')]
        gather['research_questions'] = news_questions.questions(gather, ON_THE_DAY)
        self.assertEqual(len(gather['research_questions'][0]['sources']), 3)
        routes = news_questions.format_routes(gather)
        self.assertEqual(len(routes), 12)
        for route in routes.values():
            self.assertEqual(len(route['pitches']), 1)
            self.assertTrue(route['pitches'][0]['recheck'])
        row['observatory_brief']['future'] = dict(bucket='practical', sectors=['music'])
        self.assertEqual(news_questions.questions(gather, ON_THE_DAY)[0]['filed'], '2026-11-24')
        row['observatory_brief']['filed_at'] = '2026-11-21T12:00:00.000Z'
        self.assertEqual(news_questions.questions(gather, ON_THE_DAY)[0]['filed'], '2026-11-21')
        gather['curation_mix'] = dict(shares=dict(practical=15), sectors=['music'])
        gather['research_questions'] = news_questions.questions(gather, ON_THE_DAY)
        routes = news_questions.format_routes(gather)
        self.assertEqual({r['scenarios'][0]['path'].split('.')[-1] for r in routes.values()},
                         {'month', 'quarter', 'year', 'three_years'})
        self.assertTrue(all(r['scenarios'][0]['challenged'] for r in routes.values()))
        gather['curation_mix']['shares']['practical'] = 0
        self.assertFalse(any(r['scenarios'] for r in news_questions.format_routes(gather).values()))
        row['observatory_updates'][0]['change'] = 'overturns'
        self.assertFalse(news_questions.questions(gather, ON_THE_DAY))
        row.pop('observatory_brief')
        row['source_links'].pop()
        row['source_links'].pop()
        self.assertFalse(news_questions.questions(gather, ON_THE_DAY))

    def test_counts_reject_text_and_impossible_totals(self):
        import news_questions
        week = dict(recent=2, prior=1, tagged=1, tagged_prior=0, comparable=False, types={'policy': [2, 1]})
        counts = dict(published=week, seen=week, stories=4, dated=3, selections=2, shifts=0, pairings=0, sequences=0,
                      cutoff='2026-11-20T01:02:03.000Z')
        self.assertTrue(news_questions.counts(counts))
        self.assertIsNone(news_questions.counts(dict(counts, claim='private')))
        self.assertIsNone(news_questions.counts(dict(counts, dated=1)))


if __name__ == '__main__':
    unittest.main()
