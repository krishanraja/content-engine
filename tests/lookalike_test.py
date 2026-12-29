"""scripts/post-pack/lookalike.py: his Instagram inspo sheet read for the lookalike step of the Sunday ideas run, and the
patterns the run draws from it checked against what the sheet holds. Krish, 2026-11-16: "we also need to build a
lookalike model of stories that pull from the latest in [the Instagram inspo sheet] and then go and find similar if not
better stories on the web." Every post here is invented."""
import json
import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from io import BytesIO
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts' / 'post-pack'))
import lookalike  # noqa: E402

INSIGHT_HEAD = ['Post URL', 'Account', 'Published (UTC)', 'Week starting (UTC)', 'Headline', 'Topic tags', 'Claim kind',
                'Named entities', 'Time horizon', 'Evidence cue', 'Media type', 'Review state', 'Posts row']
HEAD = ['Post ID', 'Published (UTC)', 'Retrieved (UTC)', 'Type', 'Pages', 'Capture status', 'Headline', 'Faithful summary',
        'Future-of-AI claims', 'Named entities', 'Time horizon', 'Evidence or source named', 'Full caption',
        'Carousel slide text (ordered)', 'Post URL', 'Account']


def workbook(rows, themes=True, titled=False, insights=None, sources=None, theme_rows=None):
    import openpyxl
    book = openpyxl.Workbook()
    posts = book.active
    posts.title = 'Posts'
    if titled:  # the live sheet's shape (16 Nov): a blank row, its title, a note and a blank row over the headings
        for r in ([], ['Instagram inspo'], ['Captured from the profiles he follows.'], []):
            posts.append(r)
    posts.append(HEAD)
    for r in rows:
        posts.append(r)
    if themes:
        t = book.create_sheet('Themes')
        if titled:
            for r in ([], ['Instagram inspo: themes'], ['A note.'], [], ['Posts captured', 4000], ['Profiles', 12], []):
                t.append(r)
        t.append(['Theme', 'Why it travels'] + (['Supporting source URLs', 'Evidence caveat'] if theme_rows else []))
        for r in theme_rows or [['Robots at work', 'People like seeing the robot fail first']]:
            t.append(r)
    if insights is not None:
        i = book.create_sheet('Insights')
        i.append(['Caption-derived analytical index'])
        i.append([])
        i.append(INSIGHT_HEAD)
        for r in insights:
            i.append(r)
    if sources is not None:
        src = book.create_sheet('Sources')
        src.append(['Account', 'Profile URL', 'Coverage', 'Review cadence', 'Backfill start (UTC)', 'Backfill state',
                    'Last profile verification (UTC)', 'Notes'])
        for r in sources:
            src.append(r)
    out = BytesIO()
    book.save(out)
    return out.getvalue()


CAPTION_AND_TIME = 'Full caption and exact time; visual text and audio unreviewed'
FULL_MEDIA = 'Complete caption and ordered OCR of every slide'
GRID = 'Partial: grid capture; caption captured. Publication time, slide text and transcript were not exposed.'
SLIDES = 'Slide 1: A claim that stops you | Slide 2: The proof behind it | Slide 3: What to try'


def row(n, published=None, retrieved=datetime(2026, 11, 16, 6, 0), kind='Carousel', pages=5, status=None, slides=SLIDES,
        account='@someone', url=None, headline=None, entities='Acme'):
    status = status or ((FULL_MEDIA if published else 'Complete caption and ordered OCR of every slide; publication time unavailable')
                        if 'carousel' in str(kind).lower() else (CAPTION_AND_TIME if published else GRID))
    return [f'p{n}', published, retrieved, kind, pages, status, headline or f'Headline {n}', f'What post {n} says.', '', entities, 'now',
            'a paper', 'caption', slides, url or f'https://www.instagram.com/someone/p/post{n}/', account]


TODAY = date(2026, 11, 16)
XLSX = lookalike.XLSX_TYPE


class PrepareTest(unittest.TestCase):
    def test_backfills_do_not_refresh_the_week_or_crowd_out_a_stronger_capture(self):
        rows = [row(1, datetime(2026, 11, 10)), row(2, datetime(2026, 11, 9)),
                row(3, datetime(2026, 11, 17)), row(4, datetime(2026, 11, 15), status=GRID,
                                                    url='https://www.instagram.com/reel/post1/?ref=abc')]
        posts = lookalike.parse_sheet(workbook(rows))[0]
        for order in (posts, posts[::-1]):
            fresh = lookalike.freshness(order, TODAY)
            self.assertEqual(fresh['rows_last_7_days'], 1)
            self.assertEqual(fresh['newest_published'][:10], '2026-11-10')
            self.assertEqual(fresh['capture']['retrieved_last_7_days'], 2)

    def test_comparisons_use_the_whole_sheet_and_only_public_eligible_pool_ids(self):
        rows = [row(n, datetime(2026, 11, 16), kind='Post', pages=1) for n in range(110)]
        rows.extend([row(201, datetime(2026, 11, 11), headline='A music licence for singers', entities='Sound', kind='Post', pages=1),
                     row(202, datetime(2026, 10, 15), headline='Authors ask for royalties', entities='Sound'),
                     row(203, datetime(2026, 11, 15), status=GRID, headline='Unusable licence')])
        item = {'source_kind': 'inspo', 'inspiration_origin': 'mymu_weekly', 'idea': 'A newspaper wins copyright case',
                'id': 'digest', 'source_url': 'https://example.com/press'}
        sources = {'week_start': '2026-11-23', 'series': [{'pool': [item]}], 'unassigned': [
            dict(item, id='other', inspiration_origin='newsletter', idea='Press licence changed'),
            dict(item, id='private', inspiration_origin='content_seed', idea='Restricted licence', source_url=''),
            dict(item, id='dropped', near_drop={'id': 'x'}, idea='Rejected licence', source_url=None)]}
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / '2026-11-23-week'
            folder.mkdir()
            (folder / 'sources.json').write_text(json.dumps(sources))
            path, lines = lookalike.prepare('2026-11-23', call_bytes=lambda p: (200, workbook(rows), XLSX), plans=tmp, today=TODAY)
            data = json.loads(path.read_text())
        self.assertNotIn('p201', [p['post_id'] for p in data['posts']])
        leads = data['idea_leads']
        self.assertEqual(leads['coverage']['permission']['this_week'], 1)
        self.assertEqual(leads['backfilled_context'], 1)
        self.assertEqual(len(leads['comparisons']), 1)
        pair = leads['comparisons'][0]
        self.assertEqual(pair['pool_ids'], ['digest'])
        self.assertTrue(pair['context_only'])
        self.assertIn('post201', pair['lead']['url'])
        self.assertIn('post202', pair['compare']['url'])
        self.assertNotIn('licence', str(lines))

    def test_an_old_story_repeated_this_week_is_not_a_new_story(self):
        older = {'story_id': 'one', 'headline': 'The same agent', 'reliance': 'caption_and_time',
                 'url': 'https://www.instagram.com/p/first/', 'published': '2026-11-08', 'retrieved': '2026-11-16'}
        again = dict(older, published='2026-11-15', url='https://www.instagram.com/p/second/')
        got = lookalike.idea_leads([again, older], {}, TODAY)
        self.assertEqual((got['stories'], got['previous_stories']), (0, 1))
        self.assertEqual(got['comparisons'], [])

    def test_the_newest_posts_by_published_only_with_how_fresh_the_sheet_is(self):
        # Published dates events; Retrieved dates captures. A row with no Published date is never ranked.
        rows = [row(1, published=datetime(2026, 11, 14, 9)), row(2, published=datetime(2026, 10, 1)), row(3)]  # row 3: no Published
        rows += [row(n, published=datetime(2026, 9, 1), kind='Post', pages=None) for n in range(4, 110)]
        with tempfile.TemporaryDirectory() as tmp:
            path, lines = lookalike.prepare('2026-11-23', call_bytes=lambda p: (200, workbook(rows), XLSX), plans=tmp, today=TODAY)
            data = json.loads(path.read_text())
        self.assertEqual(data['source'], 'sheet')
        self.assertEqual(len(data['posts']), lookalike.NEWEST)
        self.assertEqual([p['post_id'] for p in data['posts'][:3]], ['p1', 'p2', 'p4'], 'ranked by Published only')
        self.assertNotIn('p3', [p['post_id'] for p in data['posts']], 'Retrieved never stands in for Published')
        self.assertEqual(data['freshness'], {'clock': 'published', 'newest_published': '2026-11-14T09:00:00Z', 'rows_total': 109,
                                             'rows_dated': 108, 'rows_last_7_days': 1,
                                             'capture': {'newest_retrieved': '2026-11-16T06:00:00Z', 'retrieved_last_7_days': 109}})
        self.assertEqual(data['themes'], [{'Theme': 'Robots at work', 'Why it travels': 'People like seeing the robot fail first'}])
        self.assertEqual(data['warnings'], [])
        self.assertIn('sheet, 100 of 109 posts, 1 themes', lines[0])
        self.assertIn('newest retrieved 2026-11-16T06:00:00Z (capture history)', lines[0])

    def test_reels_survive_a_busy_week_of_photo_posts_without_changing_the_lookalike_sample(self):
        import meme_templates as mt
        rows = [row(n, published=datetime(2026, 11, 15), kind='Post', pages=None) for n in range(120)]
        rows += [row(200, published=datetime(2026, 11, 12), kind='Video', pages=None, headline='POV: agent at work'),
                 row(201, published=datetime(2026, 11, 11), kind='Video', pages=None, headline='Relatable meme',
                     status='Caption and exact time captured. Audio reviewed.'),
                 row(202, published=datetime(2026, 8, 1), kind='Video', pages=None, headline='Old meme')]
        with tempfile.TemporaryDirectory() as tmp:
            path, _ = lookalike.prepare('2026-11-23', call_bytes=lambda p: (200, workbook(rows), XLSX), plans=tmp, today=TODAY)
            data = json.loads(path.read_text())
            self.assertEqual(len(data['posts']), lookalike.NEWEST)
            self.assertEqual(len(data['meme_videos']), 2)
            path, _ = mt.gather('2026-11-23', plans=tmp, today=TODAY, network=False)
            got = json.loads(path.read_text())
            self.assertEqual(len(got['candidates']), 1)
            self.assertIn('post201', got['candidates'][0]['clip']['page'])
            self.assertEqual(got['needs_audio_review'], [{'url': rows[-3][-2], 'published': '2026-11-12'}])

    def test_a_fresh_capture_of_old_posts_is_still_a_stale_sheet(self):
        # Retrieved today, Published a month ago: the capture is new, the news is not.
        old = [row(1, published=datetime(2026, 10, 14), retrieved=datetime(2026, 11, 16, 6))]
        fresh = lookalike.freshness(lookalike.parse_sheet(workbook(old))[0], TODAY)
        self.assertEqual(fresh['capture']['newest_retrieved'], '2026-11-16T06:00:00Z')
        self.assertTrue(lookalike.stale_warning(fresh, TODAY).startswith("Stale sheet: the Instagram inspo sheet's newest Published row is 2026-10-14"))
        none = lookalike.freshness(lookalike.parse_sheet(workbook([row(2)]))[0], TODAY)
        self.assertIn('newest Published row is none', lookalike.stale_warning(none, TODAY))

    def test_the_sheets_newest_carousels_come_with_the_newest_posts_when_other_posts_crowd_them_out(self):
        # 16 Nov: the newest rows were Posts and Reels, so the newest 100 held no carousel and no Saturday option (each
        # modelled on a sheet carousel) could pass the 30 Nov or 7 Dec gate. Only a carousel a card flow can be read
        # from comes with them: never an unverified post, never a carousel whose slides were not captured.
        rows = [row(n, published=datetime(2026, 11, 15), kind='Post', pages=None) for n in range(1, 106)]
        rows += [row(n, published=datetime(2026, 10, 1), kind='Carousel', pages=6) for n in range(200, 240)]
        rows += [row(n, published=datetime(2026, 10, 2), kind='Post (image/carousel unverified)', pages=None) for n in range(300, 305)]
        rows += [row(n, published=datetime(2026, 10, 3), kind='Carousel', pages=4, slides='') for n in range(400, 403)]
        with tempfile.TemporaryDirectory() as tmp:
            path, _ = lookalike.prepare('2026-12-07', call_bytes=lambda p: (200, workbook(rows), XLSX), plans=tmp, today=TODAY)
            data = json.loads(path.read_text())
        posts = data['posts']
        self.assertEqual(len(posts), lookalike.NEWEST + lookalike.NEWEST_CAROUSELS)
        self.assertFalse(any(lookalike.is_carousel(p) for p in posts[:lookalike.NEWEST]), 'the newest 100 are Posts')
        self.assertTrue(all(lookalike.card_flow_ready(p) for p in posts[lookalike.NEWEST:]))
        self.assertEqual({p['post_id'][:2] for p in posts[lookalike.NEWEST:]}, {'p2'})
        self.assertEqual(len({p['url'] for p in posts}), len(posts), 'no post twice')

    def test_a_sheet_read_again_keeps_the_posts_the_week_already_names(self):
        # 22 Dec: the week of 28 Dec, read again four days on, had lost seven of the posts its options name to newer rows.
        rows = [row(n, published=datetime(2026, 11, 15), kind='Post', pages=None) for n in range(1, 106)]
        rows.append(row(500, published=datetime(2026, 11, 1), kind='Post', pages=None))
        named = next(p['url'] for p in lookalike.parse_sheet(workbook(rows))[0] if p['post_id'] == 'p500')
        with tempfile.TemporaryDirectory() as tmp:
            def read():
                path, _ = lookalike.prepare('2026-12-07', call_bytes=lambda p: (200, workbook(rows), XLSX), plans=tmp, today=TODAY)
                return path, [p['url'] for p in json.loads(path.read_text())['posts']]
            path, before = read()
            self.assertNotIn(named, before)
            made_up = 'https://www.instagram.com/p/NOTINTHESHEET/'
            (path.parent / 'ideas.json').write_text(json.dumps({'days': {'mon': [{'lookalike': {'beats': named}}]},
                                                                'offdays': {'tue': [{'lookalike': {'beats': made_up}}]}}))
            _, after = read()
        self.assertEqual(after, before + [named], 'the named post comes back; one the sheet does not hold never does')

    def test_a_stale_sheet_is_a_warning_never_a_quiet_skip(self):
        old = [row(1, published=datetime(2026, 11, 1), retrieved=datetime(2026, 11, 2))]
        with tempfile.TemporaryDirectory() as tmp:
            path, lines = lookalike.prepare('2026-11-23', call_bytes=lambda p: (200, workbook(old), XLSX), plans=tmp, today=TODAY)
            data = json.loads(path.read_text())
        self.assertEqual(len(data['warnings']), 1)
        self.assertTrue(data['warnings'][0].startswith('Stale sheet: '))
        self.assertTrue(any(line.startswith('  WARNING: Stale sheet') for line in lines))

    def test_when_the_sheet_cannot_be_read_it_says_why_and_uses_the_gathered_feed(self):
        feed = [{'title': 'A feed post', 'excerpt': 'It says.', 'account': '@a', 'url': 'https://www.instagram.com/p/feed1/', 'at': '2026-11-15T10:00:00+00:00'},
                {'title': 'No link', 'excerpt': 'x', 'url': None, 'at': '2026-11-15T10:00:00+00:00'}]
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / '2026-11-23-week'
            folder.mkdir()
            (folder / 'sources.json').write_text(json.dumps({'inspiration': {'lookalike_feed': feed, 'feed': []}}))
            path, _ = lookalike.prepare('2026-11-23', call_bytes=lambda p: (502, b'{"ok":false,"error":"sheet_unreadable"}', 'application/json'),
                                        plans=tmp, today=TODAY)
            data = json.loads(path.read_text())
            self.assertEqual(data['source'], 'feed_fallback')
            self.assertIn('HTTP 502', data['reason'])
            self.assertEqual([p['url'] for p in data['posts']], ['https://www.instagram.com/p/feed1/'])
            self.assertTrue(data['warnings'][0].startswith('Feed fallback: '))
            (folder / 'sources.json').unlink()
            with self.assertRaises(lookalike.LookalikeError):
                lookalike.prepare('2026-11-23', call_bytes=lambda p: (502, b'', 'application/json'), plans=tmp, today=TODAY)

    def test_an_answer_that_is_not_a_workbook_is_never_read_as_an_empty_sheet(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / '2026-11-23-week'
            folder.mkdir()
            (folder / 'sources.json').write_text(json.dumps({'inspiration': {'feed': [{'title': 't', 'url': 'https://www.instagram.com/p/f/', 'at': None}]}}))
            path, _ = lookalike.prepare('2026-11-23', call_bytes=lambda p: (200, b'<html>sign in</html>', 'text/html'), plans=tmp, today=TODAY)
            self.assertIn('not a workbook', json.loads(path.read_text())['reason'])
            path, _ = lookalike.prepare('2026-11-23', call_bytes=lambda p: (200, b'PK not really', XLSX), plans=tmp, today=TODAY)
            self.assertIn('openpyxl can read', json.loads(path.read_text())['reason'])


def pattern(n, **kw):
    return dict({'id': f'p{n}', 'pattern': 'A robot fails at a human job, then wins.', 'why_it_travels': 'People share a robot that slips.',
                 'aim': 'humour', 'examples': ['https://instagram.com/p/post1'], 'search_briefs': ['robots failing at work, this week']}, **kw)


class CheckTest(unittest.TestCase):
    given = {'posts': [{'url': 'https://www.instagram.com/p/post1/'}], 'warnings': []}

    def test_five_to_eight_patterns_each_drawn_from_posts_in_the_input(self):
        good = {'patterns': [pattern(n) for n in range(5)]}
        self.assertEqual(lookalike.check_lookalike(good, self.given), [])
        self.assertTrue(lookalike.check_lookalike({'patterns': [pattern(n) for n in range(4)]}, self.given)[0].startswith('patterns: 5 to 8'))
        made_up = {'patterns': [pattern(0, examples=['https://www.instagram.com/p/invented/'])] + [pattern(n) for n in range(1, 5)]}
        self.assertEqual(lookalike.check_lookalike(made_up, self.given),
                         ['p0: example https://www.instagram.com/p/invented/ is not a post in lookalike-input.json; use only the posts it holds'])
        bad = {'patterns': [pattern(0, aim='lands', search_briefs=[])] + [pattern(n) for n in range(1, 5)]}
        self.assertEqual(len(lookalike.check_lookalike(bad, self.given)), 2)

    def test_a_pattern_drawn_from_carousels_says_how_the_story_moves_card_to_card(self):
        # Krish, 2026-11-16: "Look at it for the way the narrative goes from card to card."
        given = {'posts': [{'url': 'https://www.instagram.com/p/post1/', 'type': 'Carousel', 'pages': 5, 'slides': SLIDES},
                           {'url': 'https://www.instagram.com/p/reel1/', 'type': 'reel', 'pages': 1}], 'warnings': []}
        flat = {'patterns': [pattern(n) for n in range(5)]}
        lines = lookalike.check_lookalike(flat, given)
        self.assertEqual(len(lines), 5, lines)
        self.assertTrue(all('card_flow' in line for line in lines))
        flow = ['A claim that stops the scroll', 'The proof', 'What it means for you', 'Three things to try']
        self.assertEqual(lookalike.check_lookalike({'patterns': [pattern(n, card_flow=flow) for n in range(5)]}, given), [])
        self.assertEqual(len(lookalike.check_lookalike({'patterns': [pattern(n, card_flow=flow[:2]) for n in range(5)]}, given)), 5)
        reels = {'patterns': [pattern(n, examples=['https://www.instagram.com/p/reel1/']) for n in range(5)]}
        self.assertEqual(lookalike.check_lookalike(reels, given), [], 'a pattern of reels has no cards to follow')
        self.assertTrue(lookalike.is_carousel({'type': 'Sidecar'}))
        self.assertTrue(lookalike.is_carousel({'type': None, 'pages': '6'}))
        self.assertFalse(lookalike.is_carousel({'type': 'reel', 'pages': 'n/a'}))

    def test_an_unverified_post_is_not_a_carousel(self):
        # 16 Dec: "Post (image/carousel unverified)" counted as a carousel because its type held the word; of the 130 rows
        # read, 105 counted as carousels and 7 were.
        self.assertFalse(lookalike.is_carousel({'type': 'Post (image/carousel unverified)'}))
        self.assertFalse(lookalike.is_carousel({'type': 'Post (image/carousel unverified)', 'pages': 1}))
        for kind in ('Carousel', 'Carousel (embedded video)', 'Mixed-media carousel', 'carousel'):
            self.assertTrue(lookalike.is_carousel({'type': kind}), kind)
        self.assertTrue(lookalike.is_carousel({'type': 'Post', 'pages': 3}), 'more than one page is several cards')
        self.assertTrue(lookalike.has_slides({'slides': SLIDES}))
        for notes in ('A reel: its transcript was not captured.',
                      '[Page 1] Text unavailable here. [Page 2] Text unavailable here.',
                      'Slide 1: [no text read] Slide 2: [no text read]',
                      'Slide 1: Only one card'):
            self.assertFalse(lookalike.has_slides({'slides': notes}), notes)

    def test_a_card_flow_is_asked_for_and_read_only_from_a_real_carousel_with_its_slides(self):
        unverified = {'url': 'https://www.instagram.com/p/post1/', 'type': 'Post (image/carousel unverified)', 'reliance': 'caption_and_time',
                      'slides': SLIDES, 'story_id': 'st-a'}
        bare = {'url': 'https://www.instagram.com/p/post2/', 'type': 'Carousel', 'pages': 5, 'reliance': 'caption_and_time', 'slides': '', 'story_id': 'st-b'}
        unreviewed = {'url': 'https://www.instagram.com/p/post3/', 'type': 'Carousel', 'pages': 5, 'reliance': 'caption_and_time',
                      'slides': SLIDES, 'story_id': 'st-c'}
        real = {'url': 'https://www.instagram.com/p/post4/', 'type': 'Carousel', 'pages': 5, 'reliance': 'full_media', 'slides': SLIDES, 'story_id': 'st-d'}
        given = {'posts': [unverified, bare, unreviewed, real], 'warnings': []}
        two = lambda a, b, **kw: [pattern(n, examples=[a['url'], b['url']], **kw) for n in range(5)]  # noqa: E731
        self.assertEqual(lookalike.check_lookalike({'patterns': two(unverified, bare)}, given), [], 'nothing to read a flow from, none asked')
        flow = ['A claim that stops the scroll', 'The proof', 'What it means for you']
        lines = lookalike.check_lookalike({'patterns': two(unverified, unreviewed, card_flow=flow)}, given)
        self.assertEqual(len(lines), 5)
        self.assertTrue(all('no carousel among its examples whose slides were captured in full' in x for x in lines), lines)
        self.assertEqual(len(lookalike.check_lookalike({'patterns': two(unverified, real)}, given)), 5, 'a real carousel asks for its flow')
        self.assertEqual(lookalike.check_lookalike({'patterns': two(unverified, real, card_flow=flow)}, given), [])

    def test_every_warning_is_carried_word_for_word(self):
        given = dict(self.given, warnings=['Stale sheet: the newest row is 2026-11-01.'])
        look = {'patterns': [pattern(n) for n in range(5)]}
        self.assertEqual(len(lookalike.check_lookalike(look, given)), 1)
        self.assertEqual(lookalike.check_lookalike(dict(look, _about='Patterns. Stale sheet: the newest row is 2026-11-01.'), given), [])

    def test_check_reads_the_week_and_says_what_is_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIn('no lookalike-input.json', lookalike.check('2026-11-23', plans=tmp)[0])
            folder = Path(tmp) / '2026-11-23-week'
            folder.mkdir()
            (folder / 'lookalike-input.json').write_text(json.dumps(self.given))
            self.assertIn('no lookalike.json', lookalike.check('2026-11-23', plans=tmp)[0])
            (folder / 'lookalike.json').write_text(json.dumps({'patterns': [pattern(n) for n in range(6)]}))
            self.assertEqual(lookalike.check('2026-11-23', plans=tmp), [])
        with self.assertRaises(lookalike.LookalikeError):
            lookalike.check('2026-11-24')


class TitledSheetTest(unittest.TestCase):
    def test_headings_under_a_title_and_a_note_are_found(self):
        # The live sheet on 16 Nov: Posts headings on row 5, Themes headings on row 9. Read as row 1 it was never read.
        rows = [row(1, published=datetime(2026, 11, 14, 9)), row(2, published=datetime(2026, 11, 15, 9))]
        with tempfile.TemporaryDirectory() as tmp:
            path, _ = lookalike.prepare('2026-11-23', call_bytes=lambda p: (200, workbook(rows, titled=True), XLSX), plans=tmp, today=TODAY)
            data = json.loads(path.read_text())
        self.assertEqual(data['source'], 'sheet')
        self.assertEqual([p['post_id'] for p in data['posts']], ['p2', 'p1'])
        self.assertEqual(data['themes'], [{'Theme': 'Robots at work', 'Why it travels': 'People like seeing the robot fail first'}])


class GoodNewsInputTest(unittest.TestCase):
    """Krish, 2026-11-16: "Good news stories can come from the Instagram inspo as well. There's absolutely tonnes in
    there." The good-news run picks from far more of the sheet than the lookalike step's newest hundred."""

    def test_the_sheet_newest_first_for_the_good_news_to_pick_from(self):
        rows = [row(n, published=datetime(2026, 9, 1)) for n in range(1, 200)] + [row(500, published=datetime(2026, 11, 15, 8))]
        with tempfile.TemporaryDirectory() as tmp:
            path, lines = lookalike.goodnews_input('2026-11-16', call_bytes=lambda p: (200, workbook(rows), XLSX), plans=tmp, today=TODAY)
            data = json.loads(path.read_text())
        self.assertEqual(path.name, 'goodnews-input.json')
        self.assertEqual(data['source'], 'sheet')
        self.assertEqual(len(data['posts']), 200, 'more than the lookalike step\'s newest hundred')
        self.assertEqual(data['posts'][0]['post_id'], 'p500')
        self.assertNotIn('slides', data['posts'][0], 'slim: what it needs to pick a post')
        self.assertIn('never its source', data['_about'])
        self.assertTrue(all('caption' not in line and 'Headline' not in line for line in lines), 'the log carries counts only')

    def test_only_dated_posts_that_may_be_relied_on_and_the_backfill_held(self):
        rows = [row(1, kind='Post', pages=None), row(2, published=datetime(2026, 11, 12, 9)), row(3, published=datetime(2026, 11, 15, 9)),
                row(4, published=datetime(2026, 11, 15, 10), kind='Post', pages=None,
                    status='Partial: caption and exact time captured; media text missing.')]
        with tempfile.TemporaryDirectory() as tmp:
            path, lines = lookalike.goodnews_input('2026-11-16', call_bytes=lambda p: (200, workbook(rows), XLSX), plans=tmp, today=TODAY)
            data = json.loads(path.read_text())
        self.assertEqual([p['post_id'] for p in data['posts']], ['p3', 'p2'])
        self.assertEqual(data['held'], {'count': 2, 'by_account': {'someone': 2}})
        self.assertIn('2 held (partial captures)', lines[0])
        self.assertEqual(set(data['posts'][0]['analysis']), {'summary', 'evidence'}, 'the workbook\'s reading, apart from the caption')
        self.assertNotIn('summary', data['posts'][0])

    def test_a_sheet_it_cannot_read_is_said_and_the_run_goes_on(self):
        with tempfile.TemporaryDirectory() as tmp:
            path, lines = lookalike.goodnews_input('2026-11-16', call_bytes=lambda p: (500, b'down', 'text/plain'), plans=tmp, today=TODAY)
            data = json.loads(path.read_text())
        self.assertEqual((data['source'], data['posts']), ('unread', []))
        self.assertTrue(data['warnings'][0].startswith('The Instagram inspo sheet could not be read'))
        self.assertTrue(any('WARNING' in line for line in lines))

    def test_the_input_is_never_committed(self):
        ignored = (ROOT / '.gitignore').read_text()
        self.assertIn('docs/plans/*-week/goodnews-input.json', ignored)


def shortcode_at(when_utc):
    """An invented shortcode whose media id carries this time (Instagram's id: milliseconds since its epoch, shifted 23)."""
    n = (int(when_utc.replace(tzinfo=timezone.utc).timestamp() * 1000) - lookalike.INSTAGRAM_EPOCH_MS) << 23
    out = ''
    while n:
        n, r = divmod(n, 64)
        out = lookalike.SHORTCODE_ALPHABET[r] + out
    return out


class RelianceTest(unittest.TestCase):
    """Capture status gates what can be relied on: a partial capture is never a pattern's example, a card flow, a
    good-news pick or a meme, and is listed apart as held, with a count."""

    def test_capture_status_maps_to_a_reliance(self):
        at = '2026-11-14T09:00:00Z'
        self.assertEqual(lookalike.reliance_of(FULL_MEDIA, at, 'Carousel'), 'full_media')
        self.assertEqual(lookalike.reliance_of(FULL_MEDIA, None, 'Carousel'), 'caption_only', 'no exact time')
        self.assertEqual(lookalike.reliance_of(CAPTION_AND_TIME, at, 'Post (image/carousel unverified)'), 'caption_and_time')
        self.assertEqual(lookalike.reliance_of('Complete caption and exact time; slide OCR unreviewed', at, 'Carousel'),
                         'caption_and_time', 'unreviewed slide text is not the media in full')
        self.assertEqual(lookalike.reliance_of(GRID, None, 'Post'), 'partial')
        self.assertEqual(lookalike.reliance_of('Six pages read by OCR; caption truncated', at, 'Carousel'), 'partial')
        self.assertEqual(lookalike.reliance_of('Exact publication timestamp unavailable. Partial: only the link was captured.', None, 'Carousel'), 'partial')
        self.assertEqual(lookalike.reliance_of('', at, 'Post'), 'partial')

    def test_partial_rows_are_held_apart_and_never_in_the_newest_set(self):
        rows = [row(n, published=datetime(2026, 11, 15, 9), kind='Post', pages=None, status=GRID) for n in range(1, 6)]
        rows += [row(n, published=datetime(2026, 11, 14, 9), kind='Post', pages=None) for n in range(10, 13)]
        with tempfile.TemporaryDirectory() as tmp:
            path, lines = lookalike.prepare('2026-11-23', call_bytes=lambda p: (200, workbook(rows), XLSX), plans=tmp, today=TODAY)
            data = json.loads(path.read_text())
        self.assertEqual([p['post_id'] for p in data['posts']], ['p10', 'p11', 'p12'])
        self.assertFalse([p for p in data['posts'] if p['reliance'] == 'partial'])
        self.assertEqual(data['held']['count'], 5)
        self.assertEqual(data['held']['by_account'], {'someone': 5})
        self.assertEqual(len(data['held']['newest']), 5)
        self.assertNotIn('caption', data['held']['newest'][0], 'held rows are listed by where they are, never their words')
        self.assertTrue(any('held (partial captures): 5' in line for line in lines))


class TwoClocksTest(unittest.TestCase):
    def test_an_undated_post_gets_an_estimate_from_its_shortcode_kept_apart_from_published(self):
        at = datetime(2026, 11, 12, 8, 30, 15)
        code = shortcode_at(at)
        self.assertEqual(lookalike.published_estimate(f'https://www.instagram.com/someone/p/{code}/'), '2026-11-12T08:30:15Z')
        rows = [row(1, url=f'https://www.instagram.com/someone/p/{code}/', kind='Post', pages=None, status=GRID),
                row(2, published=datetime(2026, 11, 14, 9), kind='Post', pages=None)]
        posts = {p['post_id']: p for p in lookalike.parse_sheet(workbook(rows))[0]}
        self.assertIsNone(posts['p1']['published'], 'an estimate is never written into Published')
        self.assertEqual(posts['p1']['published_estimated'], '2026-11-12T08:30:15Z')
        self.assertIsNone(posts['p2']['published_estimated'], 'a dated row needs no estimate')
        self.assertEqual([p['post_id'] for p in lookalike.newest_first(posts.values())], ['p2'], 'an estimate never ranks a row')
        self.assertEqual(lookalike.freshness(list(posts.values()), TODAY)['newest_published'], '2026-11-14T09:00:00Z')


class InsightsTest(unittest.TestCase):
    def test_insights_join_under_analysis_and_the_caption_stays_verbatim(self):
        rows = [row(1, published=datetime(2026, 11, 14, 9), kind='Reel', pages=0), row(2, published=datetime(2026, 11, 13, 9), kind='Post', pages=None)]
        insights = [
            # Joined by its Posts row (the sheet row: headings on row 1, so the first post is row 2).
            ['https://www.instagram.com/someone/reel/post1/', '@someone', None, None, 'H', 'Video tools', 'Release or announcement',
             'Acme', 'Now', "The maker's own post", 'Reel', 'Visual/audio review pending', 2],
            # A Posts row that points elsewhere falls back to the URL.
            ['https://www.instagram.com/someone/p/post2/', 'someone', None, None, 'H', 'Jobs', 'Future claim or prediction',
             'Acme', 'Unavailable; not inferred.', 'A survey', 'Post', 'See capture status in Posts', 99],
            ['https://www.instagram.com/someone/p/nowhere/', 'someone', None, None, 'H', 'x', 'y', 'z', 'w', 'v', 'Post', 'r', 500],
        ]
        rows[0][14] = 'https://www.instagram.com/someone/reel/post1/'
        book = lookalike.parse_book(workbook(rows, insights=insights))
        self.assertEqual(book['insights'], {'rows': 3, 'joined': 2, 'by_row': 1, 'by_url': 1, 'unmatched': 1})
        posts = {p['post_id']: p for p in book['posts']}
        a = posts['p1']['analysis']
        self.assertEqual((a['claim_kind'], a['topic_tags'], a['evidence_cue'], a['review_state']),
                         ('Release or announcement', 'Video tools', "The maker's own post", 'Visual/audio review pending'))
        self.assertEqual(a['summary'], 'What post 1 says.')
        self.assertTrue(a['insights_row'])
        self.assertEqual(posts['p1']['caption'], 'caption', 'the caption stays verbatim, apart from the reading')
        self.assertNotIn('summary', posts['p1'])
        self.assertFalse(posts['p1']['audio_reviewed'], 'a pending review is not a reviewed sound')
        self.assertEqual(posts['p2']['analysis']['claim_kind'], 'Future claim or prediction')
        self.assertEqual(posts['p2']['analysis']['horizon'], 'now', "the Posts tab's horizon; 'Unavailable' is no reading")


class StoryTest(unittest.TestCase):
    """Repeated coverage of one story is not corroboration (Ruling, Krish, 2026-12-17)."""

    def test_posts_about_one_event_are_one_story(self):
        a = row(1, published=datetime(2026, 11, 12, 9), kind='Post', pages=None, account='evolving.ai', entities='Nvidia; Jensen Huang',
                headline='Jensen Huang resigns as Nvidia chief executive after board vote', url='https://www.instagram.com/evolving.ai/p/a1/')
        b = row(2, published=datetime(2026, 11, 13, 9), kind='Post', pages=None, account='therundownai', entities='Nvidia; Jensen Huang',
                headline='Nvidia board vote ends Jensen Huang era as he resigns', url='https://www.instagram.com/therundownai/p/b1/')
        c = row(3, published=datetime(2026, 11, 13, 20), kind='Post', pages=None, account='@getintoai', entities='Nvidia; Jensen Huang',
                headline='Jensen Huang returns as Nvidia boss', url='https://www.instagram.com/getintoai/p/c1/')
        d = row(4, published=datetime(2026, 11, 28, 9), kind='Post', pages=None, account='power.ai', entities='Nvidia; Jensen Huang',
                headline='Jensen Huang talks nuclear reactors at a summit', url='https://www.instagram.com/power.ai/p/d1/')
        e = row(5, published=datetime(2026, 11, 12, 10), kind='Post', pages=None, account='evolving.ai', entities='Suno',
                headline='Suno signs a licensing deal with a label', url='https://www.instagram.com/evolving.ai/p/e1/')
        posts = {p['post_id']: p for p in lookalike.parse_sheet(workbook([a, b, c, d, e]))[0]}
        self.assertEqual(posts['p1']['story_id'], posts['p2']['story_id'], 'shared names and words within two days')
        self.assertEqual(posts['p1']['story_id'], posts['p3']['story_id'], 'the same two names within a day')
        self.assertNotEqual(posts['p1']['story_id'], posts['p4']['story_id'], 'two weeks later is another story')
        self.assertNotEqual(posts['p1']['story_id'], posts['p5']['story_id'])
        self.assertEqual(posts['p1']['accounts_in_story'], 3)
        self.assertEqual(posts['p1']['story_key'], 'huang+jensen+nvidia/2026-11-12')
        again = {p['post_id']: p['story_id'] for p in lookalike.parse_sheet(workbook([e, d, c, b, a]))[0]}
        self.assertEqual(again, {k: v['story_id'] for k, v in posts.items()}, 'pure: the same posts give the same stories')

    def test_a_bridging_post_cannot_chain_two_events_into_one_story(self):
        # Each neighbour shares names and words with the next, under two days apart, but the middle posts are mostly
        # about someone else: a post that mentions two events never joins them.
        a = row(1, published=datetime(2026, 11, 19, 9), kind='Post', pages=None, account='evolving.ai', entities='Nvidia; Jensen Huang',
                headline='Jensen Huang returns to Nvidia boardroom', url='https://www.instagram.com/evolving.ai/p/ch1/')
        b = row(2, published=datetime(2026, 11, 21, 7), kind='Post', pages=None, account='therundownai', entities='Nvidia; Elon Musk',
                headline='Elon Musk tours Nvidia boardroom studio returns', url='https://www.instagram.com/therundownai/p/ch2/')
        c = row(3, published=datetime(2026, 11, 23, 5), kind='Post', pages=None, account='getintoai', entities='Elon Musk; Grok',
                headline='Elon Musk tours studio launching Grok', url='https://www.instagram.com/getintoai/p/ch3/')
        d = row(4, published=datetime(2026, 11, 25, 3), kind='Post', pages=None, account='power.ai', entities='Grok',
                headline='Grok studio launching film tools', url='https://www.instagram.com/power.ai/p/ch4/')
        posts = {p['post_id']: p for p in lookalike.parse_sheet(workbook([a, b, c, d]))[0]}
        self.assertNotEqual(posts['p1']['story_id'], posts['p2']['story_id'], 'the visit is about Musk, not the Nvidia event')
        self.assertNotEqual(posts['p1']['story_id'], posts['p4']['story_id'])

    def test_a_saga_with_the_same_names_stays_one_story_up_to_its_limit(self):
        rows = [row(n, published=datetime(2026, 11, 1, 9) + timedelta(days=2 * (n - 1)), kind='Post', pages=None,
                    account=('evolving.ai', 'therundownai')[n % 2], entities='Nvidia; Jensen Huang',
                    headline=f'Jensen Huang and the Nvidia board, day {2 * n} of the standoff', url=f'https://www.instagram.com/x/p/sg{n}/')
                for n in range(1, 7)]  # 1 to 11 Nov: one saga past the four-day span
        late = row(7, published=datetime(2026, 12, 9, 9), kind='Post', pages=None, account='power.ai', entities='Nvidia; Jensen Huang',
                   headline='Jensen Huang and the Nvidia board, a month on from the standoff', url='https://www.instagram.com/x/p/sg7/')
        posts = {p['post_id']: p for p in lookalike.parse_sheet(workbook(rows + [late]))[0]}
        self.assertEqual(len({posts[f'p{n}']['story_id'] for n in range(1, 7)}), 1, 'ten days of one standoff is one story')
        self.assertNotEqual(posts['p1']['story_id'], posts['p7']['story_id'], 'a month later is another story')

    def test_a_pattern_from_one_story_or_counting_accounts_is_refused(self):
        posts = [{'url': f'https://www.instagram.com/p/s{n}/', 'story_id': 'st-one' if n < 3 else f'st-{n}'} for n in range(5)]
        given = {'posts': posts, 'warnings': []}
        one = {'patterns': [pattern(n, examples=[posts[0]['url'], posts[1]['url'], posts[2]['url']]) for n in range(5)]}
        lines = lookalike.check_lookalike(one, given)
        self.assertEqual(len(lines), 5)
        self.assertTrue(all('all one story (st-one)' in x for x in lines), lines)
        apart = {'patterns': [pattern(n, examples=[posts[0]['url'], posts[3]['url']]) for n in range(5)]}
        self.assertEqual(lookalike.check_lookalike(apart, given), [])
        for why in ('Five accounts posted it within a day, so it is real.', 'It travels across 3 pages at once.',
                    'Several outlets confirm it.', 'Every account ran it.'):
            counted = {'patterns': [pattern(0, examples=[posts[0]['url'], posts[3]['url']], why_it_travels=why)]
                       + [pattern(n, examples=[posts[0]['url'], posts[3]['url']]) for n in range(1, 5)]}
            got = lookalike.check_lookalike(counted, given)
            self.assertEqual(len(got), 1, (why, got))
            self.assertIn('counts accounts as corroboration', got[0])


class ThemesAndSourcesTest(unittest.TestCase):
    def test_theme_urls_are_kept_whole_as_a_list_with_the_caveat_and_checked_against_posts(self):
        rows = [row(n, published=datetime(2026, 11, 14, 9), kind='Post', pages=None) for n in range(1, 41)]
        urls = [f'https://www.instagram.com/someone/p/post{n}/' for n in range(1, 41)] + ['https://www.instagram.com/someone/p/gone/']
        theme_rows = [['Robots at work', 'People like seeing the robot fail first', '\n'.join(urls), 'Most of it is one lab\'s own demos.']]
        book = lookalike.parse_book(workbook(rows, theme_rows=theme_rows))
        self.assertGreater(len('\n'.join(urls)), 600, 'the old cut fell at 600 characters')
        theme = book['themes'][0]
        self.assertEqual(theme['urls'], urls)
        self.assertEqual(theme['Evidence caveat'], "Most of it is one lab's own demos.")
        self.assertEqual(book['theme_urls'], {'listed': 41, 'distinct': 41, 'in_posts': 40,
                                              'not_in_posts': ['https://www.instagram.com/someone/p/gone/']})

    def test_sources_overdue_for_verification_are_said_and_accounts_lose_their_at(self):
        sources = [['@evolving.ai', 'https://www.instagram.com/evolving.ai/', 'AI news', '48 hours', None, 'enumerated', datetime(2026, 11, 10, 9)],
                   ['openai', 'https://www.instagram.com/openai/', 'Primary lab', '7 days', None, 'enumerated', datetime(2026, 11, 14, 9)],
                   ['syntaix.ai', 'https://www.instagram.com/syntaix.ai/', 'Commentary', '7 days', None, 'enumerated', None]]
        rows = [row(1, published=datetime(2026, 11, 14, 9), kind='Post', pages=None, account='@evolving.ai',
                    url='https://www.instagram.com/evolving.ai/p/one/'),
                row(2, published=datetime(2026, 11, 14, 9), kind='Post', pages=None, account='openai',
                    url='https://www.instagram.com/evolving.ai/p/two/'),
                row(3, published=datetime(2026, 11, 14, 9), kind='Post', pages=None, account='goodgoodgoodco',
                    url='https://www.instagram.com/goodgoodgoodco/p/three/')]
        book = lookalike.parse_book(workbook(rows, sources=sources), today=TODAY)
        by = {s['account']: s for s in book['sources']}
        self.assertEqual(set(by), {'evolving.ai', 'openai', 'syntaix.ai'})
        self.assertEqual((by['evolving.ai']['overdue'], by['openai']['overdue'], by['syntaix.ai']['overdue']), (True, False, True))
        self.assertEqual(by['openai']['role'], 'producer')
        lines = lookalike.source_warnings(book['sources'], book['posts'])
        self.assertIn('Source overdue: evolving.ai was last verified 2026-11-10, past its 48-hour review cadence.', lines)
        self.assertIn('Source overdue: syntaix.ai was last verified never, past its 168-hour review cadence.', lines)
        self.assertIn('Source missing: goodgoodgoodco has posts in the sheet and no row in its Sources tab.', lines)
        posts = {p['post_id']: p for p in book['posts']}
        self.assertEqual(posts['p1']['account'], 'evolving.ai')
        self.assertEqual((posts['p1']['account_role'], posts['p2']['account_role'], posts['p3']['account_role']),
                         ('aggregator', 'producer', 'constructive_news'))
        self.assertEqual((posts['p1']['collaboration'], posts['p2']['collaboration']), (False, True),
                         "a post on another account's URL is a collaboration")


if __name__ == '__main__':
    unittest.main()
