"""scripts/covers/cover_in_cut.py: the designed cover becomes the closing second of a delivered cut, and the middle of
that second is cover_offset_ms (docs/production/COVER-STANDARD.md, "Every posted video carries its designed cover").
Synthetic clips and pictures only, made here with FFmpeg and Pillow."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts' / 'covers'))
import cover_in_cut  # noqa: E402

HAVE_FFMPEG = bool(shutil.which('ffmpeg') and shutil.which('ffprobe'))


class PureTest(unittest.TestCase):
    def test_the_offset_is_the_middle_of_the_closing_second(self):
        self.assertEqual(cover_in_cut.offset_ms(50, (25, 1), 1.0), 2500)
        self.assertEqual(cover_in_cut.offset_ms(2670, (30000, 1001), 1.0), 89589)

    def test_a_cover_is_taken_only_from_a_passed_receipt_with_matching_bytes_and_shape(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            with self.assertRaisesRegex(cover_in_cut.Refused, 'make the covers first'):
                cover_in_cut.pick_cover(folder, 1080, 1920)
            (folder / 'cover.png').write_bytes(b'synthetic cover')
            row = {'format': 'vertical', 'file': 'cover.png', 'dimensions': [1080, 1920],
                   'sha256': hashlib.sha256(b'synthetic cover').hexdigest()}

            def receipt(**changes):
                (folder / 'covers.json').write_text(json.dumps({'status': 'passed', 'files': [row], **changes}), encoding='utf-8')

            receipt()
            self.assertEqual(cover_in_cut.pick_cover(folder, 540, 960)['file'], 'cover.png')
            with self.assertRaisesRegex(cover_in_cut.Refused, 'never stretched or cropped'):
                cover_in_cut.pick_cover(folder, 1080, 1350)
            with self.assertRaisesRegex(cover_in_cut.Refused, 'names no youtube cover'):
                cover_in_cut.pick_cover(folder, 1920, 1080)
            for size in (None, [], ['1080', '1920'], [0, 0]):
                receipt(files=[{**row, 'dimensions': size}])
                with self.assertRaisesRegex(cover_in_cut.Refused, 'does not say how large'):
                    cover_in_cut.pick_cover(folder, 1080, 1920)
            receipt(status='held')
            with self.assertRaisesRegex(cover_in_cut.Refused, 'did not pass'):
                cover_in_cut.pick_cover(folder, 1080, 1920)
            receipt()
            (folder / 'cover.png').write_bytes(b'another picture')
            with self.assertRaisesRegex(cover_in_cut.Refused, 'not the file covers.json recorded'):
                cover_in_cut.pick_cover(folder, 1080, 1920)

    def test_the_colour_matrix_is_the_cuts_own_tag_or_the_one_players_assume_for_its_size(self):
        def shape(width, height, pix_fmt='yuv420p', **tags):
            return {'width': width, 'height': height, 'pix_fmt': pix_fmt, 'tags': tags}

        tagged = cover_in_cut.colour_of(shape(540, 960, color_space='bt709', color_range='tv'))
        self.assertEqual((tagged['matrix'], tagged['range'], tagged['assumed']), ('bt709', 'tv', False))
        self.assertEqual(tagged['tags'], {'color_space': 'bt709', 'color_range': 'tv'})
        old = cover_in_cut.colour_of(shape(1920, 1080, color_space='smpte170m'))
        self.assertEqual((old['matrix'], old['assumed']), ('smpte170m', False))
        for size, matrix in (((1080, 1920), 'bt709'), ((1280, 720), 'bt709'), ((720, 576), 'smpte170m'), ((180, 320), 'smpte170m')):
            with self.subTest(size=size):
                guessed = cover_in_cut.colour_of(shape(*size))
                self.assertEqual((guessed['matrix'], guessed['assumed'], guessed['tags']), (matrix, True, {}))
        self.assertEqual(cover_in_cut.colour_of(shape(540, 960, color_range='pc'))['range'], 'pc')
        self.assertEqual(cover_in_cut.colour_of(shape(540, 960, pix_fmt='yuvj420p'))['range'], 'pc')
        with self.assertRaisesRegex(cover_in_cut.Refused, 'high dynamic range'):
            cover_in_cut.colour_of(shape(1080, 1920, color_space='bt2020nc', color_transfer='smpte2084'))
        with self.assertRaisesRegex(cover_in_cut.Refused, 'wider gamut'):
            cover_in_cut.colour_of(shape(1080, 1920, color_primaries='bt2020', color_transfer='bt709'))
        with self.assertRaisesRegex(cover_in_cut.Refused, 'cannot convert a cover to'):
            cover_in_cut.colour_of(shape(1080, 1920, color_space='ycgco'))

    def test_a_receipt_carries_its_cuts_own_name(self):
        self.assertEqual(cover_in_cut.receipt_path(Path('out/tall.mp4')), Path('out/tall.cover-in-cut.json'))
        self.assertEqual(cover_in_cut.receipt_path(Path('out/wide.final.mp4')), Path('out/wide.final.cover-in-cut.json'))

    def test_a_colour_shift_is_measured_over_whole_areas_not_single_pixels(self):
        flat = bytes([200, 40, 40]) * (32 * 32)
        moved = bytes([188, 52, 40]) * (32 * 32)
        noisy = bytes(value + (3 if index % 2 else -3) for index, value in enumerate(flat))
        self.assertEqual(cover_in_cut.colour_shift(flat, flat, 32, 32), 0)
        self.assertAlmostEqual(cover_in_cut.colour_shift(flat, moved, 32, 32), 8.0)
        self.assertEqual(cover_in_cut.mean_difference(flat, noisy), 3)
        self.assertLess(cover_in_cut.colour_shift(flat, noisy, 32, 32), 1)


@unittest.skipUnless(HAVE_FFMPEG, 'FFmpeg is not on this machine')
class BuildTest(unittest.TestCase):
    def setUp(self):
        from PIL import Image
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.cut = self.dir / 'cut.mp4'
        subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'testsrc=size=180x320:rate=25:duration=2',
                        '-f', 'lavfi', '-i', 'sine=frequency=440:duration=2', '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
                        '-c:a', 'aac', '-shortest', str(self.cut)], check=True)
        self.covers = self.dir / 'covers'
        self.covers.mkdir()
        picture = Image.new('RGB', (360, 640), (255, 106, 77))
        picture.paste((12, 21, 18), (0, 0, 360, 300))
        picture.save(self.covers / 'cover.png')
        (self.covers / 'covers.json').write_text(json.dumps({'status': 'passed', 'files': [
            {'format': 'vertical', 'file': 'cover.png', 'dimensions': [360, 640],
             'sha256': hashlib.sha256((self.covers / 'cover.png').read_bytes()).hexdigest()}]}), encoding='utf-8')

    def test_the_cover_becomes_the_closing_second_and_the_receipt_says_where(self):
        out = self.dir / 'new.mp4'
        before = self.cut.read_bytes()
        receipt = cover_in_cut.build(self.cut, self.covers, out)
        self.assertEqual(self.cut.read_bytes(), before)
        self.assertEqual(receipt['cover_offset_ms'], 2500)
        self.assertEqual(receipt['cut']['frames'], 50)
        self.assertAlmostEqual(receipt['out']['frames'], 75, delta=1)
        self.assertTrue(receipt['check']['frame_matches_cover'])
        self.assertEqual(json.loads((self.dir / 'new.cover-in-cut.json').read_text(encoding='utf-8')), receipt)
        self.assertFalse((self.dir / 'cover-in-cut.json').exists())
        # An untagged cut this small is read as players read it, with BT.601, and stays untagged.
        self.assertEqual(receipt['colour'], {'matrix': 'smpte170m', 'range': 'tv', 'tags': {}, 'matrix_assumed_from_size': True})
        self.assertLessEqual(receipt['check']['colour_shift_of_255'], cover_in_cut.COLOUR_SHIFT)
        self.assertEqual(receipt['out']['sha256'], hashlib.sha256(out.read_bytes()).hexdigest())
        made = cover_in_cut.probe(out)
        self.assertEqual((made['width'], made['height'], made['rate']), (180, 320, (25, 1)))
        self.assertIsNotNone(made['audio'])
        # The film before the cover is still the film: its first frame is nothing like the cover.
        first = cover_in_cut.frame_at(out, 0, 180, 320)
        closing = cover_in_cut.frame_at(out, 2500, 180, 320)
        self.assertGreater(cover_in_cut.mean_difference(first, closing), 20)
        self.assertEqual([p.name for p in self.dir.iterdir() if p.name.startswith('.cover-in-cut-')], [])

    def test_it_never_overwrites_a_cut_and_refuses_in_plain_words(self):
        out = self.dir / 'new.mp4'
        out.write_bytes(b'an earlier cut')
        with self.assertRaisesRegex(cover_in_cut.Refused, 'never overwritten'):
            cover_in_cut.build(self.cut, self.covers, out)
        self.assertEqual(out.read_bytes(), b'an earlier cut')
        with self.assertRaisesRegex(cover_in_cut.Refused, 'never overwritten'):
            cover_in_cut.build(self.cut, self.covers, self.cut)
        with self.assertRaisesRegex(cover_in_cut.Refused, 'between half a second and three seconds'):
            cover_in_cut.build(self.cut, self.covers, self.dir / 'long.mp4', seconds=10)
        self.assertEqual(cover_in_cut.main([str(self.dir / 'missing.mp4'), '--covers', str(self.covers), '--out', str(self.dir / 'x.mp4')]), 1)
        self.assertFalse((self.dir / 'x.mp4').exists())

    def tagged_cut(self, name, size, *tags):
        cut = self.dir / name
        subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', f'testsrc=size={size}:rate=25:duration=1',
                        '-c:v', 'libx264', '-pix_fmt', 'yuv420p', *tags, str(cut)], check=True)
        return cut

    def saturated_covers(self):
        """A cover of flat, saturated colours, where a wrong colour matrix shows most."""
        from PIL import Image
        folder = self.dir / 'saturated'
        folder.mkdir()
        picture = Image.new('RGB', (360, 640), (20, 200, 40))
        picture.paste((230, 60, 50), (0, 0, 360, 200))
        picture.paste((120, 230, 180), (0, 200, 360, 400))
        picture.save(folder / 'cover.png')
        (folder / 'covers.json').write_text(json.dumps({'status': 'passed', 'files': [
            {'format': 'vertical', 'file': 'cover.png', 'dimensions': [360, 640],
             'sha256': hashlib.sha256((folder / 'cover.png').read_bytes()).hexdigest()}]}), encoding='utf-8')
        return folder

    BT709 = ('-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv')
    BT601 = ('-colorspace', 'smpte170m', '-color_primaries', 'smpte170m', '-color_trc', 'smpte170m', '-color_range', 'tv')

    def colours_at(self, video, at_ms, matrix):
        """The cover's three colours as a player that honours `matrix` shows them, read by FFmpeg's own conversion with
        the matrix named, which is a second opinion on cover_in_cut's own arithmetic."""
        data = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{at_ms / 1000:.3f}', '-i', str(video), '-frames:v', '1',
                               '-vf', f'scale=180:320:in_color_matrix={matrix}:in_range=tv,format=rgb24',
                               '-f', 'rawvideo', 'pipe:1'], check=True, capture_output=True).stdout
        return [tuple(data[(y * 180 + 90) * 3:(y * 180 + 90) * 3 + 3]) for y in (50, 150, 260)]

    def test_the_cover_keeps_its_colours_on_a_cut_tagged_bt709_and_on_one_tagged_bt601(self):
        covers = self.saturated_covers()
        wanted = [(230, 60, 50), (120, 230, 180), (20, 200, 40)]
        for name, tags, matrix in (('hd', self.BT709, 'bt709'), ('sd', self.BT601, 'smpte170m')):
            with self.subTest(cut=name):
                cut = self.tagged_cut(f'{name}.mp4', '180x320', *tags)
                out = self.dir / f'{name}-new.mp4'
                receipt = cover_in_cut.build(cut, covers, out)
                self.assertEqual(receipt['colour']['matrix'], matrix)
                self.assertFalse(receipt['colour']['matrix_assumed_from_size'])
                self.assertEqual(cover_in_cut.probe(out)['tags'], cover_in_cut.probe(cut)['tags'])
                self.assertLess(receipt['check']['mean_difference_of_255'], 2)
                for seen, colour in zip(self.colours_at(out, receipt['cover_offset_ms'], matrix), wanted):
                    for got, want in zip(seen, colour):
                        self.assertAlmostEqual(got, want, delta=4)

    def test_a_cover_converted_with_another_matrix_is_refused_by_the_readback(self):
        covers = self.saturated_covers()
        cut = self.tagged_cut('hd.mp4', '180x320', *self.BT709)
        right = dict(cover_in_cut.MATRICES)
        # The fault this guards against: the cover converted with BT.601 on a cut whose tag says BT.709.
        cover_in_cut.MATRICES = {**right, 'bt709': ('smpte170m', *right['bt709'][1:])}
        self.addCleanup(setattr, cover_in_cut, 'MATRICES', right)
        with self.assertRaisesRegex(cover_in_cut.Refused, 'is not the cover|in other colours'):
            cover_in_cut.build(cut, covers, self.dir / 'wrong.mp4')
        self.assertFalse((self.dir / 'wrong.mp4').exists())
        self.assertFalse((self.dir / 'wrong.cover-in-cut.json').exists())

    def test_a_tall_cut_and_a_wide_cut_each_keep_a_receipt_in_one_folder(self):
        from PIL import Image
        Image.new('RGB', (640, 360), (255, 106, 77)).save(self.covers / 'wide.jpg', quality=95)
        receipt = json.loads((self.covers / 'covers.json').read_text(encoding='utf-8'))
        receipt['files'].append({'format': 'youtube', 'file': 'wide.jpg', 'dimensions': [640, 360],
                                 'sha256': hashlib.sha256((self.covers / 'wide.jpg').read_bytes()).hexdigest()})
        (self.covers / 'covers.json').write_text(json.dumps(receipt), encoding='utf-8')
        wide = self.tagged_cut('wide.mp4', '320x180')
        out = self.dir / 'out'
        out.mkdir()
        tall = cover_in_cut.build(self.cut, self.covers, out / 'tall.mp4')
        made = cover_in_cut.build(wide, self.covers, out / 'wide.mp4')
        self.assertEqual(sorted(p.name for p in out.iterdir()),
                         ['tall.cover-in-cut.json', 'tall.mp4', 'wide.cover-in-cut.json', 'wide.mp4'])
        self.assertEqual(json.loads((out / 'tall.cover-in-cut.json').read_text(encoding='utf-8')), tall)
        self.assertEqual(json.loads((out / 'wide.cover-in-cut.json').read_text(encoding='utf-8')), made)
        self.assertEqual((tall['cover']['format'], made['cover']['format']), ('vertical', 'youtube'))

    def test_an_earlier_receipt_is_never_overwritten(self):
        (self.dir / 'new.cover-in-cut.json').write_text('an earlier receipt', encoding='utf-8')
        with self.assertRaisesRegex(cover_in_cut.Refused, 'receipt is never overwritten'):
            cover_in_cut.build(self.cut, self.covers, self.dir / 'new.mp4')
        self.assertFalse((self.dir / 'new.mp4').exists())
        self.assertEqual((self.dir / 'new.cover-in-cut.json').read_text(encoding='utf-8'), 'an earlier receipt')

    def test_a_silent_cut_stays_silent(self):
        silent = self.dir / 'silent.mp4'
        subprocess.run(['ffmpeg', '-v', 'error', '-i', str(self.cut), '-an', '-c:v', 'copy', str(silent)], check=True)
        cover_in_cut.build(silent, self.covers, self.dir / 'new-silent.mp4')
        self.assertIsNone(cover_in_cut.probe(self.dir / 'new-silent.mp4')['audio'])


if __name__ == '__main__':
    unittest.main()
