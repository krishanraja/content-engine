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
            receipt(status='held')
            with self.assertRaisesRegex(cover_in_cut.Refused, 'did not pass'):
                cover_in_cut.pick_cover(folder, 1080, 1920)
            receipt()
            (folder / 'cover.png').write_bytes(b'another picture')
            with self.assertRaisesRegex(cover_in_cut.Refused, 'not the file covers.json recorded'):
                cover_in_cut.pick_cover(folder, 1080, 1920)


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
        self.assertEqual(json.loads((self.dir / 'cover-in-cut.json').read_text(encoding='utf-8')), receipt)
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

    def test_a_silent_cut_stays_silent(self):
        silent = self.dir / 'silent.mp4'
        subprocess.run(['ffmpeg', '-v', 'error', '-i', str(self.cut), '-an', '-c:v', 'copy', str(silent)], check=True)
        cover_in_cut.build(silent, self.covers, self.dir / 'new-silent.mp4')
        self.assertIsNone(cover_in_cut.probe(self.dir / 'new-silent.mp4')['audio'])


if __name__ == '__main__':
    unittest.main()
