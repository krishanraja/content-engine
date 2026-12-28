"""The weekly edition: its settings, its tools and the Friday run's guard (Krish, 2026-11-25: one email a week,
"makeyourmindup weekly", every Saturday at 08:00 New York; growth-makeyourmindup
docs/plans/2026-11-25-weekly-edition/DESIGN.md, approved with every recommendation).

config/weekly-edition.json is held to its shape here (C3), scripts/edition/edition.py is run on a fixture week (C4: the
week of 9 Nov 2026, the dry run's week, written by hand in tests/fixtures/edition/week-2026-11-09/, its news invented),
and scripts/weekly_edition.py and .github/workflows/weekly-edition.yml are held to the run's walls (C5).

The news comes from the week's daily hub editions (26 Nov 2026: the edition reads the hub pipeline's rows and runs no
gathering of its own), under the hub's subsectors. The subsectors are read here from the fixture's copy of
config/hub-sources.json, which the hub pipeline brings, and the copy is held to the real file once it is here.
"""
import copy
import datetime as dt
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'scripts' / 'edition'))
sys.path.insert(0, str(ROOT / 'scripts' / 'post-pack'))
import edition as ed  # noqa: E402
import weekly_edition as we  # noqa: E402
import curation  # noqa: E402

FIXTURE = ROOT / 'tests' / 'fixtures' / 'edition' / 'week-2026-11-09'
LIVE = json.loads((ROOT / 'config' / 'weekly-edition.json').read_text(encoding='utf-8'))
# Every test about anything else reads the edition without Save links, as the fixture was drafted; SaveLinks holds both ways.
CONFIG = dict(LIVE, save_links=dict(LIVE['save_links'], on=False))
_config = ed.config
ed.config = lambda path=ed.CONFIG_PATH: copy.deepcopy(CONFIG) if path == ed.CONFIG_PATH else _config(path)
MIX = json.loads((ROOT / 'config' / 'curation-mix.json').read_text(encoding='utf-8'))
REAL_HUB_SOURCES = ed.HUB_SOURCES_PATH
ed.HUB_SOURCES_PATH = FIXTURE / 'hub-sources.json'
HUB = json.loads(ed.HUB_SOURCES_PATH.read_text(encoding='utf-8'))
WORKFLOW = (ROOT / '.github' / 'workflows' / 'weekly-edition.yml').read_text(encoding='utf-8')
MONDAY = dt.date(2026, 11, 9)
SATURDAY = '2026-11-14'
CLEAN = lambda text: []  # noqa: E731  the kill list's stand-in where a test is not about it


def draft():
    """The fixture week's draft, without its note."""
    d = json.loads((FIXTURE / 'edition.json').read_text(encoding='utf-8'))
    d.pop('_about')
    return d


def section(d, kind, n=0):
    return [s for s in d['sections'] if s['kind'] == kind][n]


def problems(d, kill=CLEAN):
    return ed.check(d, kill=kill)['problems']


def cli(*args, encoding='utf-8'):
    """scripts/edition/edition.py's command line, run as its own process, reading the fixture's subsectors."""
    code = ('import pathlib, sys; sys.path.insert(0, "scripts/edition"); import edition as ed; '
            'read = ed.config; ed.config = lambda *a: (lambda c: dict(c, save_links=dict(c["save_links"], on=False)))(read(*a)); '
            'ed.HUB_SOURCES_PATH = pathlib.Path(sys.argv[1]); sys.exit(ed.main(sys.argv[2:]))')
    return subprocess.run([sys.executable, '-c', code, str(FIXTURE / 'hub-sources.json'), *args], cwd=ROOT,
                          capture_output=True, text=True, encoding=encoding)


class TheSettings(unittest.TestCase):
    """C3: config/weekly-edition.json. A setting is a row there, never code."""

    def test_its_shape(self):
        self.assertEqual(CONFIG['schema'], 'content-engine-weekly-edition-config/1')
        self.assertEqual(CONFIG['name'], 'makeyourmindup weekly')
        # Format 2 (Ruling, Krish, 2026-12-02: "Go but switch over now").
        self.assertEqual(CONFIG['package_schema'], 'content-engine-edition/2')
        self.assertEqual({k: CONFIG['send'][k] for k in ('day', 'time', 'timezone')}, {'day': 'sat', 'time': '08:00', 'timezone': 'America/New_York'})
        self.assertEqual(CONFIG['sections'], ['opener', 'contents', 'thread', 'piece', 'numbers', 'news', 'pass_it_on', 'close'])
        self.assertEqual(CONFIG['optional_sections'], ['news'])
        self.assertEqual(set(CONFIG['section_heads']), {'contents', 'pieces', 'numbers', 'news', 'pass_it_on'})
        self.assertEqual((CONFIG['subject']['min_chars'], CONFIG['subject']['max_chars'], CONFIG['preview_text']['max_chars']), (30, 70, 120))
        self.assertEqual(CONFIG['subject']['prefix'], 'Brain Food: ')
        w = CONFIG['words']
        self.assertEqual((w['opener']['min_sentences'], w['opener']['max_sentences'], w['opener']['max_words']), (2, 5, 90))
        self.assertEqual((w['thread']['min_words'], w['thread']['max_words'], w['thread']['max_evidence']), (220, 400, 4))
        self.assertEqual((w['piece_summary']['min_words'], w['piece_summary']['max_words']), (60, 110))
        self.assertEqual((w['numbers']['max_items'], w['numbers']['max_words']), (4, 130))
        self.assertEqual((w['news_item']['min_sentences'], w['news_item']['max_sentences']), (1, 3))
        self.assertEqual((w['total']['min_words'], w['total']['max_words']), (800, 1100))
        self.assertEqual((CONFIG['news']['min_items'], CONFIG['news']['max_items'], CONFIG['news']['send_min_items']), (0, 8, 0))
        self.assertEqual(CONFIG['news']['per_topic_max'], 3)
        self.assertEqual((CONFIG['news']['topics_min'], CONFIG['news']['topics_max']), (1, 4))
        self.assertEqual((CONFIG['news']['from_hub']['route'], CONFIG['news']['from_hub']['table']),
                         ('GET /api/board/<Monday>/edition/news', 'hub_snapshots'))
        self.assertEqual((CONFIG['pieces']['min'], CONFIG['pieces']['max'], CONFIG['pieces']['days']), (1, 3, ['mon', 'wed', 'fri']))
        self.assertEqual(set(CONFIG['pieces']['day_words']), set(CONFIG['pieces']['days']))
        self.assertEqual(CONFIG['good_news'], {**CONFIG['good_news'], 'topic': 'Good news', 'max_items': 2})
        self.assertEqual(CONFIG['news_window']['days'], 7)
        self.assertEqual(CONFIG['news_window']['ends'], {'day': 'fri', 'time': '12:00', 'timezone': 'America/New_York'})

    def test_the_topic_heads_are_the_hubs_subsectors_read_by_key_never_copied(self):
        th = CONFIG['topic_heads']
        self.assertEqual((th['from'], th['list'], th['key'], th['label']), ('config/hub-sources.json', 'subsectors', 'key', 'label'))
        # Every room the hub has is in the edition, Sport among them, until a key is put in leave_out.
        self.assertEqual(th['leave_out'], [])
        heads = ed.topic_heads()
        self.assertEqual([h['key'] for h in heads[:-2]], [row['key'] for row in HUB['subsectors']])
        self.assertEqual([h['label'] for h in heads[:-2]], [row['label'] for row in HUB['subsectors']])
        # The big tech moves lane is read the same way (also: radar_lane; Ruling, Krish, 2026-12-17), then good news.
        self.assertEqual(heads[-2], {'key': 'big_tech', 'label': 'Big tech moves'})
        self.assertEqual(heads[-1], {'key': 'good_news', 'label': 'Good news'})
        text = json.dumps(CONFIG)
        for row in HUB['subsectors']:
            self.assertNotIn(row['label'], text, 'a head is read from config/hub-sources.json, never copied into the edition config')
        # The beat's avoid list no longer narrows the heads: Ruling (Krish, 2026-12-04): sliders replace the bans; the reader is business leaders broadly, and one curation mix of bucket shares, set by him and versioned, steers every stage.
        # Every hub subsector names the curation sector it maps to, one of config/curation-mix.json's own.
        self.assertTrue(all(row.get('sector') in curation.SECTOR_IDS for row in HUB['subsectors']), HUB['subsectors'])
        # A subsector the hub adds is a head at once.
        more = copy.deepcopy(HUB)
        more['subsectors'].append({'key': 'theatre', 'label': 'Theatre'})
        self.assertIn('Theatre', ed.head_labels(CONFIG, more))

    def test_without_the_hubs_file_the_edition_says_the_hub_merges_first(self):
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaisesRegex(ed.EditionError, 'the hub pipeline .* merges before'):
                ed.hub_sources(Path(t) / 'hub-sources.json')

    @unittest.skipUnless(REAL_HUB_SOURCES.is_file(), 'config/hub-sources.json arrives with the hub pipeline (hub/daily-pipeline)')
    def test_the_fixtures_subsectors_are_the_hubs_own(self):
        real = json.loads(REAL_HUB_SOURCES.read_text(encoding='utf-8'))
        self.assertEqual([(r['key'], r['label'], r.get('sector')) for r in real['subsectors']],
                         [(r['key'], r['label'], r.get('sector')) for r in HUB['subsectors']])
        self.assertEqual({k: real['radar_lane'][k] for k in ('key', 'label', 'line')}, HUB['radar_lane'])

    def test_the_link_tags_are_growths_edition_route(self):
        links = CONFIG['links']
        self.assertEqual((links['utm_source'], links['utm_medium'], links['utm_campaign']), ('newsletter', 'email', 'weekly'))
        self.assertEqual(links['utm_content_pattern'], '^edition-[0-9]{4}-[0-9]{2}-[0-9]{2}-[a-z0-9-]{1,40}$')
        self.assertEqual(links['places'], ['forward', 'subscribe', 'piece-mon', 'piece-wed', 'piece-fri', 'video-mon', 'video-wed', 'video-fri', 'note'])
        self.assertEqual(links['subscribe_page'], 'https://home.makeyourmindup.ai/subscribe')
        for role, place in links['place_of'].items():
            for day in CONFIG['pieces']['days']:
                self.assertIn(place.format(day=day), links['places'], role)
        # Once growth's route carries its edition block and content-engine vendors it (C2), the two must agree.
        # Growth's schema 2 keeps the edition on its legacy page, live or not (its legacy rule).
        vendored = json.loads((ROOT / 'vendor' / 'makeyourmindup' / 'subscribe-route.json').read_text(encoding='utf-8'))
        if 'edition' in vendored:
            for key in ('utm_source', 'utm_medium', 'utm_campaign', 'utm_content_pattern', 'places'):
                self.assertEqual(vendored['edition'][key], links[key], key)
            self.assertEqual(vendored['legacy']['page'], links['subscribe_page'])

    def test_the_library_board_and_template_rows(self):
        self.assertEqual(ed.library_paths(SATURDAY), {
            'folder': '2026-11-14 Sat edition - makeyourmindup weekly', 'prefix': '3 Posts/2026-11-14 Sat edition - makeyourmindup weekly',
            'draft': '3 Posts/2026-11-14 Sat edition - makeyourmindup weekly/0 Publish/edition.draft.json',
            'preview': '3 Posts/2026-11-14 Sat edition - makeyourmindup weekly/0 Publish/edition.preview.html'})
        import library
        for path in ed.library_paths(SATURDAY).values():
            if path.endswith(('.json', '.html')):
                self.assertIsNone(library.refusal(path), path)
        board = CONFIG['board']
        self.assertEqual((board['day'], board['press_doc'], board['press_kind'], board['label']), ('sat', 'sat-edition', 'approve_send', 'Approve for send'))
        self.assertEqual((CONFIG['template']['approved'], CONFIG['template']['name']), (True, 'news-bill'))
        self.assertEqual(ed.TEMPLATES, {})
        # The run's two Friday firings are the workflow's own.
        self.assertEqual(CONFIG['draft_run']['crons_utc'], re.findall(r"cron: '([^']+)'", WORKFLOW))

    def test_the_settings_keep_the_copy_rules_themselves(self):
        for name in ('Krish', 'mind/make', 'CTRL'):
            self.assertIn(name, CONFIG['copy']['never_name'])
        for path in ('config/weekly-edition.json', 'scripts/edition/edition.py', 'scripts/weekly_edition.py', '.github/workflows/weekly-edition.yml',
                     '.agents/skills/weekly-edition/SKILL.md'):
            text = (ROOT / path).read_text(encoding='utf-8')
            self.assertNotIn('\u2014', text, path)
            self.assertNotRegex(text, r'[A-Za-z]! ', path)


class TheDates(unittest.TestCase):
    def test_the_saturday_the_window_and_the_week_the_run_drafts(self):
        self.assertEqual(ed.edition_date(MONDAY).isoformat(), SATURDAY)
        start, end = ed.news_window(MONDAY)
        self.assertEqual((start.isoformat(), end.isoformat()), ('2026-11-06T12:00:00-05:00', '2026-11-13T12:00:00-05:00'))
        d = dt.date.fromisoformat
        self.assertEqual([we.edition_monday(d(x)).isoformat() for x in ('2026-11-13', '2026-11-14', '2026-11-09', '2026-11-15')],
                         ['2026-11-09', '2026-11-09', '2026-11-09', '2026-11-16'])
        with self.assertRaises(ed.EditionError):
            ed.monday_arg('2026-11-10')


class Gather(unittest.TestCase):
    """C4 gather, offline: the fixture week's records and its daily hub editions, through the same read paths the run
    uses."""

    def setUp(self):
        self.read = ed._fixture_reader(FIXTURE)

    def test_the_week_of_9_november(self):
        g = ed.gather(MONDAY, self.read)
        self.assertEqual((g['week_of'], g['edition_date'], g['send_holds']), ('2026-11-09', SATURDAY, False))
        self.assertEqual([p['day'] for p in g['pieces']], ['mon', 'wed', 'fri'])
        mon = g['pieces'][0]
        self.assertEqual(mon['title'], 'When an AI app millions of people loved goes bust, who walks away with the money?')
        self.assertEqual([x['href'] for x in mon['links']], ['https://example.org/makeyourmindup/p/who-walks-away-with-the-money', 'https://example.org/video/mon-5-minutes'])
        self.assertIn('Character.AI', mon['thesis'])
        # Growth's own posted link joins the piece's links once.
        self.assertIn('https://example.org/video/wed-5-minutes', [x['href'] for x in g['pieces'][1]['links']])
        self.assertEqual(len(g['good_news']), 3)
        # The hub's items, under its subsectors in the hub's order, the most covered first. The streaming-service breach
        # (08) the beat's avoid list used to drop is left out as off_mix: a breach in the title settles the policy bucket
        # (config/curation-mix.json policy.decisive), which the defaults hold at 0, so his slider, not a word list,
        # is what keeps it out. (Ruling (Krish, 2026-12-04): sliders replace the bans; the reader is business leaders broadly, and one curation mix of bucket shares, set by him and versioned, steers every stage.)
        self.assertEqual([(c['topic'], c['id'][-2:]) for c in g['candidates']], [
            ('Music', '02'), ('Music', '10'), ('Film & TV', '03'), ('Gaming', '04'), ('Gaming', '12'),
            ('Sport', '05'), ('Publishing & Media', '06'), ('Art & Design', '07')])
        self.assertEqual(g['left_out'], {'outside_window': 2, 'off_mix': 1, 'no_subsector': 1, 'unreadable': 1, 'repeat': 1, 'krish': 0})
        # The fixture answers no mix, so the edition is filled by the defaults and says the mix was not read.
        self.assertEqual((g['curation_mix']['source'], g['curation_mix']['version']), ('unread', 0))
        self.assertEqual((g['news_fill']['source'], g['news_fill']['short']), ('unread', 1))  # eight candidates for the fixture's slots, the breach held out by policy at 0
        self.assertEqual(g['heads'], ed.head_labels())
        self.assertEqual(g['per_topic_max'], 3)
        # The week's stories by industry, counted once each inside the window, before the mix leaves any out: the numbers section copies it.
        counts = {'stories': 9, 'by_industry': [{'industry': 'Music', 'stories': 3}, {'industry': 'Film & TV', 'stories': 1}, {'industry': 'Gaming', 'stories': 2},
                                                {'industry': 'Sport', 'stories': 1}, {'industry': 'Publishing & Media', 'stories': 1}, {'industry': 'Art & Design', 'stories': 1}]}
        self.assertEqual(g['hub']['mix_fill'], g['news_fill'])
        self.assertEqual((g['moves'], g['steer']), ({'read': False, 'candidates': 0, 'tier_1': []}, {'keep': [], 'leave_out': []}))
        self.assertEqual({k: v for k, v in g['hub'].items() if k not in ('mix_fill', 'moves', 'steer')}, {'from': '2026-11-06', 'to': '2026-11-13', 'days_read': ['2026-11-06', '2026-11-09', '2026-11-10', '2026-11-11', '2026-11-13'],
                                    'days_missing': ['2026-11-07', '2026-11-08', '2026-11-12'], 'counts': counts})
        self.assertEqual(g['week_counts'], counts)
        self.assertEqual(section(draft(), 'numbers')['counts'], counts)
        # The same story on two days, its address spelt two ways, is one candidate: the most outlets any day counted, both days.
        first = g['candidates'][0]
        self.assertEqual((first['coverage'], first['days'], first['report_url'], first['report_source']),
                         (6, ['2026-11-09', '2026-11-10'], 'https://example.org/trade/label-licence', 'Example Trade'))
        self.assertEqual(set(first), {'id', 'topic', 'subsector', 'headline', 'dek', 'why', 'report_source', 'report_url', 'date', 'coverage', 'days',
                                      'bucket', 'bucket_label', 'sectors'})
        # Each candidate carries its bucket and the sector its subsector maps to.
        self.assertEqual((first['bucket'], first['bucket_label']), ('capabilities', 'Capabilities, models & tools'))
        self.assertIn('music', first['sectors'])
        self.assertIn('never its source', g['rule'])
        self.assertEqual(g['library']['draft'], '3 Posts/2026-11-14 Sat edition - makeyourmindup weekly/0 Publish/edition.draft.json')

    # Rewritten by design. Ruling (Krish, 2026-12-04): sliders replace the bans; the reader is business leaders broadly, and one curation mix of bucket shares, set by him and versioned, steers every stage.
    # The beat's avoid list no longer refuses a hub story outright (avoid_of is gone); a story in a bucket at 0 in the
    # mix is left out as off_mix, and his slider brings it back.
    def test_a_story_in_a_bucket_at_0_is_left_out_and_his_slider_brings_it_back(self):
        self.assertFalse(hasattr(ed, 'avoid_of'))
        self.assertEqual(ed.tag_of('Lawmakers debate a new AI regulation bill', '')['bucket'], 'policy')
        no_caps = dict(curation.default_mix(), version=4, decided_by='Krish', source='engine',
                       shares=dict(curation.default_mix()['shares'], capabilities=0, creativity=20))
        g = ed.gather(MONDAY, self.read, mix=no_caps)
        self.assertNotIn('hub-2026-11-02', [c['id'] for c in g['candidates']])
        # The hub ran that story on two days: each day's row is counted, as the other reasons are; the streaming breach
        # (08, policy at 0) is the third.
        self.assertEqual(g['left_out']['off_mix'], 3)
        self.assertEqual((g['curation_mix']['version'], g['news_fill']['version']), (4, 4))
        back = dict(no_caps, version=5, shares=dict(no_caps['shares'], capabilities=10, creativity=10))
        g = ed.gather(MONDAY, self.read, mix=back)
        self.assertIn('hub-2026-11-02', [c['id'] for c in g['candidates']])
        self.assertEqual(g['left_out']['off_mix'], 1)
        # And his policy slider lets the breach back in.
        policy = dict(back, version=6, shares=dict(back['shares'], policy=10, economics=10))
        g = ed.gather(MONDAY, self.read, mix=policy)
        self.assertEqual(g['left_out']['off_mix'], 0)

    def _with(self, radar=None, steer=None):
        """The fixture's reader with the week's big tech moves and his steer on the news route (news.radar, news.steer)."""
        def read(path):
            got = self.read(path)
            if path.endswith('/edition/news'):
                got = dict(got)
                if radar is not None:
                    got['radar'], got['radar_read'] = radar, True
                if steer is not None:
                    got['steer'] = steer
            return got
        return read

    MOVES = [
        {'id': 'radar-101', 'subsector': 'big_tech', 'date': '2026-11-10', 'source': 'openai.com', 'url': 'https://openai.com/index/new-business-pricing',
         'headline': 'New pricing for ChatGPT Business', 'dek': 'Seats now cost less for teams of more than 150.', 'why': 'Cheaper seats for big teams.',
         'coverage': 1, 'company': 'openai', 'kind': 'pricing', 'tier': 1, 'primary': True},
        {'id': 'radar-102', 'subsector': 'big_tech', 'date': '2026-11-11', 'source': 'anthropic.com', 'url': 'https://anthropic.com/news/a-note',
         'headline': 'A note from our team', 'dek': 'We are hiring in London.', 'why': None,
         'coverage': 1, 'company': 'anthropic', 'kind': 'organisation', 'tier': 2, 'primary': True},
        {'id': 'radar-103', 'subsector': 'big_tech', 'date': '2026-11-01', 'source': 'google.com', 'url': 'https://blog.google/old',
         'headline': 'An old launch', 'dek': 'Too early for this week.', 'why': None, 'coverage': 1, 'company': 'google', 'kind': 'product', 'tier': 1, 'primary': True},
    ]

    def test_the_weeks_big_tech_moves_are_candidates_steered_by_the_same_mix(self):
        # Ruling (Krish, 2026-12-17): Brain Food carries the big tech moves, steered by the same curation mix.
        g = ed.gather(MONDAY, self._with(radar=self.MOVES))
        moves = {c['id']: c for c in g['candidates'] if c.get('move')}
        self.assertEqual(set(moves), {'radar-101', 'radar-102'})  # radar-103 is outside the news window
        self.assertEqual(moves['radar-101']['topic'], 'Big tech moves')
        self.assertEqual((moves['radar-101']['bucket'], moves['radar-101']['move']['tier']), ('investors', 1))
        # Words with no cue take the bucket the radar kind names.
        self.assertEqual(moves['radar-102']['bucket'], 'leaders')
        self.assertEqual((g['moves']['read'], g['moves']['candidates'], g['moves']['tier_1']), (True, 2, ['radar-101']))
        # A tier 1 move is considered first in its bucket: its slot is taken before a quieter story of the same bucket.
        self.assertIn('radar-101', g['news_fill']['ids'])
        self.assertIn('Big tech moves', g['heads'])
        # His slider steers moves as it steers every story: investors at 0 leaves the pricing move out.
        no_money = dict(curation.default_mix(), version=7, source='engine',
                        shares=dict(curation.default_mix()['shares'], investors=0, economics=35))
        g = ed.gather(MONDAY, self._with(radar=self.MOVES), mix=no_money)
        self.assertNotIn('radar-101', [c['id'] for c in g['candidates']])

    def test_his_keep_fills_first_and_his_leave_out_is_never_a_candidate(self):
        no_money = dict(curation.default_mix(), version=7, source='engine',
                        shares=dict(curation.default_mix()['shares'], investors=0, economics=35))
        g = ed.gather(MONDAY, self._with(radar=self.MOVES, steer={'keep': ['radar-101'], 'leave_out': ['radar-102', 'hub-2026-11-02']}), mix=no_money)
        ids = [c['id'] for c in g['candidates']]
        # He keeps a move whose bucket is at 0 for this week: it is a candidate and fills the first slot.
        self.assertIn('radar-101', ids)
        self.assertEqual(g['news_fill']['ids'][0], 'radar-101')
        self.assertEqual(g['news_fill']['kept'], ['radar-101'])
        # What he leaves out is no candidate, counted under his name, every day it ran.
        self.assertNotIn('radar-102', ids)
        self.assertNotIn('hub-2026-11-02', ids)
        self.assertGreaterEqual(g['left_out']['krish'], 2)
        self.assertEqual(g['steer'], {'keep': ['radar-101'], 'leave_out': ['hub-2026-11-02', 'radar-102']})
        # An id on both lists is left out; a malformed steer is no steer.
        self.assertEqual(ed.steer_of({'steer': {'keep': ['a', 'b'], 'leave_out': ['b']}}, CONFIG), ({'a'}, {'b'}))
        self.assertEqual(ed.steer_of({'steer': 'keep everything'}, CONFIG), (set(), set()))

    def test_a_story_is_tagged_by_what_it_says_and_its_subsector_sector(self):
        t = ed.tag_of('A football club cuts highlight clips with AI', '', 'sport', HUB)
        self.assertIn('sports', t['sectors'])
        self.assertEqual(t['rev'], curation.REV)
        # A subsector that names no sector adds none.
        self.assertEqual(ed.tag_of('A quiet afternoon', 'Nothing here names anything at all.', 'nowhere', HUB)['sectors'], [])

    def test_the_news_fills_by_the_shares_and_a_bucket_at_0_fills_nothing(self):
        cands = [{'id': f'{b}{k}', 'bucket': b, 'sectors': [], 'coverage': 1 + k, 'days': ['d']}
                 for b in curation.BUCKET_IDS for k in range(4)]
        mix = curation.default_mix()
        got = ed.fill_of(cands, mix, CONFIG)
        n = int(CONFIG['news']['max_items'])
        self.assertEqual((len(got['ids']), got['short']), (n, 0))
        self.assertEqual(got['want'], curation.allocate(mix['shares'], n))
        self.assertEqual(got['got']['policy'], 0)
        self.assertFalse(any(i.startswith('policy') for i in got['ids']))
        # Inside a bucket the most covered story goes first.
        econ = [i for i in got['ids'] if i.startswith('economics')]
        self.assertEqual(econ, sorted(econ, key=lambda i: -int(i[-1])))

    def test_the_mix_is_read_once_from_the_engine_or_said_unread(self):
        def read(path):
            if path.startswith('/api/board/mix'):
                return {'ok': True, 'mix': dict(curation.default_mix(), version=9, decided_by='Krish')}
            return self.read(path)
        self.assertEqual((ed.mix_of(read)['version'], ed.mix_of(read)['source']), (9, 'engine'))

        def broken(path):
            raise ed.EditionError('the engine did not answer')
        self.assertEqual((ed.mix_of(broken)['source'], ed.mix_of(broken)['version']), ('unread', 0))
        self.assertEqual(ed.mix_of(None)['source'], 'unread')

    def test_a_subsector_left_out_is_no_head_and_its_stories_no_candidates(self):
        cfg = copy.deepcopy(CONFIG)
        cfg['topic_heads']['leave_out'] = ['sport']
        self.assertNotIn('Sport', ed.head_labels(cfg))
        g = ed.gather(MONDAY, self.read, cfg)
        self.assertNotIn('Sport', [c['topic'] for c in g['candidates']])
        self.assertEqual((len(g['candidates']), g['left_out']['no_subsector']), (7, 2))

    def test_a_hub_answer_with_no_rows_gives_no_candidates_and_says_every_day_missing(self):
        start, end = ed.news_window(MONDAY)
        days = [f'2026-11-{d:02d}' for d in range(6, 14)]
        candidates, left_out, hub = ed.hub_candidates({'from': days[0], 'to': days[-1], 'days': [], 'missing': days}, start, end, CONFIG)
        self.assertEqual((candidates, sum(left_out.values()), hub['days_read'], hub['days_missing']), ([], 0, [], days))

    def test_a_week_with_a_piece_not_live_sends_with_what_went_live_and_one_with_none_holds(self):
        view = json.loads((FIXTURE / 'view.json').read_text(encoding='utf-8'))

        def read_with(v):
            return lambda path: v if '/view' in path else self.read(path)
        fri = next(d for d in view['days'] if d['day'] == 'fri')
        fri['pieces'][0]['stage']['state'] = 'scheduled'
        g = ed.gather(MONDAY, read_with(view))
        self.assertEqual([p['day'] for p in g['pieces']], ['mon', 'wed'])
        self.assertEqual(g['not_live'], [{'day': 'fri', 'piece_id': 'f3fcd5e1-573e-4692-a413-db7c5823a10e', 'title': fri['title'], 'why': 'its stage is scheduled'}])
        for d in view['days']:
            for p in d['pieces']:
                p['stage']['state'] = 'missed'
        self.assertTrue(ed.gather(MONDAY, read_with(view))['send_holds'])

    def test_the_command_line_reads_a_fixture(self):
        with tempfile.TemporaryDirectory() as t:
            out = Path(t) / 'gathered.json'
            run = cli('gather', '--monday', '2026-11-09', '--fixture', str(FIXTURE), '--out', str(out))
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertEqual(len(json.loads(out.read_text(encoding='utf-8'))['candidates']), 8)
            self.assertEqual(cli('gather', '--monday', '2026-11-10', '--fixture', str(FIXTURE), '--out', str(out)).returncode, 2)


class Links(unittest.TestCase):
    def test_a_link_carries_the_four_tags_for_its_place(self):
        url = ed.tag('https://example.org/p/x?ref=home&utm_source=old#top', SATURDAY, 'piece-mon')
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query))
        self.assertEqual(q, {'ref': 'home', 'utm_source': 'newsletter', 'utm_medium': 'email', 'utm_campaign': 'weekly', 'utm_content': 'edition-2026-11-14-piece-mon'})
        self.assertEqual(ed.link_problems(url, SATURDAY, 'piece-mon', 'x', CONFIG), [])
        self.assertTrue(ed.link_problems(url, SATURDAY, 'piece-wed', 'x', CONFIG))
        self.assertTrue(ed.link_problems('https://example.org/p/x', SATURDAY, 'piece-mon', 'x', CONFIG))
        with self.assertRaises(ed.EditionError):
            ed.tag('https://example.org/p/x', SATURDAY, 'piece-tue')
        with self.assertRaises(ed.EditionError):
            ed.tag('http://example.org/p/x', SATURDAY, 'forward')


class Check(unittest.TestCase):
    """C4 check: the draft against the contract and the copy rules."""

    def test_the_fixture_draft_is_clean(self):
        result = ed.check(draft())
        self.assertEqual((result['problems'], result['warnings']), ([], []))
        self.assertEqual(result['checks'], {'voice': 'pass', 'kill_list': 'pass', 'sources': 'pass', 'words': 857})

    def test_the_real_kill_list_runs_and_vetoes(self):
        if not shutil.which('node'):
            self.skipTest('node is not installed here')
        self.assertEqual(ed.kill_list_vetoes('We read the week so you can decide.'), [])
        self.assertTrue(ed.kill_list_vetoes('A seamless way to unlock value.'))
        d = draft()
        section(d, 'close')['text'] = 'That is the week, and we will unlock more next Saturday.'
        self.assertTrue(any('kill list' in p for p in problems(d, kill=ed.kill_list_vetoes)))
        self.assertEqual(ed.check(d)['checks']['kill_list'], 'fail')

    def test_the_copy_rules(self):
        cases = [
            ('opener', 'text', 'This week we followed the money \u2014 three times. Below are the pieces.', 'em dash'),
            ('opener', 'text', 'This week we followed the money \u2013 three times. Below are the pieces.', 'a dash used as a dash'),
            ('opener', 'text', 'This week we followed the money -- three times. Below are the pieces.', 'a dash used as a dash'),
            ('opener', 'text', 'This week we followed the money three times. Below are the pieces!', 'exclamation mark'),
            ('opener', 'text', 'This week we followed the color of money. Below are the pieces.', 'US spelling (color)'),
            ('opener', 'text', 'This week Krish followed the money. Below are the pieces.', 'names Krish'),
            ('close', 'text', 'Thanks from everyone at mind/make.', 'names mind/make'),
        ]
        for kind, key, text, says in cases:
            d = draft()
            section(d, kind)[key] = text
            found = problems(d)
            self.assertTrue(any(says in p for p in found), f'{says}: {found}')
            self.assertEqual(ed.check(d, kill=CLEAN)['checks']['voice'], 'fail')
        # A date range keeps its en dash; a proper noun's spelling is the publisher's.
        d = draft()
        section(d, 'opener')['text'] = 'This week ran from 9\u201313 November. The Lincoln Center story is below.'
        self.assertEqual(problems(d), [])

    def test_the_evidence_is_not_held_to_the_edition_voice(self):
        d = draft()
        section(d, 'news')['groups'][0]['items'][0]['quote'] = 'The best deal we have ever signed! It centers on licensing.'
        self.assertEqual(problems(d), [])

    def test_every_news_item_carries_its_primary_source(self):
        for key, value, says in [('quote', '', 'quote missing'), ('source_url', 'http://example.org/x', 'not an https address'),
                                 ('source_name', ' ', 'source_name missing'), ('checked_at', '13 November', 'ISO 8601'),
                                 ('source_url', ed.tag('https://example.org/records/news/ai-licence', SATURDAY, 'note'), 'carries the edition\'s tags')]:
            d = draft()
            section(d, 'news')['groups'][0]['items'][0][key] = value
            result = ed.check(d, kill=CLEAN)
            self.assertTrue(any(says in p for p in result['problems']), f'{key}: {result["problems"]}')
            self.assertEqual(result['checks']['sources'], 'fail')

    def test_the_link_tags_and_their_places(self):
        d = draft()
        section(d, 'piece', 1)['url'] = ed.tag('https://example.org/p/wed', SATURDAY, 'piece-mon')
        self.assertTrue(any('piece wed url: utm_content' in p for p in problems(d)))
        d = draft()
        section(d, 'pass_it_on')['url'] = ed.tag('https://example.org/elsewhere', SATURDAY, 'forward')
        self.assertTrue(any('one subscribe page' in p for p in problems(d)))
        d = draft()
        section(d, 'piece')['video_url'] = 'https://example.org/video/mon-5-minutes'
        self.assertTrue(any('piece mon video_url: carries utm_source 0 times' in p for p in problems(d)))

    def test_the_structure_and_the_word_budgets(self):
        def broken(change):
            d = draft()
            change(d)
            return problems(d)
        self.assertTrue(any('out of order' in p for p in broken(lambda d: d['sections'].insert(0, d['sections'].pop(1)))))
        self.assertTrue(any('opener: 1 sentences' in p for p in broken(lambda d: section(d, 'opener').update(text='One sentence only.'))))
        self.assertTrue(any('at most 90' in p for p in broken(lambda d: section(d, 'opener').update(text='We read it. ' + 'Word ' * 90 + 'end.'))))
        self.assertTrue(any('summary is 4 words' in p for p in broken(lambda d: section(d, 'piece').update(summary='Too short to read.'))))
        self.assertTrue(any('contents: 2 lines' in p for p in broken(lambda d: section(d, 'contents').update(lines=section(d, 'contents')['lines'][:2]))))
        self.assertTrue(any('label' in p for p in broken(lambda d: section(d, 'piece').update(label='Who gets paid'))))
        self.assertTrue(any('in day order' in p for p in broken(lambda d: d['sections'].insert(3, d['sections'].pop(4)))))
        self.assertTrue(any('is a Sunday' in p for p in broken(lambda d: d.update(edition_date='2026-11-15'))))
        self.assertTrue(any('week_of' in p for p in broken(lambda d: d.update(week_of='2026-11-02'))))
        self.assertTrue(any('subject is 9 characters' in p for p in broken(lambda d: d.update(subject='Brain Food: Too short'))))
        # Ruling (Krish, 2026-12-01): the Saturday email is called Brain Food in its subject line.
        self.assertTrue(any("must start 'Brain Food:'" in p for p in broken(lambda d: d.update(subject='Who got paid when an AI app went bust, and a UK number two'))))
        self.assertTrue(any('not a key' in p for p in broken(lambda d: d.update(signed_by='someone'))))
        self.assertTrue(any("heading 'Music' is a question" in p for p in broken(lambda d: section(d, 'news')['groups'][0].update(topic='Music'))))
        self.assertTrue(any('at most 2' in p for p in broken(lambda d: section(d, 'news')['groups'][-1]['items'].append(copy.deepcopy(section(d, 'news')['groups'][-1]['items'][0])))))
        self.assertTrue(any('1 to 3' in p for p in broken(lambda d: section(d, 'news')['groups'][0]['items'][0].update(text='One. Two. Three. Four.'))))
        self.assertTrue(any('0 piece sections' in p for p in broken(lambda d: d.update(sections=[s for s in d['sections'] if s['kind'] != 'piece']))))

    def test_the_news_clusters_shrink_before_the_edition_does(self):
        # Up to eight items in one to four groups, each headed by a question its stories answer; the section may be left out.
        def with_items(n):
            d = draft()
            item = section(d, 'news')['groups'][0]['items'][0]
            section(d, 'news')['groups'] = [{'topic': f'Question number {i // 3 + 1}?', 'items': [copy.deepcopy(item) for _ in range(min(3, n - i))]}
                                            for i in range(0, n, 3)]
            return ed.check(d, kill=CLEAN)
        self.assertTrue(any('at most 8' in p for p in with_items(9)['problems']))
        self.assertFalse(any('items' in p for p in with_items(8)['problems']), with_items(8)['problems'])
        d = draft()
        d['sections'] = [x for x in d['sections'] if x['kind'] != 'news']
        self.assertEqual(problems(d), [])
        d = draft()
        section(d, 'news')['groups'] = []
        self.assertTrue(any('leave the section out' in p for p in problems(d)))

    def test_at_most_three_items_a_group_and_good_news_last(self):
        d = draft()
        group = section(d, 'news')['groups'][0]
        group['items'] = [copy.deepcopy(group['items'][0]) for _ in range(4)]
        self.assertTrue(any('4 items; at most 3 a group' in p for p in problems(d)))
        d = draft()
        section(d, 'news')['groups'].reverse()
        self.assertTrue(any("'Good news' group comes last" in p for p in problems(d)))

    def test_the_weeks_question_runs_through_the_pieces(self):
        def broken(change):
            d = draft()
            change(d)
            return problems(d)
        self.assertTrue(any('ending in a question mark' in p for p in broken(lambda d: section(d, 'thread').update(question='Who gets paid.'))))
        self.assertTrue(any('ends on an open question' in p for p in broken(lambda d: section(d, 'thread')['paragraphs'].__setitem__(-1, 'So pay people fairly.'))))
        self.assertTrue(any('names the day of at least one' in p for p in broken(lambda d: section(d, 'thread').update(pieces=[]))))
        no_fri = lambda d: d.update(sections=[x for x in d['sections'] if not (x['kind'] == 'piece' and x['day'] == 'fri')])
        self.assertTrue(any("the edition's pieces are ['mon', 'wed']" in p for p in broken(no_fri)))
        self.assertTrue(any('thread: ' in p and 'words; it is 220 to 400' in p for p in broken(lambda d: section(d, 'thread').update(paragraphs=['Too short. Is it?']))))
        self.assertTrue(any('at most 4' in p for p in broken(lambda d: section(d, 'thread')['evidence'].extend(copy.deepcopy(section(d, 'thread')['evidence'][:2])))))
        d = draft()
        section(d, 'thread')['evidence'][0]['quote'] = ''
        result = ed.check(d, kill=CLEAN)
        self.assertTrue(any('thread evidence 1: quote missing' in p for p in result['problems']))
        self.assertEqual(result['checks']['sources'], 'fail')

    def test_every_number_names_its_producer_and_the_counts_add_up(self):
        def broken(change):
            d = draft()
            change(d)
            return problems(d)
        self.assertTrue(any("figure '£45' is not in the quote" in p for p in broken(lambda d: section(d, 'numbers')['items'][0].update(figure='£45'))))
        self.assertTrue(any('figure is the number itself' in p for p in broken(lambda d: section(d, 'numbers')['items'][0].update(figure='a lot'))))
        self.assertTrue(any('numbers item 1: source_name missing' in p for p in broken(lambda d: section(d, 'numbers')['items'][0].update(source_name=''))))
        self.assertTrue(any('add up to 9, not 10' in p for p in broken(lambda d: section(d, 'numbers')['counts'].update(stories=10))))
        self.assertTrue(any('a subsector head' in p for p in broken(lambda d: section(d, 'numbers')['counts']['by_industry'][0].update(industry='Weather'))))
        self.assertTrue(any('numbers: 5 items' in p for p in broken(lambda d: section(d, 'numbers')['items'].extend(copy.deepcopy(section(d, 'numbers')['items'] * 2)[:3]))))

    def test_his_signed_opener_and_the_pictures(self):
        d = draft()
        section(d, 'opener')['signed'] = True
        self.assertEqual(problems(d), [])
        self.assertIn('signature block goes here', ed.render(d))
        self.assertNotIn('signature block', ed.render(draft()))
        self.assertTrue(any('opener: signed' in p for p in problems({**draft(), 'sections': [{**section(draft(), 'opener'), 'signed': 'yes'}] + draft()['sections'][1:]})))
        for kind, key, says in [('thread', 'figure', 'thread figure: needs an https url'), ('piece', 'figure', 'piece mon figure: needs an https url'),
                                ('numbers', 'card', 'numbers card: needs an https url')]:
            d = draft()
            section(d, kind)[key] = {'url': 'https://example.org/x.png', 'alt': ' '}
            self.assertTrue(any(says in p for p in problems(d)), kind)
            d = draft()
            section(d, kind)[key] = None
            self.assertFalse(any(says in p for p in problems(d)), kind)
        d = draft()
        section(d, 'piece').pop('figure')
        self.assertTrue(any('piece mon: figure missing' in p for p in problems(d)))

    def test_a_thin_week_still_sends(self):
        # One live piece, no checked number and no other news: the question runs through the one piece, and the edition sends.
        d = draft()
        d['sections'] = [x for x in d['sections'] if x['kind'] != 'news' and not (x['kind'] == 'piece' and x['day'] != 'wed')]
        section(d, 'thread').update(pieces=['wed'], evidence=[])
        section(d, 'numbers')['items'] = []
        result = ed.check(d, kill=CLEAN)
        self.assertEqual(result['problems'], [])
        self.assertTrue(any('under the 800' in w for w in result['warnings']))
        self.assertEqual(result['checks']['sources'], 'pass')

    def test_a_package_cannot_claim_checks_it_did_not_pass(self):
        d = draft()
        d['checks'] = {'voice': 'pass', 'kill_list': 'pass', 'sources': 'pass', 'words': 1}
        self.assertTrue(any('are not what the check finds' in p for p in problems(d)))


class RenderAndPackage(unittest.TestCase):
    def test_the_preview_is_plain_accessible_and_real_text(self):
        page = ed.render(draft())
        self.assertTrue(page.startswith('<!doctype html>\n<html lang="en-GB">'))
        self.assertIn('<h1>Brain Food: Who gets paid when AI helps make the work?</h1>', page)
        for head in ('In this edition', '<h2 id="thread">Who gets paid when AI helps make the work?</h2>', "This week&#x27;s pieces",
                     'The week in numbers', 'The daily editions carried 9 stories this week', 'Also worth knowing',
                     'Who directs the pictures when AI draws them?', 'Pass it on', 'Good news', 'Saturday 14 November 2026'):
            self.assertIn(head, page)
        self.assertIn('alt="The Wednesday cover: a chart position, number two, over a phone playing a short video."', page)
        self.assertIn('src="https://example.org/makeyourmindup/figures/mon-who-got-paid.png"', page)
        self.assertIn('not in the email', page)
        self.assertNotIn('<script', page)
        d = draft()
        section(d, 'close')['text'] = 'Close <b>bold</b>.'
        self.assertIn('Close &lt;b&gt;bold&lt;/b&gt;.', ed.render(d))
        with self.assertRaises(ed.EditionError):
            ed.render(draft(), 'newsletter-weekly-edition')

    def test_the_package_is_the_contracts_exact_bytes(self):
        with tempfile.TemporaryDirectory() as t:
            out = Path(t)
            done = ed.package(draft(), out, kill=CLEAN)
            data = (out / '0 Publish' / 'edition.draft.json').read_bytes()
            self.assertEqual(done['sha256'], hashlib.sha256(data).hexdigest())
            pkg = json.loads(data.decode('utf-8'))
            self.assertEqual(data, (json.dumps(pkg, ensure_ascii=False, sort_keys=True, indent=2) + '\n').encode('utf-8'))
            self.assertTrue(data.endswith(b'}\n') and b'\r' not in data)
            self.assertEqual(list(pkg), sorted(pkg))
            self.assertEqual(pkg['checks'], {'kill_list': 'pass', 'sources': 'pass', 'voice': 'pass', 'words': 857})
            self.assertEqual(done['draft_path'], '3 Posts/2026-11-14 Sat edition - makeyourmindup weekly/0 Publish/edition.draft.json')
            self.assertTrue((out / '0 Publish' / 'edition.preview.html').read_text(encoding='utf-8').startswith('<!doctype html>'))
            self.assertEqual(ed.check(pkg, kill=CLEAN)['problems'], [])
            # The same draft packages to the same bytes every time.
            with tempfile.TemporaryDirectory() as t2:
                self.assertEqual(ed.package(draft(), Path(t2), kill=CLEAN)['sha256'], done['sha256'])
            # send.py files it into the edition's own folder, both files through the library's path rule.
            import send
            planned = send.plan(out)
            self.assertEqual([p[0] for p in planned], [done['draft_path'], done['preview_path']])

    def test_a_draft_with_a_problem_is_never_packaged(self):
        d = draft()
        section(d, 'opener')['text'] = 'We read the week! Here it is.'
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaises(ed.EditionError):
                ed.package(d, Path(t), kill=CLEAN)
            self.assertFalse((Path(t) / '0 Publish').exists())

    def test_the_command_line_check_knows_a_package_by_its_bytes_and_its_date(self):
        with tempfile.TemporaryDirectory() as t:
            out = Path(t) / 'pack'
            ed.package(draft(), out, kill=CLEAN)
            path = out / '0 Publish' / 'edition.draft.json'
            run = lambda *a: cli('check', str(path), *a)  # noqa: E731
            if shutil.which('node'):
                self.assertEqual(run('--date', SATURDAY).returncode, 0, run('--date', SATURDAY).stdout)
            wrong = run('--date', '2026-11-21')
            self.assertEqual(wrong.returncode, 1)
            self.assertIn('this run drafts the edition of 2026-11-21', wrong.stdout)
            path.write_text(json.dumps(json.loads(path.read_text(encoding='utf-8'))), encoding='utf-8')
            self.assertIn('canonical bytes', run().stdout)


class SaveLinks(unittest.TestCase):
    """The Save link under each piece and news item (makeyourmindup Build 4, the plan approved on 8 Dec 2026; on since
    Krish asked for it on 27 Dec 2026). On, every piece and news item carries the one link save_link builds, except a
    good-news story, which stands in no daily edition; off, a draft carrying one is refused."""

    ON = dict(CONFIG, save_links=dict(CONFIG['save_links'], on=True))

    def with_saves(self, d, cfg=None):
        cfg = cfg or self.ON
        for s in d['sections']:
            if s['kind'] == 'piece':
                s['save_url'] = ed.save_link(f'piece:piece-{s["day"]}', d['edition_date'], cfg)
            if s['kind'] == 'news':
                for g in s['groups']:
                    for i, item in enumerate(g['items']):
                        item['save_url'] = ed.save_link(f'story:2026-11-10/hub-{g["topic"][:3].lower()}-{i}', d['edition_date'], cfg)
        return d

    def test_it_is_on_only_with_krishs_words(self):
        s = LIVE['save_links']
        self.assertEqual(s['on'], bool(s['approved_by']))
        self.assertIn('Substack Brain Food interconnects with this too', s['approved_by'])
        self.assertEqual((s['site'], s['from'], s['src'], s['word']), ('https://www.makeyourmindup.ai/', 'bf', 'edition-{date}', 'Save'))

    def test_the_one_save_link(self):
        url = ed.save_link('story:2026-11-10/hub-2026-11-02', SATURDAY, CONFIG)
        self.assertEqual(url, 'https://www.makeyourmindup.ai/?save=story%3A2026-11-10%2Fhub-2026-11-02&from=bf&src=edition-2026-11-14')
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query))
        self.assertEqual(q, {'save': 'story:2026-11-10/hub-2026-11-02', 'from': 'bf', 'src': 'edition-2026-11-14'})
        self.assertNotIn('utm_', url, 'it lands on the site, which counts by from and src, not on Substack')
        self.assertEqual(ed.save_problems(url, SATURDAY, 'x', CONFIG), [])
        self.assertTrue(ed.save_link('piece:b358e788-209f-427b-a84d-1f79a8ebb430', SATURDAY, CONFIG).startswith('https://www.makeyourmindup.ai/?save=piece%3A'))
        for bad in ('idea:x', 'story:2026-11-10/', 'story:yesterday/x', 'piece:a b', 'https://evil.example', '', None):
            with self.assertRaises(ed.EditionError):
                ed.save_link(bad, SATURDAY, CONFIG)

    def test_while_off_the_draft_is_as_it_was_and_a_save_link_is_refused(self):
        self.assertEqual(problems(draft()), [])
        d = self.with_saves(draft())
        found = problems(d)
        self.assertTrue(found)
        self.assertTrue(all('until Krish approves the Save link' in p for p in found), found)

    def test_while_on_every_piece_and_news_item_carries_it(self):
        bare = ed.check(draft(), cfg=self.ON, kill=CLEAN)['problems']
        pieces = len([s for s in draft()['sections'] if s['kind'] == 'piece'])
        items = sum(len(g['items']) for s in draft()['sections'] if s['kind'] == 'news' for g in s['groups'] if g['topic'] != CONFIG['good_news']['topic'])
        self.assertTrue([g for s in draft()['sections'] if s['kind'] == 'news' for g in s['groups'] if g['topic'] == CONFIG['good_news']['topic']])
        self.assertEqual(len([p for p in bare if 'save_url missing' in p]), pieces + items, bare)
        self.assertEqual(ed.check(self.with_saves(draft()), cfg=self.ON, kill=CLEAN)['problems'], [])

    def test_a_wrong_save_link_is_named(self):
        def one(url):
            d = self.with_saves(draft())
            section(d, 'piece')['save_url'] = url
            return ed.check(d, cfg=self.ON, kill=CLEAN)['problems']
        good = ed.save_link('piece:piece-mon', SATURDAY, self.ON)
        self.assertEqual(one(good), [])
        self.assertTrue(any('src is' in p for p in one(ed.save_link('piece:piece-mon', '2026-11-07', self.ON))))
        self.assertTrue(any('from is' in p for p in one(good.replace('from=bf', 'from=li'))))
        self.assertTrue(any('nowhere else' in p for p in one(good.replace('www.makeyourmindup.ai', 'evil.example'))))
        self.assertTrue(any('built by edition.py save_link' in p for p in one(good + '&utm_source=newsletter')))
        self.assertTrue(any('built by edition.py save_link' in p for p in one(good.replace('piece%3Apiece-mon', 'idea%3Ax'))))

    def test_the_preview_shows_it(self):
        page = ed.render(self.with_saves(draft()), cfg=self.ON)
        self.assertIn('>Save</a>', page)
        self.assertIn('href="https://www.makeyourmindup.ai/?save=piece%3Apiece-mon&amp;from=bf&amp;src=edition-2026-11-14"', page)
        self.assertNotIn('>Save</a>', ed.render(draft()))

    def test_gather_gives_each_piece_and_candidate_its_save_link_only_while_on(self):
        read = ed._fixture_reader(FIXTURE)
        off = ed.gather(MONDAY, read)
        self.assertFalse(any('save_url' in r for r in off['pieces'] + off['candidates']))
        on = ed.gather(MONDAY, read, cfg=self.ON)
        mon = on['pieces'][0]
        self.assertEqual(mon['save_id'], 'piece:' + mon['piece_id'])
        self.assertEqual(mon['save_url'], ed.save_link(mon['save_id'], SATURDAY, self.ON))
        first = on['candidates'][0]
        self.assertEqual(first['save_id'], f'story:{first["days"][0]}/{first["id"]}')
        self.assertEqual(ed.save_problems(first['save_url'], SATURDAY, 'x', self.ON), [])


class TheFridayRun(unittest.TestCase):
    """C5: the guard and the workflow's walls."""

    def test_the_guard_reads_the_saturday_card(self):
        sha = 'a' * 64
        view = {'days': [{'day': 'fri', 'edition': None}, {'day': 'sat', 'edition': {'edition_date': SATURDAY, 'sha256': sha}}]}
        self.assertTrue(we.view_has_edition(view, MONDAY))
        self.assertFalse(we.view_has_edition({'days': [{'day': 'sat', 'edition': None}]}, MONDAY))
        self.assertFalse(we.view_has_edition({'days': [{'day': 'sat', 'edition': {'edition_date': '2026-11-21', 'sha256': sha}}]}, MONDAY))
        self.assertFalse(we.view_has_edition({'days': [{'day': 'sat'}]}, MONDAY))
        self.assertEqual(we.decide(MONDAY, False, lambda m: True)[0], False)
        self.assertEqual(we.decide(MONDAY, False, lambda m: False)[0], True)
        self.assertEqual(we.decide(MONDAY, True, lambda m: True)[0], True)

    def test_the_guard_takes_only_a_typed_monday(self):
        run = subprocess.run([sys.executable, 'scripts/weekly_edition.py', 'check', '--week', '2026-11-10'], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(run.returncode, 2)
        self.assertEqual(run.stdout, '')

    def test_the_workflow_fires_twice_on_friday_writes_records_only_and_is_fenced(self):
        crons = re.findall(r"cron: '([^']+)'", WORKFLOW)
        self.assertEqual(crons, ['17 20 * * 5', '47 23 * * 5'])
        self.assertIn('repository_dispatch:\n    types: [weekly-edition]', WORKFLOW)
        self.assertRegex(WORKFLOW, r'workflow_dispatch:\n\s+inputs:\n\s+week:')
        self.assertIn('python3 scripts/weekly_edition.py "$@" >> "$GITHUB_OUTPUT"', WORKFLOW)
        self.assertRegex(WORKFLOW, r"if: steps\.guard\.outputs\.go == 'true'\n\s+uses: anthropics/claude-code-action")
        self.assertRegex(WORKFLOW, r'permissions:\n  contents: read\n  id-token: write\n')
        self.assertIn('.agents/skills/weekly-edition/SKILL.md', WORKFLOW)
        # The schedule's actor is github-actions[bot] after an auto-merge: without this the action refuses every
        # Friday run (failures.json, edition-run-refused-as-bot). That one bot, never '*'.
        self.assertRegex(WORKFLOW, r"uses: anthropics/claude-code-action@v1\n(?:.*\n){0,10}?\s+allowed_bots: 'github-actions'\n")
        self.assertNotIn("allowed_bots: '*'", WORKFLOW)
        # A scheduled job that runs Claude builds, publishes or bumps no board (tests/no-claude-routines.test.ts), and
        # never pushes or merges.
        steps = '\n'.join(line for line in WORKFLOW.splitlines() if not line.lstrip().startswith('#'))
        self.assertNotRegex(steps, r'board_web\.py|board_feed\.py|git push|gh pr|week_board\.py|publish-web')
        # Only the draft is taken from the run: checked again for its own Saturday, its preview drawn again, filed into
        # the guard's folder whatever the run wrote.
        self.assertIn('python3 scripts/edition/edition.py check "$out/0 Publish/edition.draft.json" --date "$SATURDAY"', WORKFLOW)
        self.assertIn('python3 scripts/edition/edition.py render "$out/0 Publish/edition.draft.json"', WORKFLOW)
        self.assertIn('python3 scripts/post-pack/send.py "$out" --as "3 Posts/$FOLDER"', WORKFLOW)
        self.assertIn('gather --monday "$MONDAY" --out "$RUNNER_TEMP/gathered.json" > /dev/null', WORKFLOW)
        tools = re.search(r'--allowedTools "([^"]+)"', WORKFLOW).group(1).split(',')
        self.assertIn('Bash(python3 scripts/edition/edition.py:*)', tools)
        self.assertIn('Bash(python3 scripts/engine.py GET:*)', tools)
        self.assertFalse([t for t in tools if 'send.py' in t], 'the run never files to the library itself')


class NoPieceWeek(unittest.TestCase):
    """A week with no live piece (config no_piece_week): hold by default, or news_only when Krish chooses it."""

    NEWS_ONLY = {**CONFIG, 'no_piece_week': 'news_only'}

    def gathered(self, cfg=CONFIG, approve=True, keep=()):
        read = ed._fixture_reader(FIXTURE)
        view = read('/view')
        for d in view['days']:
            for p in d['pieces']:
                p['stage']['state'] = 'missed'
            for o in d.get('options') or []:
                if not approve:
                    o['status'] = 'open'

        def answer(path):
            got = view if '/view' in path else read(path)
            return dict(got, steer={'keep': list(keep), 'leave_out': []}) if path.endswith('/edition/news') else got
        return ed.gather(MONDAY, answer, cfg, json.loads((FIXTURE / 'hub-sources.json').read_text(encoding='utf-8')))

    def news_only_draft(self, g):
        """The fixture's draft with its pieces and every unapproved story taken out: each item left names the approved
        story it comes from, and the thread is synthetic words that name none."""
        ids = {a['href']: a['id'] for a in g['approved']}
        d = draft()
        d['sections'] = [s for s in d['sections'] if s['kind'] != 'piece']
        d['preview_text'] = 'Synthetic words for a week whose email carries approved news and nothing else.'
        section(d, 'opener')['text'] = 'This is a test. It has two sentences.'
        section(d, 'contents')['lines'] = ['A question.', 'Some numbers.', 'Some news.']
        thread = section(d, 'thread')
        thread['pieces'] = []
        thread['paragraphs'] = [' '.join(['The invented company paid its invented suppliers in the test.'] * 13), 'Who gets paid next?']
        good = section(d, 'news')['groups'][-1]
        section(d, 'news')['groups'] = [good]
        for item in good['items']:
            item['approved_id'] = ids.get(item['source_url'], 'good:goodnews/1')
        reading, bakery = good['items']
        thread['evidence'] = [{k: v for k, v in reading.items() if k != 'save_url'}]
        section(d, 'numbers')['items'] = [{**{k: v for k, v in bakery.items() if k != 'save_url'}, 'figure': '20 per cent'}]
        d['no_piece'] = {'piece_ran': False, 'drawn_from': sorted({reading['approved_id'], bakery['approved_id']})}
        return d

    def found(self, d, g, cfg=None):
        return ed.check(d, cfg or self.NEWS_ONLY, kill=CLEAN, gathered=g)['problems']

    def test_hold_is_the_default_and_the_week_holds_as_before(self):
        self.assertEqual(CONFIG['no_piece_week'], 'hold')
        self.assertEqual(CONFIG['no_piece_week_rules']['values'], ['hold', 'news_only'])
        g = self.gathered()
        self.assertEqual((g['send_holds'], g['news_only'], len(g['good_news'])), (True, False, 3))
        self.assertTrue(any('no_piece_week is hold' in p for p in self.found(self.news_only_draft(g), g, CONFIG)))
        with self.assertRaises(ed.EditionError):
            ed.no_piece_setting({**CONFIG, 'no_piece_week': 'send'})

    def test_news_only_offers_only_what_he_approved_and_holds_when_that_is_nothing(self):
        g = self.gathered(self.NEWS_ONLY)
        self.assertEqual((g['send_holds'], g['news_only'], g['candidates']), (False, True, []))
        self.assertEqual({a['kind'] for a in g['approved']}, {'good_news'})
        none = self.gathered(self.NEWS_ONLY, approve=False)
        self.assertEqual((none['send_holds'], none['news_only'], none['approved']), (True, False, []))
        first = self.gathered(CONFIG)['candidates'][0]['id']
        kept = self.gathered(self.NEWS_ONLY, approve=False, keep=[first])
        self.assertEqual((kept['news_only'], [c['id'] for c in kept['candidates']], kept['good_news']), (True, [first], []))

    def test_a_story_with_no_address_is_never_on_the_approved_list(self):
        read = ed._fixture_reader(FIXTURE)
        for href in (None, '', 'https://', 'http://example.org/x'):
            view = read('/view')
            next(o for d in view['days'] if d['day'] == 'sat' for o in d['options'])['stories'][0]['href'] = href
            g = ed.gather(MONDAY, lambda path: view if '/view' in path else read(path), CONFIG)
            self.assertEqual([a['id'] for a in g['approved']], ['good:goodnews/2', 'good:goodnews/3'], href)

    def test_a_week_with_a_piece_is_the_same_under_either_setting(self):
        read = ed._fixture_reader(FIXTURE)
        a, b = ed.gather(MONDAY, read, CONFIG), ed.gather(MONDAY, read, self.NEWS_ONLY)
        self.assertEqual({k: v for k, v in a.items() if k != 'no_piece_week'}, {k: v for k, v in b.items() if k != 'no_piece_week'})
        self.assertEqual(ed.check(draft(), self.NEWS_ONLY, kill=CLEAN), ed.check(draft(), CONFIG, kill=CLEAN))

    def test_the_package_says_no_piece_ran_and_so_does_its_preview(self):
        g = self.gathered(self.NEWS_ONLY)
        d = self.news_only_draft(g)
        self.assertEqual(self.found(d, g), [])
        with tempfile.TemporaryDirectory() as t:
            ed.package(d, Path(t), self.NEWS_ONLY, kill=CLEAN, gathered=g)
            pkg = json.loads((Path(t) / '0 Publish' / 'edition.draft.json').read_text(encoding='utf-8'))
            self.assertEqual(pkg['no_piece'], d['no_piece'])
            self.assertIn('No Monday, Wednesday or Friday piece ran this week.', (Path(t) / '0 Publish' / 'edition.preview.html').read_text(encoding='utf-8'))
        self.assertNotIn('No Monday', ed.render(draft()))

    def test_it_never_implies_a_piece_or_an_approval_there_was_not(self):
        g = self.gathered(self.NEWS_ONLY)
        cases = [
            (lambda d: section(d, 'opener').update(text='This is a test. Read this week\'s piece.'), 'implies a piece ran'),
            (lambda d: section(d, 'close').update(text='We published it on Monday.'), 'implies a piece ran'),
            (lambda d: d['no_piece'].update(drawn_from=['good:invented/9']), 'not on this week\'s approved list'),
            (lambda d: d['no_piece'].update(drawn_from=[]), 'it reads'),
            (lambda d: d['no_piece'].update(piece_ran=True), 'it reads'),
            (lambda d: d['sections'].insert(3, section(draft(), 'piece')), 'says no piece ran'),
            (lambda d: section(d, 'thread').update(pieces=['mon']), 'pieces is an empty list'),
            (lambda d: section(d, 'thread').update(evidence=[]), 'at least one approved story'),
            (lambda d: d.pop('no_piece'), '0 piece sections'),
        ]
        for change, why in cases:
            d = self.news_only_draft(g)
            change(d)
            self.assertTrue(any(why in p for p in self.found(d, g)), why)
        d = self.news_only_draft(g)
        self.assertTrue(any('--gathered' in p for p in self.found(d, None)))
        self.assertTrue(any('could not be read in full' in p for p in self.found(d, {**g, 'unread': ['the approvals']})))
        self.assertTrue(any('a piece did go live' in p for p in self.found(d, {**g, 'pieces': [{'day': 'mon'}]})))

    def test_every_item_names_an_approved_story_and_cites_its_own_address(self):
        g = self.gathered(self.NEWS_ONLY)
        items = {'evidence': lambda d: section(d, 'thread')['evidence'][0], 'number': lambda d: section(d, 'numbers')['items'][0],
                 'news': lambda d: section(d, 'news')['groups'][0]['items'][0]}
        for name, item in items.items():
            for change, why in [(lambda x: x.pop('approved_id'), 'approved_id missing'),
                                (lambda x: x.update(approved_id='hub-2026-11-02'), 'hub-2026-11-02 is not on this week\'s approved list'),
                                (lambda x: x.update(source_url='https://example.org/records/news/ai-licence'), 'not the address the approved story')]:
                d = self.news_only_draft(g)
                change(item(d))
                self.assertTrue(any(why in p for p in self.found(d, g)), f'{name}: {why}')
        # The same address however a feed wrote it is the same story; a story used and not listed is refused.
        d = self.news_only_draft(g)
        items['news'](d)['source_url'] += '/?utm_source=feed'
        self.assertEqual(self.found(d, g), [])
        d['no_piece']['drawn_from'].pop()
        self.assertTrue(any('drawn_from lists exactly' in p for p in self.found(d, g)))
        # The part after the question mark names the page on some sites, so it counts; tracking tags do not.
        g = json.loads(json.dumps(g))
        used = section(self.news_only_draft(g), 'news')['groups'][0]['items'][0]['approved_id']
        record = next(a for a in g['approved'] if a['id'] == used)
        plain_href, record['href'] = record['href'], record['href'] + '?id=1&utm_source=feed'
        for query, ok in (('?id=1', True), ('?utm_medium=x&id=1&fbclid=y', True), ('?id=2', False), ('', False)):
            d = self.news_only_draft({**g, 'approved': [{**a, 'href': a['href'].split('?')[0]} for a in g['approved']]})
            for item in (items['evidence'](d), items['news'](d)):
                item['source_url'] = plain_href + query
            self.assertEqual(any('not the address' in p for p in self.found(d, g)), not ok, query)
        # A record with no address is no approval to cite.
        del record['href']
        d = self.news_only_draft({**g, 'approved': [{**a, 'href': a.get('href', plain_href)} for a in g['approved']]})
        self.assertTrue(any(f'{used} carries no address' in p for p in self.found(d, g)))
        # An ordinary week's items carry no such key.
        plain = draft()
        section(plain, 'thread')['evidence'][0]['approved_id'] = 'good:goodnews/1'
        self.assertNotEqual(problems(plain), [])

    def test_a_piece_is_implied_in_ordinary_words_too_and_news_is_not(self):
        g = self.gathered(self.NEWS_ONLY)

        def says(text):
            d = self.news_only_draft(g)
            section(d, 'opener')['text'] = f'This is a test. {text}'
            return [p for p in self.found(d, g) if 'implies a piece ran' in p]
        for text in ['On Monday I wrote an article on this.', 'In my article I argued this.', 'I wrote a piece about it.', 'Last Monday we ran a piece on it.',
                     'Watch Wednesday\'s film.', 'Watch Wednesday\u2019s film.', 'I\u2019ve written about this.', 'We made a video about it.', 'As I said on Friday, it pays.']:
            self.assertTrue(says(text), text)
        for text in ['The studio published its rates on Monday.', 'The new film opens on Friday.', 'A newspaper ran a piece on it.', 'I think it pays.',
                     'Demo Games made a video with it.', 'The charity wrote to its members.']:
            self.assertEqual(says(text), [], text)

    def test_an_option_counts_as_approved_only_with_his_own_answer(self):
        read = ed._fixture_reader(FIXTURE)
        for outcome in (None, {'id': 'passed'}):
            view = read('/view')
            next(o for d in view['days'] if d['day'] == 'sat' for o in d['options'])['outcome'] = outcome
            g = ed.gather(MONDAY, lambda path: view if '/view' in path else read(path), CONFIG)
            self.assertEqual((g['approved'], {x['approved'] for x in g['good_news']}), ([], {False}))

    def test_a_week_that_could_not_be_read_is_never_a_week_with_no_piece(self):
        read = ed._fixture_reader(FIXTURE)
        for key in ('approvals', 'pieces', 'presses', 'posted'):
            view = read('/view')
            view['sources'] = {'approvals': True, 'pieces': True, 'presses': True, 'posted': True, key: False}
            for d in view['days']:
                d['pieces'] = []
            g = ed.gather(MONDAY, lambda path: view if '/view' in path else read(path), self.NEWS_ONLY)
            self.assertEqual((g['news_only'], g['send_holds'], len(g['unread'])), (False, True, 1), key)
            ask = ed.hold_record(dt.date(2026, 11, 14), g, False)
            self.assertEqual(ask['reason'], 'week_not_read')
            self.assertIn('could not be read in full', ask['why'])
            self.assertNotIn('piece went live in the week of', ask['ask']['text'])


class TheHoldAsk(unittest.TestCase):
    """One ask for each held Saturday, under one key, closed once the edition is filed (config hold_ask)."""

    HELD = {'edition_date': SATURDAY, 'send_holds': True, 'no_piece_week': 'hold'}
    AT = dt.datetime(2026, 11, 14, 0, 30, tzinfo=dt.timezone.utc)

    def test_the_key_is_stable_and_a_second_run_updates_the_same_ask(self):
        one = ed.hold_record(dt.date(2026, 11, 14), self.HELD, False, now=self.AT)
        two = ed.hold_record(dt.date(2026, 11, 14), self.HELD, False, before=one, now=self.AT + dt.timedelta(hours=1))
        self.assertEqual((one['key'], two['key']), ('brain-food-held-2026-11-14',) * 2)
        self.assertEqual((two['state'], two['opened_at'], two['updated_at']), ('open', one['opened_at'], '2026-11-14T01:30:00Z'))
        self.assertEqual((one['reason'], one['ask']['due'], one['ask']['due_timezone']), ('no_piece_ran', '2026-11-14T08:00', 'America/New_York'))
        self.assertIn('Saturday 14 November 2026 is therefore held, and nothing will be sent', one['ask']['text'])

    def test_it_closes_when_the_edition_is_filed(self):
        one = ed.hold_record(dt.date(2026, 11, 14), self.HELD, False, now=self.AT)
        done = ed.hold_record(dt.date(2026, 11, 14), None, True, before=one, now=self.AT)
        self.assertEqual((done['key'], done['state'], done['ask'], done['reason']), (one['key'], 'closed', None, 'no_piece_ran'))
        self.assertIsNotNone(done['closed_at'])

    def test_it_says_why_and_never_claims_to_be_on_his_list(self):
        texts = [ed.hold_record(dt.date(2026, 11, 14), g, False)['ask']['text'] for g in
                 (self.HELD, {**self.HELD, 'no_piece_week': 'news_only'}, None, {**self.HELD, 'send_holds': False})]
        # Where to answer, how long the answer lasts, and that the run must be started again (a run's page takes no reply).
        self.assertNotRegex(texts[0], r'\breply "')
        for said in ('open a Claude session for the content-engine repository and type "news only" there', 'lasts for every later week with no piece until you change it back',
                     'must then be started again by hand', 'growth-makeyourmindup, refuses one with no piece today'):
            self.assertIn(said, texts[0])
        self.assertIn('no story was approved', texts[1])
        self.assertIn('ended without filing one', texts[2])
        self.assertEqual(texts[2], texts[3])
        one = ed.hold_record(dt.date(2026, 11, 14), self.HELD, False)
        self.assertEqual((one['on_his_list'], one['store']), (False, None))
        self.assertIn('This ask is not on his actions list.', ed.hold_words(one))
        for t in texts:
            self.assertNotIn(ed.EM_DASH, t)

    def test_it_refuses_another_week(self):
        with self.assertRaises(ed.EditionError):
            ed.hold_record(dt.date(2026, 11, 13), None, False)
        with self.assertRaises(ed.EditionError):
            ed.hold_record(dt.date(2026, 11, 14), None, False, before={'key': 'brain-food-held-2026-11-21'})

    def test_a_gathered_file_that_is_not_this_weeks_or_not_whole_counts_as_none(self):
        none = ed.hold_record(dt.date(2026, 11, 14), None, False, now=self.AT)
        for bad in ({**self.HELD, 'edition_date': '2026-11-07'}, {**self.HELD, 'unread': 'the approvals'}, {**self.HELD, 'unread': 5},
                    {**self.HELD, 'unread': [None]}, {**self.HELD, 'unread': None}, [1]):
            self.assertEqual(ed.hold_record(dt.date(2026, 11, 14), bad, False, now=self.AT), none, bad)
        self.assertEqual(none['reason'], 'not_drafted')
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / 'g.json').write_text('{"edition_date": "2026-11-07", "send_holds": true}', encoding='utf-8')
            run = cli('hold', '--date', SATURDAY, '--gathered', str(Path(t) / 'g.json'), '--out', str(Path(t) / 'o.json'))
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertEqual(json.loads((Path(t) / 'o.json').read_text(encoding='utf-8'))['state'], 'open')

    def test_the_command_writes_one_record_and_the_workflow_runs_it_without_claude(self):
        with tempfile.TemporaryDirectory() as t:
            out, summary = Path(t) / 'hold.json', Path(t) / 'summary.md'
            for extra in ([], ['--filed']):
                run = cli('hold', '--date', SATURDAY, '--gathered', str(Path(t) / 'missing.json'), '--out', str(out), '--summary', str(summary), *extra)
                self.assertEqual(run.returncode, 0, run.stderr)
            self.assertEqual(json.loads(out.read_text(encoding='utf-8'))['state'], 'closed')
            self.assertIn('One thing for Krish to decide', summary.read_text(encoding='utf-8'))
        # A gathered week that cannot be read as JSON never fails the step, filed or not.
        with tempfile.TemporaryDirectory() as t:
            for name, text, extra in [('half.json', '{"edition_date": ', ['--filed']), ('half.json', '{"edition_date": ', []), ('list.json', '[1]', []),
                                      ('other.json', '{"edition_date": "2026-11-07"}', ['--filed'])]:
                (Path(t) / name).write_text(text, encoding='utf-8')
                out = Path(t) / f'{name}{len(extra)}.out'
                run = cli('hold', '--date', SATURDAY, '--gathered', str(Path(t) / name), '--out', str(out), *extra)
                self.assertEqual(run.returncode, 0, run.stderr)
                self.assertEqual(json.loads(out.read_text(encoding='utf-8'))['state'], 'closed' if extra else 'open')
        step = WORKFLOW.split('- name: The one ask for Krish when the edition is held')[1].split('- name:')[0]
        self.assertIn('hold --date "$SATURDAY"', step)
        self.assertIn("github.event.schedule != '17 20 * * 5'", step)
        self.assertNotRegex(step, r'claude-code-action|send\.py|TOKEN')


if __name__ == '__main__':
    unittest.main()


class PreviewTwin(unittest.TestCase):
    """The news route's preview (apps/control-plane/api/board/_editionPreview.ts) is this module's twin: both answer
    tests/fixtures/edition/preview-twin.json, so the week Krish steers in Control Centre's Brain Food drawer is the week
    the drafter is handed (Ruling, Krish, 2026-12-17)."""

    def test_the_twin_fixture_is_what_hub_candidates_and_fill_of_answer(self):
        fx = json.loads((ROOT / 'tests' / 'fixtures' / 'edition' / 'preview-twin.json').read_text(encoding='utf-8'))
        hub = json.loads((FIXTURE / 'hub-week.json').read_text(encoding='utf-8'))
        heads_cfg = json.loads(REAL_HUB_SOURCES.read_text(encoding='utf-8'))
        start, end = ed.news_window(ed.monday_arg(fx['week']), CONFIG)
        for case in fx['cases']:
            answer = dict(hub, radar=fx['moves'], radar_read=True, steer=fx['steers'][case['steer']])
            c, left, h = ed.hub_candidates(answer, start, end, CONFIG, heads_cfg, fx['mixes'][case['mix']])
            self.assertEqual([[x['id'], x['bucket'], x.get('kept_by_krish', False)] for x in c], case['candidates'], case['mix'] + case['steer'])
            self.assertEqual(left, case['left_out'])
            self.assertEqual({k: h['mix_fill'][k] for k in ('ids', 'want', 'got', 'short', 'kept')}, case['fill'])
