"""One made-up piece from drawing to the manifest draft, with every channel of the cover plan (.agents/skills/cover-art/SKILL.md): the
News Bill on the brand's channels, his face in v5 on his own and on one arm of the YouTube cover test. One run of make_covers.py draws
both. His photograph is a drawn shape, and the cards are answered by an invented reader in a temporary folder. It needs a browser."""
import contextlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / part) for part in ('scripts', 'scripts/covers', 'scripts/post-pack', 'tests')]
import bill_cards  # noqa: E402
import build  # noqa: E402
import cover_outputs  # noqa: E402
import his_face  # noqa: E402
import make_covers  # noqa: E402
import piece_manifest  # noqa: E402
import repeat_gate  # noqa: E402
from news_bill_face_test import PIECE, photos, sha  # noqa: E402
from news_bill_fixtures import on_record  # noqa: E402

try:
    from playwright.sync_api import sync_playwright  # noqa: F401
except ImportError:  # pragma: no cover
    sync_playwright = None
    if os.environ.get('CI'):
        raise

BRAND, HIS = ('instagram', 'facebook'), ('tiktok', 'x', 'linkedin', 'threads', 'substack-notes')


@unittest.skipIf(sync_playwright is None, 'Playwright is not installed')
class FromDrawingToTheManifest(unittest.TestCase):
    def test_the_full_channel_set(self):
        base = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(mock.patch.object(bill_cards, 'DRAWN', base / 'drawn'))
        self.enterContext(mock.patch.object(his_face, 'PHOTOS', photos(base / 'photos', 'him.png')))
        facts = {'cover': {'headline': ['Staff were ranked by use.', 'They gamed it.'],
                           'proof': {'source': 's1', 'tag': 'Journal', 'alt': 'The Journal, 9 April 2026: A worker built a board so the team can compete to be the top user'}},
                 'thumbs': {'headline': ['THEY FAKED', 'THE USE']}, 'headline': 'They faked the use', 'date': '2027-01-06', 'subchannel': 'mind.the.gap', 'piece_id': PIECE,
                 'sources': {'s1': ['The Journal, 9 April 2026: A worker built a board', 'https://thejournalpaper.net/board']},
                 'image_led': {'figure': {'value': ['60', 'trillion'], 'caption': 'tokens in 30 days on one board', 'source': 's1'}, 'wide_headline': {'youtube': 'They faked it.'},
                               'proof_caption': 'The Journal, 9 April 2026', 'proof_mark': 'the top user', 'proof_quote_wide': 'the team can compete to be the top user',
                               'stills': {'existing': {'file': 'scene.png', 'made_for': 'this test', 'subject': [.38, .36, .24, .28]}},
                               'previous_published': {'families': {'wide': 'number', 'vertical': 'figure'}}, 'his_face': {'photo': 'him.png'}}}
        Image.new('RGB', (2400, 1600), '#DDE6EC').save(base / 'scene.png')
        (base / 'cover-facts.json').write_text(json.dumps(on_record(facts)), encoding='utf-8')
        out, said = base / 'covers', io.StringIO()

        # One run, on a new piece that names no look.
        with mock.patch.object(sys, 'argv', ['make_covers.py', str(base), '--out', str(out)]), contextlib.redirect_stdout(said):
            self.assertEqual(make_covers.main(), 0, said.getvalue())
        self.assertEqual(json.loads((base / 'cover-facts.json').read_text(encoding='utf-8'))['look'], 'news-bill')
        bill, face = (cover_outputs.receipt(folder / 'covers.json') for folder in (out, out / his_face.FOLDER))
        self.assertEqual((bill['look'], face['look']), ('news-bill', 'v5'))
        self.assertEqual({row['format'] for row in bill['files']}, set(cover_outputs.OUTPUTS))
        self.assertTrue(all('claims' in row and 'his_face' not in row for row in bill['files']))
        self.assertEqual([row['gate_160']['fails'] + row['safe_area'] for row in face['files']], [[], [], []])
        self.assertEqual([bill_cards.stated(out / his_face.FOLDER / row['file']) for row in face['files']], [None] * 3)
        self.assertIn('covers with his face, in v5: The cover plan puts his face on this cover', said.getvalue())
        # He runs off the foot of the cover and nowhere else: the colour block is untouched at its right edge down to his shoulders.
        with Image.open(out / his_face.FOLDER / 'thumb-wide-1280x720.jpg') as wide:
            self.assertTrue(all(abs(a - b) < 14 for a, b in zip(wide.convert('RGB').getpixel((1270, 200)), (255, 106, 77))))
            self.assertTrue(all(abs(a - b) < 14 for a, b in zip(wide.convert('RGB').getpixel((990, 715)), (36, 48, 58))))

        # The repeat gate reads each set as it reads every cover. With its critic unread it flags, and never stops.
        for folder in (out, out / his_face.FOLDER):
            files = [str(folder / row['file']) for row in cover_outputs.receipt(folder / 'covers.json')['files']]
            with contextlib.redirect_stdout(io.StringIO()):
                repeat_gate.main(['--format', 'cover', '--piece', PIECE, '--no-log', '--receipt', str(folder / 'repeat-gate.json'), '--files', *files],
                                 fetch=mock.Mock(side_effect=OSError('offline')), floor_path=base / 'absent')

        channel = lambda asset, name: {'words': 'Made up.', 'alt_text': None, 'assets': [name], 'cover': {'asset': asset, 'sha256': files_of[asset], 'cover_offset_ms': None}}
        picture = lambda asset: {'words': 'Made up.', 'alt_text': ['Made up.'], 'assets': [asset]}
        files_of = {'vertical_cover': sha(out / 'cover-1080x1920.png'), 'thumb_wide': sha(out / 'thumb-wide-1280x720.jpg'), 'share_card_cover': sha(out / 'cover-1800x1200.png'),
                    'face_cover_tall': sha(out / 'his-face/cover-1080x1920.png'), 'face_cover_wide': sha(out / 'his-face/thumb-wide-1280x720.jpg')}
        videos = {'short_video': 'a' * 64, 'long_video': 'b' * 64}
        spec = {'piece_id': PIECE, 'qa': {'state': 'passed', 'checked_at': '2027-01-06T07:00:00Z'}, 'receipts': ['covers'],
                'assets': [{'name': name, 'drive_id': 'x' * 30, 'sha256': digest} for name, digest in {**videos, **files_of}.items()],
                'repeat_gate': ['covers/repeat-gate.json', 'covers/his-face/repeat-gate.json',
                                {'schema': 'repeat-gate/1', 'passed': True, 'blocked': [], 'flags': [], 'slugs': [], 'assets': [{'sha256': digest} for digest in videos.values()]}],
                'channels': {**{name: channel('vertical_cover', 'short_video') for name in BRAND}, 'tiktok': channel('face_cover_tall', 'short_video'),
                             'threads': channel('face_cover_tall', 'short_video'), 'x': channel('face_cover_wide', 'long_video'), 'linkedin': picture('face_cover_wide'),
                             'substack-notes': picture('face_cover_wide'), 'youtube': channel('thumb_wide', 'long_video')}}
        self.assertEqual(set(BRAND) | set(HIS) | {'youtube'}, set(piece_manifest.CHANNELS))
        # Nobody has read the News Bill half, so the whole piece waits.
        with self.assertRaisesRegex(piece_manifest.ManifestError, 'no reader has answered this card'):
            piece_manifest.draft(spec, base)
        post = base / 'post.json'
        post.write_text(json.dumps({'date': '2027-01-06', 'subject': 'A made up piece', 'subchannel': 'mind_the_gap', 'piece_id': PIECE, 'cover_set': 'covers/covers.json'}), encoding='utf-8')
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaisesRegex(build.PackError, 'no reader has answered this card|compared every figure'):
            build.build(post, base / 'packs')
        for one in bill_cards.cards_of(out):
            bill_cards.answer(out, one['id'], 'Ada Reed', True)
        made = piece_manifest.draft(spec, base)
        self.assertEqual({name: post.get('cover', {}).get('asset') or post['assets'][0] for name, post in made['channels'].items()},
                         {**dict.fromkeys(BRAND, 'vertical_cover'), 'tiktok': 'face_cover_tall', 'threads': 'face_cover_tall', 'x': 'face_cover_wide', 'linkedin': 'face_cover_wide',
                          'substack-notes': 'face_cover_wide', 'youtube': 'thumb_wide'})
        self.assertIn('face_cover_wide', [row['name'] for row in made['assets']])

        # The pack carries both halves and both receipts, and the folder it makes passes the gate as it is sent.
        with contextlib.redirect_stderr(io.StringIO()):
            pack = Path(build.build(post, base / 'packs')['path'])
        covers = pack / '2 Covers and images'
        self.assertLessEqual({'face-cover-wide-1280x720.jpg', 'face-cover-tall-1080x1920.png', 'face-cover-tall-1080x1920.jpg', 'face-covers.json', 'covers.json', 'bill-answers.json'},
                             {path.name for path in covers.iterdir()})
        packed = [(path.name, path) for path in sorted(pack.rglob('*')) if path.is_file()]
        self.assertIsNone(bill_cards.refusal(packed, root=pack))
        (covers / 'face-covers.json').unlink()
        self.assertRegex(bill_cards.refusal([row for row in packed if row[1].is_file()], root=pack), 'face-cover-wide-1280x720.jpg')

        # Drawn again without his cutout, that half is held and nothing of it goes out.
        (base / 'photos/him.png').unlink()
        with mock.patch.object(sys, 'argv', ['make_covers.py', str(base), '--out', str(out)]), contextlib.redirect_stdout(said):
            self.assertEqual(make_covers.main(), 2)
        self.assertEqual(json.loads((base / 'cover-facts.json').read_text(encoding='utf-8'))['look'], 'news-bill')
        with self.assertRaisesRegex(piece_manifest.ManifestError, 'no receipt says make_covers.py drew this file as a cover with his face'):
            piece_manifest.draft(spec, base)


if __name__ == '__main__':
    unittest.main()
