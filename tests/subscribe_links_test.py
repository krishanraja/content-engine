"""scripts/post-pack/subscribe_links.py builds the links content-engine writes into finished words exactly as Growth's
engine/route.py builds them (subscribe_url, item_content; edition_url from growth PR 144). The expected links below
are growth 144's own test values (tests/test_subscribe_route_spec.py)."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts' / 'post-pack'))
import subscribe_links as sl  # noqa: E402

SATURDAY = '2026-11-14'
PIECE = 'https://home.makeyourmindup.ai/p/who-gets-paid'


class LinksTest(unittest.TestCase):
    def test_subscribe_url_and_item_content(self):
        self.assertEqual(sl.subscribe_url('substack-notes', 'slot-1'),
                         'https://home.makeyourmindup.ai/subscribe?utm_source=substack-notes&utm_medium=social&utm_campaign=growth&utm_content=slot-1')
        self.assertEqual(sl.item_content('engine:2026-11-09:gitbroke', 'threads'), 'engine-2026-11-09-gitbroke-threads')
        with self.assertRaises(ValueError):
            sl.subscribe_url('myspace', 'x')
        with self.assertRaises(ValueError):
            sl.item_content('x' * 70, 'threads')

    def test_edition_url_as_growth_144_builds_it(self):
        self.assertEqual(sl.edition_url(SATURDAY, 'note'),
                         'https://home.makeyourmindup.ai/subscribe?utm_source=newsletter&utm_medium=email&utm_campaign=weekly&utm_content=edition-2026-11-14-note')
        self.assertEqual(sl.edition_url(SATURDAY, 'piece-mon', PIECE + '?r=1#top'),
                         PIECE + '?r=1&utm_source=newsletter&utm_medium=email&utm_campaign=weekly&utm_content=edition-' + SATURDAY + '-piece-mon#top')
        bad = ((('2026-11-13', 'forward', None), 'Saturday'), (('2026-11-31', 'forward', None), 'real date'),
               (('14/11/2026', 'forward', None), 'YYYY-MM-DD'), ((SATURDAY, 'footer', None), 'edition places'),
               ((SATURDAY, 'piece-mon', None), 'own address'), ((SATURDAY, 'forward', PIECE), 'one subscribe page'),
               ((SATURDAY, 'piece-mon', 'http://home.makeyourmindup.ai/p/x'), 'own https address'),
               ((SATURDAY, 'piece-mon', 'https://example.com/p/x'), 'own https address'),
               ((SATURDAY, 'piece-mon', PIECE + '?utm_source=x'), 'utm_ tag'))
        for args, message in bad:
            with self.assertRaisesRegex(ValueError, message, msg=str(args)):
                sl.edition_url(*args)

    def test_route_lines_by_channel(self):
        self.assertEqual(sl.route_line('instagram', 'x'), 'Subscribe: link in bio.')
        self.assertIsNone(sl.route_line('linkedin', 'x'))
        self.assertTrue(sl.route_line('x', 'slot-1').startswith('Subscribe: https://home.makeyourmindup.ai/subscribe?utm_source=x&'))

    def test_the_vendored_copy_wins_and_the_contract_agrees_with_it(self):
        contract = sl.config()
        with tempfile.TemporaryDirectory() as d:
            v = Path(d) / 'subscribe-route.json'
            v.write_text(json.dumps({**{k: contract[k] for k in ('page', 'medium', 'campaign', 'sources', 'edition')}, 'page': 'https://home.makeyourmindup.ai/join'}))
            s = sl.spec(v)
            self.assertEqual(s['from'], 'vendor/makeyourmindup/subscribe-route.json')
            self.assertTrue(sl.subscribe_url('x', 'a', s).startswith('https://home.makeyourmindup.ai/join?'))
        self.assertEqual(sl.spec(Path(d) / 'absent.json')['from'], 'config/subscribe-links.json')
        if sl.VENDORED.is_file():
            grown = sl.today_route(json.loads(sl.VENDORED.read_text(encoding='utf-8')))
            self.assertEqual(grown['schema'], contract['schema'])
            for key in ('page', 'medium', 'campaign', 'utm_content_pattern', 'sources', 'profile_link_channels'):
                self.assertEqual(grown[key], contract[key], key)
            self.assertEqual({k: grown['edition'][k] for k in contract['edition']}, contract['edition'])


    def test_the_contract_names_the_growth_bytes_it_agrees_with(self):
        # Re-vendoring Growth's subscribe route changes its sha256 in three places in one pull request: here, in
        # tests/subscribe_route_test.py and in publish_kit.SUBSCRIBE_SPEC_SHA256 (the Buffer plan of 8 Dec 2026, B2).
        import hashlib
        import publish_kit
        contract = sl.config()
        self.assertRegex(contract['vendored_sha256'], r'^[0-9a-f]{64}$')
        self.assertEqual(contract['vendored_sha256'], publish_kit.SUBSCRIBE_SPEC_SHA256)
        if sl.VENDORED.is_file():
            self.assertEqual(hashlib.sha256(sl.VENDORED.read_bytes()).hexdigest(), contract['vendored_sha256'])

    def test_the_counted_route_is_the_week_schedules_link(self):
        # One counted link per post, in the field that clicks (B2): the week's schedule card builds it from
        # config/week-schedule.json, and the two never disagree.
        route = sl.config()['counted_route']
        link = json.loads((ROOT / 'config' / 'week-schedule.json').read_text(encoding='utf-8'))['link']
        self.assertEqual(link['base'], route['page'])
        self.assertEqual(link['from'], route['from'])
        self.assertEqual(link['field'], route['link_field'])
        self.assertEqual(link['src_pattern'], route['src_pattern'])
        self.assertEqual(link['utm_content_pattern'], route['utm_content_pattern'])
        self.assertTrue(route['page'].startswith('https://makeyourmindup.ai/go/'))
        # Growth owns the shape: the page, each channel's from, its field's name and the longest post key are Growth's
        # own, on exactly the channels Growth has a from for (a channel without one stays on the legacy link).
        grown = json.loads(sl.VENDORED.read_text(encoding='utf-8'))
        self.assertEqual(route['page'], grown['page'])
        self.assertEqual(route['from'], grown['from'])
        self.assertEqual(route['link_field'], {c: grown['link_field'][c] for c in grown['from']})
        self.assertEqual(route['src_pattern'], grown['src_pattern'])
        self.assertEqual(route['utm_content_pattern'], grown['utm_content_pattern'])
        # Every field has its words for the Publish prompt, and a keyword channel has a field.
        self.assertTrue(set(route['link_field'].values()) <= set(route['field_words']))
        self.assertTrue(set(route['keyword_channels']) <= set(route['link_field']))
        self.assertEqual(route['keyword_channels'], ['instagram', 'facebook'])

    def test_the_bio_route_points_every_bio_at_the_question_card_and_stays_off_until_krish_says_yes(self):
        # Build 5 of the plan approved on 8 Dec 2026: each bio is makeyourmindup.ai/q?from=<channel>. The from values
        # are the cover's own social set (makeyourmindup apps/cover/lib/utm.ts, CHANNELS); any other would be counted
        # as mym there and the channel lost.
        bio = sl.config()['bio_route']
        self.assertIs(bio['on'], False, 'the bio change waits on Krish: on only with his words in approved_by')
        self.assertIsNone(bio['approved_by'])
        self.assertEqual(bio['page'], 'https://www.makeyourmindup.ai/q')
        self.assertTrue(set(bio['from'].values()) <= {'li', 'ig', 'fb', 'yt', 'tt'})
        self.assertEqual(len(set(bio['from'].values())), len(bio['from']), 'one from per channel')
        for channel, from_ in bio['from'].items():
            self.assertEqual(bio['links'][channel], bio['page'] + '?from=' + from_)
        # X is frozen: its bio still points at the card, counted as mym. Threads closes: no link at all.
        self.assertEqual(bio['links']['x'], bio['page'])
        self.assertEqual(bio['no_link'], ['threads'])
        self.assertNotIn('threads', bio['links'])
        # The card takes over only the bio: each post keeps its one counted link, and both agree on a channel's from
        # wherever both name it.
        route = sl.config()['counted_route']
        for channel, from_ in bio['from'].items():
            if channel in route['from']:
                self.assertEqual(route['from'][channel], from_, channel)


if __name__ == '__main__':
    unittest.main()
