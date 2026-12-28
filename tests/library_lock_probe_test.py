"""scripts/library/lock_probe.py: what its captures mean, in plain sentences. Synthetic hashes only; no browser."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts' / 'library'))
import lock_probe  # noqa: E402

SIGNED = {'a-outro': {'first_rgb24_sha256': 'f-signed', 'settled_rgb24_sha256': 's-signed'}}


def run(kind, first, settled, browser='159', label='x', text=0):
    return {'kind': kind, 'label': label, 'browser': browser,
            'templates': {'a-outro': {'first': first, 'settled': settled, 'first_frame_text_elements': text}}}


class ReadTest(unittest.TestCase):
    def test_a_matching_machine_explains_nothing(self):
        found = lock_probe.read(SIGNED, [run('as-rendered', 'f-signed', 's-signed'), run('repeat', 'f-signed', 's-signed')])
        same = 'Every signed opening and settled frame matches on this machine. Nothing here explains a mismatch.'
        self.assertEqual(found, ['This machine repeats itself: a second capture gave the same pixels.', same])
        unsteady = lock_probe.read(SIGNED, [run('as-rendered', 'f-signed', 's-signed'), run('repeat', 'f-other', 's-signed')])
        self.assertIn('does not repeat itself', unsteady[0])

    def test_the_case_measured_on_linux_on_26_dec(self):
        found = ' '.join(lock_probe.read(SIGNED, [
            run('as-rendered', 'f-here', 's-159'), run('repeat', 'f-here', 's-159'),
            run('browser', 'f-here', 's-older', browser='152'), run('revision', 'f-here', 's-159', label='2bb5e5fb')]))
        self.assertIn('does not draw the signed frames: a-outro (first and settled frame)', found)
        self.assertIn('This machine repeats itself', found)
        self.assertIn('The Library inputs are ruled out: the Library and fonts at 2bb5e5fb', found)
        self.assertIn('The browser build does not change the opening frames here: 159 and 152', found)
        self.assertIn('The browser build changes the settled frames here', found)
        self.assertIn('draw no type and still differ from the signed ones, so the fonts cannot be the whole cause', found)

    def test_it_names_a_build_or_a_revision_that_does_match_and_a_machine_that_does_not_repeat(self):
        found = ' '.join(lock_probe.read(SIGNED, [
            run('as-rendered', 'f-here', 's-here', text=2), run('repeat', 'f-other', 's-here'),
            run('browser', 'f-signed', 's-signed', browser='151'), run('revision', 'f-signed', 's-signed', label='abc1234')]))
        self.assertIn('does not repeat itself', found)
        self.assertIn('A browser build draws the signed frames on this machine: 151.', found)
        self.assertIn('The Library inputs changed the pixels', found)
        self.assertIn('The Library at abc1234 matches the signed frames', found)
        self.assertNotIn('fonts cannot be the whole cause', found)

    def test_launch_settings_are_read_by_which_frame_they_move(self):
        found = lock_probe.read(SIGNED, [
            run('as-rendered', 'f-here', 's-here'), run('repeat', 'f-here', 's-here'),
            run('launch', 'f-here', 's-here', label='gpu-off'), run('launch', 'f-here', 's-here', label='font-hinting-none'),
            run('launch', 'f-here', 's-tile', label='one-large-raster-tile'),
            run('launch', 'f-p3', 's-p3', label='colour-profile-display-p3'),
            {'kind': 'launch-not-started', 'label': 'gpu-raster-vulkan-in-software', 'error': 'no such device'}])
        self.assertIn("2 of 5 launch settings give the same pixels as the renderer's own: gpu-off, font-hinting-none.", found)
        self.assertIn('These launch settings change the opening frames, which draw no type: colour-profile-display-p3.', found)
        self.assertIn('These launch settings leave the opening frames alone and change the settled frames, which set type: '
                      'one-large-raster-tile.', found)
        self.assertIn('No launch setting tried draws the signed frames on this machine.', found)
        self.assertIn('These launch settings could not start the browser here, so they say nothing: gpu-raster-vulkan-in-software.', found)
        winner = lock_probe.read(SIGNED, [run('as-rendered', 'f-here', 's-here'), run('launch', 'f-signed', 's-signed', label='gpu-off')])
        self.assertIn('A launch setting draws the signed frames on this machine: gpu-off.', winner)

    def test_a_revision_that_cannot_be_drawn_says_nothing_and_a_build_gets_a_pixel_count(self):
        other = run('browser', 'f-here', 's-older', browser='152')
        other['differs_from_this_machine'] = {'a-outro': {'first': {'pixels': 0, 'of': 100, 'box': None},
                                                          'settled': {'pixels': 7, 'of': 100, 'box': [1, 2, 3, 4]}}}
        found = lock_probe.read(SIGNED, [run('as-rendered', 'f-here', 's-159'), other,
                                         {'kind': 'revision-not-drawn', 'label': 'abc1234', 'error': 'a network error'}])
        self.assertIn('The Library at abc1234 could not be drawn on this machine, so it says nothing: a network error', found)
        self.assertIn('a-outro, settled frame: 7 of 100 pixels differ between 159 and 152, all inside the box [1, 2, 3, 4] '
                      '(left, top, right, bottom).', found)
        self.assertFalse([line for line in found if 'first frame:' in line])

    def test_a_setting_counts_as_the_graphics_card_only_when_the_browser_says_so(self):
        software = {'compositing': 'Software only. Hardware acceleration disabled', 'rasterization': 'Software only', 'renderer': 'SwiftShader'}
        half = {**software, 'rasterization': 'Hardware accelerated on all pages'}
        card = {'compositing': 'Hardware accelerated', 'rasterization': 'Hardware accelerated on all pages', 'renderer': 'Mesa'}
        base = [{**run('as-rendered', 'f-here', 's-here'), 'painting': software}, run('repeat', 'f-here', 's-here')]
        untested = lock_probe.read(SIGNED, [*base, {**run('launch', 'f-here', 's-here', label='asked'), 'painting': half}])
        self.assertIn('No launch setting made this browser paint on a graphics path, so graphics-card painting is untested here.', untested)
        moved = lock_probe.read(SIGNED, [*base, {**run('launch', 'f-card', 's-card', label='opengl'), 'painting': card}])
        self.assertIn('Painting on the graphics path instead of in software changes the opening frames here: opengl.', moved)
        self.assertFalse([line for line in moved if 'untested' in line])
        self.assertIn("The renderer's own browser paints in software here, without a graphics card.", moved)

    def test_a_right_machine_with_a_newer_browser_is_told_apart_from_a_wrong_machine(self):
        words = 'The opening frames match and the settled ones do not'
        right = lock_probe.read(SIGNED, [run('as-rendered', 'f-signed', 's-here'), run('repeat', 'f-signed', 's-here')])
        wrong = lock_probe.read(SIGNED, [run('as-rendered', 'f-here', 's-here'), run('repeat', 'f-here', 's-here')])
        self.assertTrue([line for line in right if line.startswith(words)])
        self.assertFalse([line for line in wrong if line.startswith(words)])

    def test_a_kept_browser_that_cannot_start_is_said_and_the_rest_still_counts(self):
        found = lock_probe.read(SIGNED, [run('as-rendered', 'f-here', 's-here'), run('repeat', 'f-here', 's-here'),
                                         {'kind': 'browser-not-started', 'label': 'chromium-1200', 'error': 'gone'}])
        self.assertIn('The browser at chromium-1200 could not draw the frames, so it says nothing: gone', found)

    def test_an_error_kept_in_the_report_names_no_home_folder(self):
        home = Path.home()
        said = lock_probe.plain(f'Executable missing at {home}/x/chrome\nmore')
        self.assertEqual(said, 'Executable missing at ~/x/chrome')

    def test_a_mixed_answer_about_painting_is_not_called_software(self):
        mixed = {'compositing': 'Hardware accelerated', 'rasterization': 'Software only', 'renderer': 'A card'}
        found = lock_probe.read(SIGNED, [{**run('as-rendered', 'f-here', 's-here'), 'painting': mixed}, run('repeat', 'f-here', 's-here')])
        self.assertIn('paints here is mixed', found[0])

    def test_what_the_browser_paints_with_is_read_from_its_own_page(self):
        text = '* \nCompositing\n: \nHardware accelerated\n* \nRasterization\n: \nHardware accelerated on all pages\nGL_RENDERER\n: \nANGLE (A card)\n'
        self.assertEqual(lock_probe.read_painting(text), {'compositing': 'Hardware accelerated',
                         'rasterization': 'Hardware accelerated on all pages', 'renderer': 'ANGLE (A card)'})
        self.assertEqual(lock_probe.read_painting(''), {'compositing': None, 'rasterization': None, 'renderer': None})

    def test_kept_builds_are_found_newest_first_and_the_headless_shell_is_left_out(self):
        with tempfile.TemporaryDirectory() as tmp:
            for path in ('chromium-999/chrome-win/chrome.exe', 'chromium-1243/chrome-win64/chrome.exe',
                         'chromium_headless_shell-1243/chrome-win/chrome.exe', 'chromium-1300/INSTALLATION_COMPLETE'):
                (Path(tmp) / path).parent.mkdir(parents=True, exist_ok=True)
                (Path(tmp) / path).write_bytes(b'')
            found = [p.relative_to(tmp).as_posix() for p in lock_probe.installed_browsers(tmp)]
        self.assertEqual(found, ['chromium-1243/chrome-win64/chrome.exe', 'chromium-999/chrome-win/chrome.exe'])

    def test_two_pictures_are_compared_pixel_by_pixel(self):
        from PIL import Image
        mine = Image.new('RGB', (10, 10), (10, 20, 30))
        other = mine.copy()
        self.assertEqual(lock_probe.differing(mine, other), {'pixels': 0, 'of': 100, 'box': None})
        other.putpixel((2, 3), (10, 20, 31))   # one channel, by one level
        other.putpixel((5, 6), (11, 20, 30))
        self.assertEqual(lock_probe.differing(mine, other), {'pixels': 2, 'of': 100, 'box': [2, 3, 6, 7]})
        self.assertTrue(lock_probe.differing(mine, Image.new('RGB', (5, 5)))['sizes_differ'])

    def test_every_launch_setting_adds_to_the_renderers_own_and_names_its_switches(self):
        self.assertEqual(len(lock_probe.LAUNCH_SETTINGS), 16)
        for name, how in lock_probe.LAUNCH_SETTINGS.items():
            with self.subTest(setting=name):
                self.assertTrue(how['args'] or how.get('channel') is False)
                self.assertTrue(all(arg.startswith('--') for arg in how['args']))
        self.assertIn('--force-color-profile=display-p3-d65', lock_probe.LAUNCH_SETTINGS['colour-profile-display-p3']['args'])

    def test_the_report_is_a_new_file_outside_the_checkout(self):
        self.assertEqual(lock_probe.main(['--report', str(ROOT / 'probe.json')]), 1)
        with tempfile.TemporaryDirectory() as tmp:
            existing = Path(tmp) / 'probe.json'
            existing.write_text('{}', encoding='utf-8')
            self.assertEqual(lock_probe.main(['--report', str(existing)]), 1)
            self.assertEqual(json.loads(existing.read_text(encoding='utf-8')), {})
            self.assertEqual(lock_probe.main(['--report', str(Path(tmp) / 'probe.txt')]), 1)


if __name__ == '__main__':
    unittest.main()
