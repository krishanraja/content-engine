"""The Saturday Note (scripts/post-pack/saturday_note.py): one Note each Saturday pointing at the weekly edition,
made by content-engine, with the edition link at place note and the channel's own subscribe link (Ruling, Krish,
2026-11-26; the edition contract; growth 144 test_an_edition_link_never_stands_in_for_a_channels_own_link)."""
import datetime as dt
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest
from urllib.parse import parse_qsl, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts' / 'post-pack'))
import saturday_note as sn  # noqa: E402

SAT = dt.date(2026, 11, 28)
WORDS = ('This week the labels stopped giving their catalogues away. The deals are small, the terms are not, and they '
         'decide who gets paid when a model learns from a song. I went through what was signed and what it is worth.')
EDITION = {'schema': 'content-engine-edition/2', 'edition_date': '2026-11-28', 'subject': 'The labels start charging',
           'sections': [{'kind': 'opener', 'text': 'A week of catalogue deals.'},
                        {'kind': 'piece', 'day': 'mon', 'label': 'Monday: who gets paid', 'title': 'The catalogue is the product'}]}


def voice(hard=()):
    def call(method, path, body, token, timeout=30):
        return 200, json.dumps({'ok': True, 'checked': True, 'hard': [{'message': h} for h in hard]})
    return call


def tags(url):
    return dict(parse_qsl(urlsplit(url).query))


class SaturdayNoteTest(unittest.TestCase):
    def test_the_note_carries_both_links_built_to_the_contract(self):
        r = sn.make(SAT, WORDS, EDITION, voice_call=voice(), voice_key='k')
        urls = re.findall(r'https://\S+', r['text'])
        self.assertEqual(len(urls), 2)
        self.assertIn('\n\nRead the week: ' + r['links']['read_the_week'] + '\nSubscribe: ' + r['links']['subscribe'], r['text'])
        self.assertEqual(tags(r['links']['read_the_week']), {'utm_source': 'newsletter', 'utm_medium': 'email', 'utm_campaign': 'weekly',
                                                             'utm_content': 'edition-2026-11-28-note'})
        self.assertEqual(tags(r['links']['subscribe']), {'utm_source': 'substack-notes', 'utm_medium': 'social', 'utm_campaign': 'growth',
                                                         'utm_content': 'saturday-note-2026-11-28'})
        self.assertEqual((r['channel'], r['place'], r['account'], r['made_by']), ('substack-notes', 'note', 'personal', 'content-engine'))
        self.assertEqual(r['week_of'], '2026-11-23')
        self.assertIn('schedules it in Buffer', r['posted_by'])
        self.assertEqual(r['manifest_channel']['substack-notes']['words'], r['text'])
        self.assertIsNone(r['image'])
        self.assertNotIn('Krish', r['text'])

    def test_the_edition_link_can_go_to_the_editions_own_post(self):
        r = sn.make(SAT, WORDS, EDITION, 'https://home.makeyourmindup.ai/p/the-labels-start-charging', voice_call=voice(), voice_key='k')
        self.assertTrue(r['links']['read_the_week'].startswith('https://home.makeyourmindup.ai/p/the-labels-start-charging?utm_source=newsletter'))
        with self.assertRaises(ValueError):
            sn.make(SAT, WORDS, EDITION, 'https://example.com/p/x', voice_call=voice(), voice_key='k')

    def test_refusals(self):
        for words, why in ((WORDS + ' Read it here: https://x.com', 'no links'), (WORDS.replace('.', '!', 1), 'no exclamation marks'),
                           ('Too short.', 'the Note is 2 words'), (WORDS + ' Krish wrote it.', 'copy lint no_name')):
            with self.assertRaises(sn.Refused) as r:
                sn.make(SAT, words, EDITION, voice_call=voice(), voice_key='k')
            self.assertTrue(any(why in x for x in r.exception.reasons), (why, r.exception.reasons))
        with self.assertRaises(sn.Refused) as r:
            sn.make(SAT, WORDS, EDITION, voice_call=voice(['banned word: delve']), voice_key='k')
        self.assertEqual(r.exception.reasons, ['voice banned word: delve'])
        with self.assertRaises(sn.Refused) as r:
            sn.make(SAT, WORDS, EDITION, voice_call=lambda *a, **k: (503, '{}'), voice_key='k')
        self.assertEqual(r.exception.code, 2)
        with self.assertRaises(sn.Refused):
            sn.saturday_of('2026-11-27')

    def test_an_image_comes_only_from_the_library_and_is_refused_while_it_is_a_gap(self):
        with tempfile.TemporaryDirectory() as d:
            img = Path(d) / 'note.png'
            img.write_bytes(b'\x89PNG')
            with self.assertRaises(sn.Refused) as r:
                sn.make(SAT, WORDS, EDITION, image=img, voice_call=voice(), voice_key='k')
        self.assertTrue(any('social-note-image' in x for x in r.exception.reasons), r.exception.reasons)

    def library_card(self, folder, date='2026-11-27', template='social-note-image', size=(1456, 1048)):
        """What a make_piece.py run leaves for a card: the picture, its pack and its receipt. Synthetic picture."""
        import hashlib
        from PIL import Image
        card = Path(folder) / 'card' / f'{template}.png'
        card.parent.mkdir(exist_ok=True)
        Image.new('RGB', size, (244, 239, 228)).save(card)
        pack = Path(folder) / 'library-pack.json'
        pack.write_text(json.dumps({'piece': {'set': f'card:{template}', 'date': date}}), encoding='utf-8')
        (Path(folder) / 'library-receipt.json').write_text(json.dumps({
            'schema': 'content-engine-library-receipt/1', 'set': f'card:{template}',
            'pack': {'file': pack.name, 'sha256': hashlib.sha256(pack.read_bytes()).hexdigest()},
            'files': [{'file': f'card/{template}.png', 'template': template,
                       'sha256': hashlib.sha256(card.read_bytes()).hexdigest()}]}), encoding='utf-8')
        return card

    def refused_image(self, card):
        with self.assertRaises(sn.Refused) as r:
            sn.make(SAT, WORDS, EDITION, image=card, voice_call=voice(), voice_key='k')
        return ' '.join(r.exception.reasons)

    def test_the_library_card_is_taken_once_the_notes_image_has_a_command(self):
        # The Notes image has a Library command since 26 Dec 2026 (config/asset-routes.json, notes-image). The picture
        # is taken only when it is that command's own card; the test above still refuses any other picture.
        import hashlib
        with tempfile.TemporaryDirectory() as d:
            card = self.library_card(d)
            r = sn.make(SAT, WORDS, EDITION, image=card, voice_call=voice(), voice_key='k')
            pack_sha = hashlib.sha256((Path(d) / 'library-pack.json').read_bytes()).hexdigest()
            card_sha = hashlib.sha256(card.read_bytes()).hexdigest()
        self.assertEqual(r['image'], {'file': 'social-note-image.png', 'sha256': card_sha, 'template': 'social-note-image',
                                      'pack_sha256': pack_sha, 'piece_date': '2026-11-27'})
        self.assertEqual(r['manifest_channel'][r['channel']]['assets'], ['social-note-image.png'])

    def test_a_picture_with_the_cards_name_is_not_enough(self):
        """The name, the folder and a pack that says card:social-note-image used to be all that was asked. Each of
        these was taken as the Library's card and is refused now."""
        with tempfile.TemporaryDirectory() as d:
            # Bytes that are no picture, beside a pack and nothing else: the fixture the old test passed with.
            card = Path(d) / 'card' / 'social-note-image.png'
            card.parent.mkdir()
            card.write_bytes(b'\x89PNG synthetic')
            (Path(d) / 'library-pack.json').write_text(json.dumps({'piece': {'set': 'card:social-note-image'}}), encoding='utf-8')
            self.assertIn('no library-receipt.json beside its pack records it', self.refused_image(card))
        with tempfile.TemporaryDirectory() as d:
            # A hand-made picture saved over the card after the run.
            card = self.library_card(d)
            from PIL import Image
            Image.new('RGB', (1456, 1048), (0, 0, 0)).save(card)
            self.assertIn('its bytes are not the ones library-receipt.json recorded', self.refused_image(card))
        with tempfile.TemporaryDirectory() as d:
            # The pack swapped for another after the run.
            card = self.library_card(d)
            (Path(d) / 'library-pack.json').write_text(json.dumps({'piece': {'set': 'card:social-note-image', 'date': '2026-11-28'}}), encoding='utf-8')
            self.assertIn('is for another pack than the library-pack.json beside it', self.refused_image(card))
        with tempfile.TemporaryDirectory() as d:
            # A card made for another week's piece.
            self.assertIn('for a piece dated 2026-11-20, and this Note is for the week of 2026-11-23 to 2026-11-28',
                          self.refused_image(self.library_card(d, date='2026-11-20')))
        with tempfile.TemporaryDirectory() as d:
            self.assertIn('dated no day at all', self.refused_image(self.library_card(d, date=None)))
        with tempfile.TemporaryDirectory() as d:
            # A card of another template under the Notes image's folder, and a picture of another size.
            self.assertIn('is not card/social-note-image.png', self.refused_image(self.library_card(d, template='social-quote')))
        with tempfile.TemporaryDirectory() as d:
            self.assertIn("not a PNG picture of the template's own size (1456 x 1048)", self.refused_image(self.library_card(d, size=(1080, 1080))))
        with tempfile.TemporaryDirectory() as d:
            # Every day of the edition's week is taken, Monday to Saturday.
            for day in ('2026-11-23', '2026-11-28'):
                self.assertEqual(sn.make(SAT, WORDS, EDITION, image=self.library_card(d, date=day), voice_call=voice(), voice_key='k')['image']['piece_date'], day)

    def test_the_brief_shows_the_edition_and_the_rules(self):
        b = sn.brief(SAT, EDITION)
        for words in ('The labels start charging', 'Monday: who gets paid: The catalogue is the product', 'Between 30 and 140 words',
                      'No prediction, odds or dated call', 'Business leaders broadly'):
            self.assertIn(words, b)
        # The reader line changed by design: Ruling (Krish, 2026-12-04): sliders replace the bans; the reader is business leaders broadly, and one curation mix of bucket shares, set by him and versioned, steers every stage.
        self.assertNotIn('creative, arts, music', b)

    def test_the_cli_writes_the_note(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / 'words.txt').write_text(WORDS, encoding='utf-8')
            (d / 'edition.json').write_text(json.dumps(EDITION), encoding='utf-8')
            code = sn.main(['make', '--saturday', '2026-11-28', '--words', str(d / 'words.txt'), '--edition', str(d / 'edition.json'),
                            '--out', str(d)], voice_call=voice(), voice_key='k')
            self.assertEqual(code, 0)
            note = json.loads((d / 'saturday-note.json').read_text(encoding='utf-8'))
            self.assertEqual(note['schema'], 'content-engine-saturday-note/1')


if __name__ == '__main__':
    unittest.main()
