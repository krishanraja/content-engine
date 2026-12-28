"""The one v5 file a News Bill piece may hold: a cover with his face (scripts/covers/his_face.py, config/look.json `his_face`).

Ruling (Krish, 2026-11-17): "yes to the face plan". His own accounts and one arm of the YouTube cover test carry his face, and the News
Bill draws no cover with it yet. So those covers are v5 beside a News Bill set, and nothing else is. Each test here tries one way to get
another mix out. The covers are made up: his cutout is a drawn shape, and nobody answers a card in a real name. The pages themselves
are drawn in tests/news_bill_face_browser_test.py, which needs a browser."""
from contextlib import nullcontext
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / part) for part in ('scripts', 'scripts/covers', 'scripts/post-pack', 'tests')]
import asset_spec  # noqa: E402
import bill_cards  # noqa: E402
import his_face  # noqa: E402
import make_covers  # noqa: E402
import piece_manifest  # noqa: E402

PIECE = '00000000-0000-4000-8000-000000000001'
sha = lambda path: hashlib.sha256(Path(path).read_bytes()).hexdigest()  # noqa: E731


def cutout(path, size=(1000, 1400), head=(300, 100, 700, 700), body=(120, 760, 880, 1400), ground=(0, 0, 0, 0)):
    """A made-up person: an oval head on a block of shoulders, on nothing."""
    image = Image.new('RGBA', size, ground)
    draw = ImageDraw.Draw(image)
    draw.rectangle((420, 650, 580, 800), fill='#C98B63')
    draw.ellipse(head, fill='#C98B63')
    draw.rounded_rectangle(body, 90, fill='#24303A')
    image.save(path)
    return path


def photos(folder, *names):
    """A folder as `photos.py fetch` leaves it."""
    folder.mkdir(exist_ok=True)
    for name in names:
        cutout(folder / name)
    (folder / his_face.FETCHED).write_text(json.dumps({name: sha(folder / name) for name in names}), encoding='utf-8')
    return folder


def facts_of(**more):
    return {'piece_id': PIECE, 'date': '2027-01-06', 'subchannel': 'mind.the.gap', 'headline': 'A made-up headline', 'cover': {'headline': ['A made-up headline']},
            'thumbs': {'headline': ['THEY FAKED', 'AI USE']}, 'image_led': {'his_face': {'photo': 'him.png'}, **more}}


class HisFace(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(mock.patch.object(bill_cards, 'DRAWN', self.base / 'drawn'))
        self.enterContext(mock.patch.object(his_face, 'PHOTOS', photos(self.base / 'photos', 'him.png')))
        self.covers = self.base / 'covers'
        self.covers.mkdir()

    def draw(self, folder=None, facts=None):
        """His covers through the maker, with the browser's part played by a plain picture."""
        folder = folder or self.covers / his_face.FOLDER
        piece = Path(tempfile.mkdtemp(dir=self.base))
        (piece / 'cover-facts.json').write_text(json.dumps(facts or facts_of()), encoding='utf-8')

        def shot(browser, html, fmt, output, crop_holds=None):
            image = Image.new('RGB', make_covers.OUTPUTS[fmt][1], '#FF6A4D')
            image.putpixel((0, 0), (len(str(folder)) % 255, 1, 2))
            image.save(output)
            return [], {'words': 'THEY FAKED AI USE'}, []
        with mock.patch.object(make_covers, 'browser_session', lambda: nullcontext(object())), mock.patch.object(make_covers, 'screenshot', shot), \
                mock.patch.object(make_covers, 'measure', return_value=({}, [])):
            return make_covers.draw_faces(piece, folder, ['wide', 'vertical']), piece

    def bill(self, name='cover-1080x1920.png', colour='#7EF0C0'):
        """One picture in the News Bill with one card, answered by a made-up reader."""
        path = self.covers / name
        Image.new('RGB', (108, 192), colour).save(path)
        bill_cards.beside(path, [bill_cards.card('figure', '31% rise in junk', 'Junk made up 31% of questions.', 'The Journal, 9 April 2026: The count', 'https://thejournalpaper.net/count')])
        for one in bill_cards.cards_of(self.covers):
            bill_cards.answer(self.covers, one['id'], 'Ada Reed', True)
        return path

    def spec(self, assets, **channels):
        video = {'name': 'short_video', 'drive_id': 'v' * 30, 'sha256': 'a' * 64}
        rows = [{'name': name, 'drive_id': 'x' * 30, 'sha256': path if isinstance(path, str) else sha(path)} for name, path in assets.items()]
        return {'piece_id': PIECE, 'qa': {'state': 'passed', 'checked_at': '2027-01-06T07:00:00Z'}, 'assets': [video, *rows], 'receipts': ['covers'],
                'channels': {name.replace('_', '-'): {'words': 'Made up.', 'alt_text': None, 'assets': ['short_video'],
                                                      'cover': {'asset': asset, 'sha256': next((row['sha256'] for row in rows if row['name'] == asset), ''), 'cover_offset_ms': None}}
                             for name, asset in channels.items()}}

    def problems(self, spec):
        return ' '.join(piece_manifest.reader_problems(spec, self.base))

    # ---- drawing
    def test_each_file_says_its_look_why_and_where_it_may_go_and_the_pieces_look_is_not_touched(self):
        for look in (None, 'news-bill', 'v5'):
            with self.subTest(look):
                record, piece = self.draw(facts={**facts_of(), **({'look': look} if look else {})})
                self.assertEqual((record['status'], record['look'], record['issues']), ('passed', 'v5', []))
                self.assertEqual(json.loads((piece / 'cover-facts.json').read_text()).get('look'), look)
        rows = {row['format']: row['his_face'] for row in record['files']}
        self.assertEqual(set(rows), {'youtube', 'vertical', 'tall'})
        for row in rows.values():
            self.assertEqual(row['look'], 'v5')
            self.assertIn('News Bill draws none with his face until he approves', row['why'])
        self.assertEqual(set(rows['youtube']['channels']) - set(rows['tall']['channels']), {'youtube'})
        self.assertEqual(rows['youtube']['channels']['youtube'], 'the face arm of the cover test')
        self.assertEqual(record['inputs']['his_photo'], {'file': 'him.png', 'sha256': sha(self.base / 'photos/him.png')})

    def test_the_plan_is_the_one_he_approved(self):
        self.assertEqual(set(his_face.plan()['channels']), {'tiktok', 'x', 'linkedin', 'threads', 'substack-notes', 'youtube'})
        self.assertLessEqual(set(his_face.plan()['channels']), set(piece_manifest.CHANNELS))
        skill = (ROOT / '.agents/skills/cover-art/SKILL.md').read_text(encoding='utf-8')
        own = next(line for line in skill.splitlines() if line.startswith('| TikTok @therealkrisho'))
        for name in ('TikTok', 'X @', 'LinkedIn', 'Threads', 'Substack Notes', 'Face-led'):
            self.assertIn(name, own)
        for name in his_face.ASSETS.values():
            self.assertEqual(asset_spec.asset_kind(name), name)
            self.assertIn(name, piece_manifest.COVER_ASSETS)
            self.assertIn(f"'{name}'", (ROOT / 'apps/control-plane/api/board/_manifest.ts').read_text(encoding='utf-8'))

    def test_only_his_own_fetched_cutout_is_drawn(self):
        shelf = self.base / 'photos'
        cutout(shelf / 'stranger.png')   # in the folder, and not fetched from his
        Image.new('RGB', (1000, 1400), '#888888').save(shelf / 'room.png')
        cutout(shelf / 'cut.png', body=(0, 200, 1000, 1400))   # his shoulder runs off the side beside his head
        cutout(shelf / 'wide.png', size=(2400, 1400), head=(1900, 100, 2300, 700), body=(100, 120, 2300, 1400))
        known = json.loads((shelf / his_face.FETCHED).read_text())
        (shelf / his_face.FETCHED).write_text(json.dumps({**known, **{name: sha(shelf / name) for name in ('room.png', 'cut.png', 'wide.png')}}))
        for photo, says in (('stranger.png', 'not a photograph fetched from the top of his Photos folder'), ('../photos/him.png', 'not a photograph fetched'), ('room.png', 'takes a cutout'),
                            ('cut.png', 'cut off at the side of his head'), ('wide.png', 'would stand over the words')):
            with self.subTest(photo):
                facts = facts_of()
                facts['image_led']['his_face'] = {'photo': photo}
                record, _ = self.draw(facts=facts)
                self.assertEqual(record['status'], 'held')
                self.assertIn(says, record['issues'][0])
                self.assertEqual(his_face.recorded(self.covers), {})
        for asked, headline, says in (({'photo': 'him.png', 'variant': 'generated'}, None, 'draws only the real variant'), ({'photo': 'him.png', 'channels': ['instagram']}, None, 'image_led.his_face is'),
                                      ({'photo': 'him.png'}, ['ONE TWO THREE FOUR', 'FIVE SIX SEVEN EIGHT'], 'at most 7 words')):
            with self.subTest(says):
                facts = facts_of(his_face=asked)
                facts['thumbs']['headline'] = headline or facts['thumbs']['headline']
                record, _ = self.draw(facts=facts)
                self.assertIn(says, record['issues'][0])

    # ---- the hand-off
    def test_the_pair_goes_out_and_every_other_mix_is_refused(self):
        bill = self.bill()
        self.draw()
        tall, wide = self.covers / 'his-face/thumb-tall-1080x1920.jpg', self.covers / 'his-face/thumb-wide-1280x720.jpg'
        both = {'vertical_cover': bill, 'face_cover_tall': tall}
        self.assertEqual(self.problems(self.spec(both, instagram='vertical_cover', tiktok='face_cover_tall')), '')
        self.assertEqual(piece_manifest.draft({**self.spec(both, instagram='vertical_cover', tiktok='face_cover_tall'), 'qa': {'state': 'passed', 'checked_at': '2026-12-07T07:00:00Z'}},
                                              self.base)['channels']['tiktok']['cover']['asset'], 'face_cover_tall')
        # Its cards are still asked for.
        (self.covers / 'bill-answers.json').rename(self.base / 'kept.json')
        self.assertIn('no reader has answered this card', self.problems(self.spec(both, instagram='vertical_cover', tiktok='face_cover_tall')))
        (self.base / 'kept.json').rename(self.covers / 'bill-answers.json')
        # A channel the plan gives no face to, whether it is typed or comes from the cover built into the cut.
        self.assertIn('the cover plan puts no cover with his face on instagram', self.problems(self.spec(both, instagram='face_cover_tall', tiktok='face_cover_tall')))
        self.assertIn('the cover plan puts no cover with his face on youtube', self.problems(self.spec(both, instagram='vertical_cover', youtube='face_cover_tall')))
        cut = {'schema': piece_manifest.COVER_IN_CUT, 'check': {'frame_matches_cover': True}, 'out': {'sha256': 'a' * 64}, 'cover': {'sha256': sha(tall)}, 'cover_offset_ms': 5}
        spec = {**self.spec(both, instagram='vertical_cover', tiktok='face_cover_tall'), 'cover_in_cut': [cut]}
        for channel in spec['channels'].values():
            channel.pop('cover')
        self.assertIn('no cover with his face on instagram', self.problems(spec))
        # Named as another cover, drawn for another piece, or used by nobody.
        self.assertIn('its name in the manifest is face_cover_tall', self.problems(self.spec({**both, 'thumb_tall': tall}, instagram='vertical_cover', tiktok='thumb_tall')))
        self.assertIn('drawn for another piece', self.problems({**self.spec(both, instagram='vertical_cover', tiktok='face_cover_tall'), 'piece_id': PIECE[:-1] + '2'}))
        self.assertIn('no channel here', self.problems(self.spec(both, instagram='vertical_cover')))
        # The YouTube test has two arms.
        arm = {'thumb_wide': self.bill('thumb.png', '#B7A6FF'), 'face_cover_wide': wide}
        self.assertEqual(self.problems(self.spec(arm, youtube='thumb_wide')), '')
        self.assertEqual(self.problems(self.spec(arm, youtube='face_cover_wide')), '')
        self.assertIn('the other arm', self.problems(self.spec({'vertical_cover': bill, 'face_cover_wide': wide}, youtube='face_cover_wide')))

    def test_a_v5_file_that_is_no_face_cover_is_refused_beside_the_news_bill(self):
        bill = self.bill()
        plain = self.base / 'plain'
        plain.mkdir()
        Image.new('RGB', (108, 192), '#123456').save(plain / 'thumb-tall-1080x1920.jpg')
        row = {'format': 'tall', 'file': 'thumb-tall-1080x1920.jpg', 'sha256': sha(plain / 'thumb-tall-1080x1920.jpg')}
        ordinary = {'renderer': 'scripts/covers/make_covers.py', 'status': 'passed', 'issues': [], 'look': 'v5', 'families': {'vertical': 'portrait'}, 'inputs': {}, 'files': [row]}
        photo = {'his_photo': {'file': 'him.png', 'sha256': 'b' * 64}}
        # An ordinary v5 cover, one with a portrait from the story, and the same with the face record typed into it by hand.
        for name, receipt in (('ordinary', ordinary), ('older, with no look', {key: value for key, value in ordinary.items() if key != 'look'}),
                              ('typed on the row', {**ordinary, 'inputs': photo, 'files': [{**row, 'his_face': his_face.entry('tall')}]}),
                              ('typed, for more channels', {**ordinary, 'inputs': photo, 'families': {'vertical': 'face'},
                                                            'files': [{**row, 'his_face': {**his_face.entry('tall'), 'channels': {'instagram': 'its cover', 'tiktok': 'its cover'}}}]}),
                              ('no photograph of his', {**ordinary, 'families': {'vertical': 'face'}, 'files': [{**row, 'his_face': his_face.entry('tall')}]})):
            with self.subTest(name):
                (plain / 'covers.json').write_text(json.dumps(receipt), encoding='utf-8')
                self.assertEqual(his_face.recorded(plain), {})
                for asset in ('thumb_tall', 'face_cover_tall'):
                    said = self.problems({**self.spec({'vertical_cover': bill, asset: plain / 'thumb-tall-1080x1920.jpg'}, instagram='vertical_cover', tiktok=asset), 'receipts': ['covers', 'plain']})
                    self.assertIn('one piece is in one look', said)
                self.assertIn('no receipt says make_covers.py drew this file as a cover with his face', said)
                # And by every other way out, which ask this gate.
                said = bill_cards.refusal([('a.png', bill), ('b.jpg', plain / 'thumb-tall-1080x1920.jpg')])
                self.assertIn('b.jpg was drawn in v5, and the files with it are in the News Bill', said)
                self.assertIsNone(bill_cards.refusal([('b.jpg', plain / 'thumb-tall-1080x1920.jpg')]))

    def test_a_v5_file_with_no_record_is_refused(self):
        bill = self.bill()
        self.draw()
        face = self.covers / 'his-face/thumb-tall-1080x1920.jpg'
        self.assertIsNone(bill_cards.refusal([('a.png', bill), ('b.jpg', face)]))
        both = self.spec({'vertical_cover': bill, 'face_cover_tall': face}, instagram='vertical_cover', tiktok='face_cover_tall')
        receipt = face.with_name('covers.json')
        held = receipt.read_text(encoding='utf-8')
        away = self.base / 'away' / face.name
        away.parent.mkdir()
        shutil.copyfile(face, away)
        # A copy is the same file while the receipt stands beside the set. Then the receipt gone, and one that did not pass.
        self.assertIsNone(bill_cards.refusal([('a.png', bill), ('b.jpg', away)]))
        for change in (None, held.replace('"passed"', '"held"')):
            receipt.unlink(missing_ok=True)
            if change:
                receipt.write_text(change, encoding='utf-8')
            said = self.problems(both)
            self.assertIn('no receipt says make_covers.py drew this file as a cover with his face', said)
            for path in (face, away):
                self.assertRegex(bill_cards.refusal([('a.png', bill), ('b.jpg', path)]), 'b.jpg (was drawn in v5|has no receipt that says which look)')
        # A changed picture is no longer the one its receipt records.
        receipt.write_text(held, encoding='utf-8')
        Image.new('RGB', (1080, 1920), '#000000').save(face)
        self.assertIn('no receipt says make_covers.py drew this file', self.problems(self.spec({'vertical_cover': bill, 'face_cover_tall': face}, instagram='vertical_cover', tiktok='face_cover_tall')))

    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'ffmpeg is not on this machine')
    def test_a_news_bill_cut_takes_his_face_as_its_cover_and_no_other_v5_cover(self):
        import cover_in_cut
        self.bill()
        self.draw()
        cut = self.covers / 'short.mp4'
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'lavfi', '-i', 'testsrc2=size=1080x1920:rate=10:duration=1', '-f', 'lavfi', '-i', 'sine=duration=1',
                        '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-shortest', str(cut)], check=True)
        claims = [bill_cards.card('figure', '31% rise in junk', 'Junk made up 31% of questions.', 'The Journal, 9 April 2026: The count', 'https://thejournalpaper.net/count')]
        bill_cards.beside(cut, claims)
        with self.assertRaisesRegex(cover_in_cut.Refused, 'no reader has answered this card'):
            cover_in_cut.build(cut, self.covers / 'his-face', self.base / 'early.mp4', seconds=0.5)
        for one in bill_cards.cards_of(self.covers):
            bill_cards.answer(self.covers, one['id'], 'Ada Reed', True)
        made = self.base / 'out.mp4'
        receipt = cover_in_cut.build(cut, self.covers / 'his-face', made, seconds=0.5)
        self.assertIn(receipt['cover']['sha256'], his_face.recorded(self.covers))
        # The new cut is still a News Bill cut, and its cards are still answered.
        self.assertTrue(bill_cards.marked(made))
        self.assertIsNone(bill_cards.refusal([(made.name, made)]))
        folder = self.covers / 'his-face'
        data = json.loads((folder / 'covers.json').read_text(encoding='utf-8'))
        data['files'] = [{key: value for key, value in row.items() if key != 'his_face'} for row in data['files']]
        (folder / 'covers.json').write_text(json.dumps(data), encoding='utf-8')
        with self.assertRaisesRegex(cover_in_cut.Refused, 'was drawn in v5, and the files with it are in the News Bill'):
            cover_in_cut.build(cut, folder, self.base / 'second.mp4', seconds=0.5)

    def test_a_v5_piece_and_a_v5_cover_alone_are_as_they_were(self):
        self.draw()
        face = self.covers / 'his-face/thumb-tall-1080x1920.jpg'
        self.assertEqual(self.problems({**self.spec({'vertical_cover': 'c' * 64, 'face_cover_tall': face}, instagram='vertical_cover', tiktok='face_cover_tall'), 'look': 'v5'}), '')
        self.assertIn('one piece is in one look', self.problems({**self.spec({'vertical_cover': self.bill(), 'face_cover_tall': face}, instagram='vertical_cover', tiktok='face_cover_tall'), 'look': 'v5'}))


if __name__ == '__main__':
    unittest.main()
