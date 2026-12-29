"""scripts/post-pack/lookalike.py weekly: the Saturday inspo job. Pointer records of the Instagram inspo sheet's new rows
for Control Center's trend store, and the week's Signals reading, built from fixed templates with no model call.
content-engine is a public trend caller, so a pointer carries a title, a link, two dates, the story key and enum codes,
never a caption, a snippet or any free text. Every post here is invented."""
import json
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts' / 'post-pack'))
sys.path.insert(0, str(ROOT / 'tests'))
import lookalike  # noqa: E402
from lookalike_test import CAPTION_AND_TIME, GRID, row, workbook  # noqa: E402

WEEK = '2026-12-28'
CAPTION = 'An invented caption that must never leave the sheet'
SLIDE_WORDS = 'Slide 1: invented slide words never sent | Slide 2: more invented words never sent'
NO_EXACT = 'Exact publication timestamp unavailable. Full caption; visual text unreviewed'


def wrow(n, published, retrieved, status=CAPTION_AND_TIME, kind='Reel', **kw):
    r = row(n, published=published, retrieved=retrieved, kind=kind, pages=0, status=status, slides=SLIDE_WORDS, **kw)
    r[12] = f'{CAPTION} {n}'  # the Full caption column
    return r


def rows():
    return [
        # New since go-live, exact Published: pointers.
        wrow(1, datetime(2026, 12, 22, 9), datetime(2026, 12, 23, 7), entities='Nvidia; Jensen Huang', headline='Nvidia shows a chip'),
        wrow(2, datetime(2026, 12, 22, 15), datetime(2026, 12, 24, 7), entities='Nvidia; Jensen Huang', headline='Nvidia chip shown',
             account='@otheraccount', url='https://www.instagram.com/otheraccount/reel/post2/?igsh=abc'),
        wrow(3, datetime(2026, 12, 24, 8), datetime(2026, 12, 25, 7), status=GRID, entities='Acme'),  # partial, still a pointer
        # Excluded: retrieved before go-live (the 16 Nov backfill and the day before go-live).
        wrow(4, datetime(2026, 11, 10, 9), datetime(2026, 11, 16, 6), entities='Old'),
        wrow(5, datetime(2026, 12, 17, 9), datetime(2026, 12, 17, 23, 59), entities='Old'),
        # Excluded: no Published, or a capture that says its time is not exact.
        wrow(6, None, datetime(2026, 12, 23, 8), entities='Undated'),
        wrow(7, datetime(2026, 12, 23, 9), datetime(2026, 12, 23, 9), status=NO_EXACT, entities='Inexact'),
        # Excluded: retrieved on or after the Monday (the next week's job takes it).
        wrow(8, datetime(2026, 12, 27, 9), datetime(2026, 12, 28, 0, 1), entities='Later'),
    ]


INSIGHTS = [['https://www.instagram.com/someone/p/post1/', '@someone', None, None, 'H', 'Chips', 'Future claim or prediction; Evidence or source cited',
             'Nvidia', 'Now', 'The maker', 'Reel', 'Visual/audio review pending', 2]]


def book_bytes():
    r = rows()
    r[0][14] = 'https://www.instagram.com/someone/p/post1/'
    return workbook(r, insights=INSIGHTS, sources=[['@someone', '', 'AI news', '48 hours', None, None, datetime(2026, 12, 1), '']],
                    theme_rows=[['Chips', 'Fast hardware', 'https://www.instagram.com/someone/p/post1/', 'Caption-derived']])


def build(data=None):
    data = data or book_bytes()
    book = lookalike.parse_book(data, lookalike.date.fromisoformat(WEEK))
    pointers = lookalike.pointer_rows(book['posts'], WEEK)
    title, content = lookalike.weekly_reading(book, WEEK, len(data), pointers)
    return book, pointers, title, content, data


class PointerTest(unittest.TestCase):
    def test_new_rows_only_each_retrieved_after_go_live_with_an_exact_published_time(self):
        book, pointers, *_ = build()
        by_url = {p['url']: p for p in pointers}
        self.assertEqual(sorted(by_url), ['https://www.instagram.com/p/post1/', 'https://www.instagram.com/p/post3/',
                                          'https://www.instagram.com/reel/post2/'])
        posts = {lookalike.canonical_post_url(p['url']): p for p in book['posts']}
        for o in pointers:
            post = posts[o['url']]
            self.assertEqual(o['observed_on'], post['retrieved'][:10], 'observed_on is the Retrieved date')
            self.assertGreater(post['retrieved'], lookalike.GO_LIVE, 'only rows retrieved after go-live')
            self.assertTrue(o['published_at'], 'no pointer lacks a Published time')
            self.assertEqual(o['published_at'], post['published'])
            self.assertFalse(o['surfaced'])
            self.assertEqual((o['collector'], o['origin'], o['source_host']), ('content-engine/instagram-inspo', 'instagram', 'instagram.com'))
            self.assertEqual(o['story_key'], post['story_key'])
        self.assertEqual(by_url['https://www.instagram.com/p/post3/']['raw']['reliance'], 'partial', 'reliance travels as a code')
        self.assertEqual(by_url['https://www.instagram.com/p/post1/']['raw']['claim_kind'], 'prediction_cited')

    def test_no_field_holds_a_caption_a_snippet_or_free_text(self):
        _, pointers, *_ = build()
        self.assertTrue(pointers)
        for o in pointers:
            self.assertEqual(set(o), {'observed_on', 'origin', 'collector', 'title', 'url', 'source_host', 'published_at',
                                      'story_key', 'surfaced', 'raw'})
            self.assertNotIn('snippet', o)
            self.assertEqual(set(o['raw']), set(lookalike.POINTER_RAW_KEYS), 'raw holds the three enum codes and nothing else')
            for v in o['raw'].values():
                self.assertTrue(v is None or lookalike.POINTER_CODE.fullmatch(v), v)
            blob = json.dumps(o)
            for words in (CAPTION, 'invented slide words', 'What post', 'The maker', 'Chips'):
                self.assertNotIn(words, blob)
        self.assertEqual(pointers[1]['url'], 'https://www.instagram.com/reel/post2/', 'the canonical URL, without the tracking query')

    def test_the_same_sheet_gives_the_same_records_and_reading(self):
        data = book_bytes()  # one sheet: a workbook saved twice carries two save times, and so two sizes
        a, b = build(data), build(data)
        self.assertEqual(a[1], b[1])
        self.assertEqual(a[3], b[3])
        self.assertEqual(lookalike.reading_material(WEEK, a[2], a[3]), lookalike.reading_material(WEEK, b[2], b[3]))

    def test_backfill_vocabulary_and_legacy_claims_can_mix(self):
        cases = {'Reported story or commentary': 'report', 'Reported roundup': 'report',
                 'Demonstration': 'demo', 'Tutorial': 'tutorial', 'Product announcement': 'release',
                 'Prediction': 'prediction', 'Satire': 'satire',
                 'Prediction; Demonstration or example; Future claim or prediction': 'prediction_demo',
                 'Tutorial; Unseen value': 'tutorial_other'}
        for label, expected in cases.items():
            self.assertEqual(lookalike.claim_kind_code(label), expected, label)

    def test_claim_kinds_become_short_codes(self):
        self.assertEqual(lookalike.claim_kind_code('Report or commentary'), 'report')
        self.assertEqual(lookalike.claim_kind_code('Demonstration or example; Future claim or prediction'), 'prediction_demo')
        self.assertEqual(lookalike.claim_kind_code('See source caption and claim fields'), 'other')
        self.assertIsNone(lookalike.claim_kind_code(''))

    def test_posting_sends_batches_and_names_each_refusal(self):
        sent = []

        def post(url, body, token):
            sent.append((url, len(body['observations'])))
            return 200, {'observations': {'inserted': 1, 'duplicate': 1, 'refused': 1, 'refusals': [{'index': 2, 'reason': 'invalid_pointer_raw'}]}}

        _, pointers, *_ = build()
        lines, ok = lookalike.post_pointers(pointers * 200, 'not-a-real-token', origin='https://cc.example', post=post)
        self.assertEqual(sent, [('https://cc.example/api/trends/content-engine', 500), ('https://cc.example/api/trends/content-engine', 100)])
        self.assertFalse(ok, 'a refusal is a failed run')
        self.assertIn('  refused row 3: invalid_pointer_raw', lines)
        self.assertFalse(any('not-a-real-token' in line for line in lines))


class ReadingTest(unittest.TestCase):
    def test_the_reading_says_each_section_from_fixed_templates(self):
        _, pointers, title, content, data = build()
        self.assertEqual(title, f'Signals reading, week of {WEEK}')
        for head in ('## New stories', '## Claim kinds', '## Held', '## Themes', '## Sources', '## Sheet size',
                     '## Insights rows missing', '## Pointer records'):
            self.assertIn(head, content)
        self.assertIn('https://www.instagram.com/p/post1/', content, 'a new story lists its links')
        self.assertIn('2 posts from 2 accounts', content, 'two posts about one event are one story')
        self.assertIn('prediction and names its evidence or source (`prediction_cited`): 1', content)
        self.assertIn('capture marked partial: 1', content, 'the held list gives its reason as a fixed phrase')
        self.assertIn('Source overdue: someone', content)
        self.assertIn(f'{len(data):,} bytes', content)
        self.assertIn('Chips: 1 of its posts', content)
        self.assertIn(f'{len(pointers)} new rows', content)
        for words in (CAPTION, 'invented slide words', 'What post'):
            self.assertNotIn(words, content, 'the reading never carries a caption, slides or the workbook summary')

    def test_the_material_files_on_the_monday_as_research(self):
        _, _, title, content, _ = build()
        m = lookalike.reading_material(WEEK, title, content)
        self.assertEqual((m['week'], m['day'], m['kind'], m['role']), (WEEK, 'mon', 'research', 'research'))
        self.assertTrue(m['material_key'].startswith(f'inspo-weekly:{WEEK}:'))


class CommandTest(unittest.TestCase):
    def test_a_dry_run_is_the_default_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'sheet.xlsx'
            path.write_bytes(book_bytes())
            calls = []
            code, lines = lookalike.weekly(WEEK, sheet_file=str(path), post=lambda *a: calls.append(a), store=lambda b: calls.append(b))
            self.assertEqual(code, 0)
            self.assertEqual(calls, [], 'nothing posted or filed')
            self.assertIn('dry run: nothing posted or filed (pass --write to do both)', lines)
            self.assertIn('POST /api/trends/content-engine', lines)
            code, quiet = lookalike.weekly(WEEK, sheet_file=str(path), summary=True)
            self.assertEqual(len(quiet), 2, 'a summary prints counts only')
            self.assertNotIn('instagram.com/p/', '\n'.join(quiet))

    def test_write_posts_the_pointers_and_files_the_reading(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'sheet.xlsx'
            path.write_bytes(book_bytes())
            posted, filed = [], []
            code, lines = lookalike.weekly(
                WEEK, sheet_file=str(path), write=True, token='not-a-real-token',
                post=lambda url, body, token: posted.append(body) or (200, {'observations': {'inserted': len(body['observations']), 'duplicate': 0, 'refused': 0, 'refusals': []}}),
                store=lambda body: filed.append(body) or (201, {'material': {'id': 'm1'}}))
            self.assertEqual(code, 0, lines)
            self.assertEqual(len(posted[0]['observations']), 3)
            self.assertEqual(filed[0]['kind'], 'research')
            self.assertIn(f'reading: filed on {WEEK} (mon) as research', lines)

    def test_daily_sync_is_reliable_only_and_never_files_the_reading(self):
        from datetime import timezone
        with tempfile.TemporaryDirectory() as tmp:
            now = datetime(2026, 12, 26, tzinfo=timezone.utc)
            path = Path(tmp) / 'sheet.xlsx'
            path.write_bytes(book_bytes())
            posted = []
            for write in (False, True):
                code, lines = lookalike.weekly(
                    WEEK, sheet_file=str(path), pointers_only=True, now=now, write=write, token='fake',
                    post=lambda url, body, token: posted.append(body) or (200, {'observations': {'inserted': 2}}),
                    store=lambda body: self.fail('daily sync tried to file a reading'))
                self.assertEqual(code, 0, lines)
                self.assertNotIn('instagram.com', str(lines))
                self.assertEqual(len(posted), int(write))
            self.assertEqual(len(posted[0]['observations']), 2)

    def test_silent_short_write_fails(self):
        for tally in ({}, {'inserted': 1}, {'inserted': 1, 'refused': 1}):
            _, ok = lookalike.post_pointers([{}, {}], 'fake', origin='https://cc.example',
                                             post=lambda *a: (200, {'observations': tally}))
            self.assertFalse(ok)

    def test_the_cli_refuses_write_with_dry_run(self):
        self.assertEqual(lookalike.main(['weekly', WEEK, '--write', '--dry-run', '--file', '/nonexistent']), 1)


if __name__ == '__main__':
    unittest.main()
