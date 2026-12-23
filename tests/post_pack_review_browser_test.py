"""Keyboard, no-script and reflow checks for the editor's private review."""
from datetime import date
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

from playwright.sync_api import sync_playwright
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from post_pack_recovery_test import rehearse, rewritten_copy, ROOT  # noqa: E402
import pack_review  # noqa: E402

sys.path.insert(0, str(ROOT / 'scripts/pages'))
import brand  # noqa: E402


class ReviewBrowser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name).resolve() / 'demo'
        pack = rehearse(cls.root)
        cls.documents = [(cls.root / name).read_text(encoding='utf-8') for name in
                         ('01-check-the-edit.html', '02-review-the-files.html', '03-interrupted-build.html')]
        cls.documents.append(pack_review.render(pack_review.review(pack, 0, date(2026, 12, 23))))
        (pack / '4 Social/carousel-copy.txt').unlink()
        cls.documents.append(pack_review.render(pack_review.review(pack)))
        pw = sync_playwright().start()
        cls.addClassCleanup(pw.stop)
        cls.browser = pw.firefox.launch() if os.getenv('MYMU_BROWSER') == 'firefox' else brand.browser(pw)
        cls.addClassCleanup(cls.browser.close)

    def open(self, index, scripts=True):
        page = self.browser.new_page(viewport={'width': 390, 'height': 844}, java_script_enabled=scripts,
                                     reduced_motion='reduce', offline=True)
        self.addCleanup(page.close)
        self.requests = []
        page.on('request', lambda r: self.requests.append(r.url))
        page.set_default_timeout(5000)
        page.set_content(self.documents[index], wait_until='domcontentloaded')
        if scripts:
            page.evaluate('document.fonts.ready')
        return page

    def test_keyboard_and_no_script(self):
        for enabled in (True, False):
            page = self.open(0, enabled)
            self.assertIn('42', page.locator('main').inner_text())
            self.assertEqual('24', page.locator('.focus mark').inner_text())
            self.assertFalse(page.locator('.compare').is_visible())
            page.keyboard.press('Tab')
            self.assertEqual('Compare the two versions', page.locator(':focus').inner_text().strip())
            self.assertGreaterEqual(page.locator(':focus').evaluate('s=>parseInt(getComputedStyle(s).outlineWidth)'), 3)
            page.keyboard.press('Enter')
            self.assertEqual(['42', '24'], page.locator('.compare mark').all_inner_texts())
            def arrow(summary):
                return summary.evaluate("s=>getComputedStyle(s,'::after').transform")
            outer = page.locator(':focus')
            inner = page.locator('details details > summary').first
            self.assertNotEqual(arrow(outer), arrow(inner))
            page.keyboard.press('Tab')
            page.keyboard.press('Enter')
            self.assertEqual(arrow(page.locator('details > summary').first), arrow(inner))
            page.keyboard.press('Space')
            page.keyboard.press('Shift+Tab')
            page.keyboard.press('Space')
            self.assertFalse(page.locator('.compare').is_visible())
            page.keyboard.press('Tab')
            self.assertEqual('Sources for the packed text (2)', page.locator(':focus').inner_text().strip())
            page.keyboard.press('Enter')
            self.assertIn('Row 25 · R-25', page.locator('details[open]').inner_text())
            page.keyboard.press('Space')
            page.keyboard.press('Tab')
            self.assertEqual('Files and checksums', page.locator(':focus').inner_text().strip())
            page.keyboard.press('Enter')
            self.assertIn('short.srt', page.locator('details[open]').inner_text())
            self.assertEqual([], self.requests)
            self.assertEqual(0, page.locator('a, form, script, iframe').count())

    def test_reads_status_separately_from_the_brand_or_file_name(self):
        # Orca runs adjacent text nodes in a flex row together, even across a visual gap.
        states = [('Edit on hold', 'Verified'), ('Checksums match', 'Changed'), ('Check needed', 'Changed')]
        for index, (status, file_status) in enumerate(states):
            with self.subTest(status=status):
                page = self.open(index, scripts=False)
                self.assertEqual(['Content Engine', status],
                                 page.locator('header').get_by_role('paragraph').all_text_contents())
                self.assertEqual(['Local review', 'Nothing sent'],
                                 page.locator('footer').get_by_role('paragraph').all_text_contents())
                page.get_by_text('Files and checksums', exact=True).press('Enter')
                rows = page.locator('.row')
                self.assertEqual(4, rows.count())
                for row in rows.all():
                    name, state = row.get_by_role('paragraph').all_text_contents()
                    self.assertTrue(name.strip())
                    self.assertEqual(file_status, state)
                self.assertEqual([], self.requests)

    def test_keyboard_returns_to_the_exact_amount_in_a_long_correction(self):
        intro = 'A row can be a second observation of the same entry. ' * 38
        old = intro + 'The fee for R-25 was £105.00. The date was 2026-12-18.'
        new = intro + 'The fee for R-01 was £60.00. The date was 2026-12-21.'
        result = pack_review.Review(self.root, before=old, after=new, compared=True)
        for enabled in (True, False):
            page = self.open(0, scripts=enabled)
            page.set_content(pack_review.render(result))
            page.locator('details > summary').first.focus()
            page.keyboard.press('Enter')
            page.keyboard.press('Tab')
            self.assertEqual('£105.00', page.locator('.targets a:focus bdi').inner_text())
            for token in ('£105.00', '£60.00', 'R-01'):
                if token == 'R-01':
                    page.locator('.figures summary').focus()
                    page.keyboard.press('Space')
                link = page.locator('.targets a').filter(has_text=token).first
                link.focus()
                page.keyboard.press('Enter')
                target = page.locator('.passage a:focus')
                self.assertEqual(target.inner_text(), token)
                box = target.bounding_box()
                self.assertGreaterEqual(box['y'], 0)
                self.assertLess(box['y'], 844)
                page.keyboard.press('Enter')
                self.assertEqual(page.locator('.targets a:focus').get_attribute('id'), link.get_attribute('id'))
            self.assertEqual(page.locator('.passage').all_text_contents(), [old, new])
            self.assertFalse(self.requests)

    def test_passage_list_handles_changed_words_without_a_figure_index(self):
        def article(prefix):
            return '\n\n'.join(f'{prefix} {word}.' for word in ('tea', 'bread', 'fruit', 'eggs', 'rice'))
        result = pack_review.Review(self.root, before=article('Old'), after=article('New'), compared=True)
        page = self.open(0, scripts=False)
        page.set_content(pack_review.render(result))
        page.locator('details > summary').first.focus()
        page.keyboard.press('Enter')
        self.assertEqual(page.locator('.figures').count(), 0)
        page.keyboard.press('Tab')
        self.assertIn('Jump to a passage', page.locator(':focus').inner_text())
        page.keyboard.press('Space')
        page.locator('#list-5').focus()
        page.keyboard.press('Enter')
        self.assertEqual(page.locator(':focus').get_attribute('id'), 'passage-5')
        page.keyboard.press('Space')
        self.assertEqual(page.locator('.passage:visible').all_inner_texts(), ['Old rice.', 'New rice.'])
        page.keyboard.press('Tab')
        page.keyboard.press('Enter')
        self.assertEqual(page.locator(':focus').get_attribute('id'), 'list-5')
        self.assertFalse(self.requests)

    def test_earlier_quantities_in_new_copy_have_file_and_channel_locations(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve()
            folder = rewritten_copy(root, root / 'packs')
            document = pack_review.render(pack_review.review(folder))
        page = self.open(0, scripts=False)
        page.set_content(document)
        self.assertEqual('Check the earlier wording.', page.locator('h1').text_content())
        self.assertEqual('42 distinct entries', page.locator('.wording mark').text_content())
        self.assertIn('24 distinct entries', page.locator('.wording').text_content())
        self.assertEqual(5, page.locator('.wording li').count())
        self.assertEqual('3 Video/short.srt · line 3', page.locator('.wording li').first.text_content())
        self.assertIn('Alt text 1 · linkedin', page.locator('.wording li').last.text_content())
        for width in (320, 390, 1280):
            page.set_viewport_size({'width': width, 'height': 844})
            self.assertLessEqual(page.locator('.wording').bounding_box()['width'], width)
        self.assertEqual([], self.requests)

    def test_cover_views_work_without_scripts_or_network(self):
        # A small fixture exercises the same report path without the Library or any external assets.
        folder = self.root / 'preview'
        images = folder / pack_review.library.COVERS
        images.mkdir(parents=True)
        png = images / 'substack-cover-1200x630.png'
        tall = images / 'tall.jpg'
        vertical = images / 'vertical.png'
        Image.new('RGB', (1200, 630), '#15524c').save(png)
        Image.new('RGB', (1080, 1920), '#15524c').save(tall)
        Image.new('RGB', (1080, 1920), '#7ef0c0').save(vertical)
        receipt = images / 'covers.json'
        receipt.write_text(json.dumps({'inputs': {'cover': ['Different', 'title']}, 'files': [
            {'format': 'substack', 'headline': {'words': 'One figure'}, 'sha256': pack_review.sha256_of(png)},
            {'format': 'vertical', 'sha256': pack_review.sha256_of(vertical)},
            {'format': 'tall', 'sha256': pack_review.sha256_of(tall)}]}))
        zones = ROOT / 'config/channel-safe-zones.json'
        checks = dict(repeat='unread', repeat_sha256='a' * 64, flags=1, crop=True, other_day=False,
                      zones_sha256=pack_review.sha256_of(zones), channel_hits={'tall': 1, 'vertical': None})
        rows = [dict(path=p.relative_to(folder).as_posix(), bytes=p.stat().st_size, purpose='Preview',
                     sha256=pack_review.sha256_of(p)) for p in (png, receipt, vertical, tall)]
        info = dict(post_folder='Preview', files=rows, cover_checks=checks, packed_on='2026-12-21')
        version = pack_review.Version(folder, info, hashlib.sha256(receipt.read_bytes()).hexdigest())
        doc = pack_review.render(pack_review.Review(folder, current=version))
        self.documents.append(doc)
        self.addCleanup(self.documents.pop)
        page = self.open(-1, scripts=False)
        self.assertIn('No repeated corrections were checked', page.locator('main').inner_text())
        page.locator('.crop summary').focus()
        page.keyboard.press('Space')
        page.keyboard.press('Tab')
        image = page.locator('.crop img')
        self.assertEqual(image.get_attribute('alt'), 'Substack cover. One figure')
        self.assertEqual(1200, image.evaluate('i=>i.naturalWidth'))
        for width, size in [(390, 100), (1280, 100), (320, 200)]:
            page.set_viewport_size({'width': width, 'height': 860})
            page.evaluate("n=>document.documentElement.style.fontSize=n+'%'", size)
            for view in ('edges', 'trim', 'full'):
                self.assertEqual(page.locator(':focus:checked').input_value(), view)
                box = image.bounding_box()
                self.assertAlmostEqual(box['width'] / box['height'], 1.5 if view == 'trim' else 1200 / 630, places=2)
                shaded = page.locator('.frame').evaluate("f=>getComputedStyle(f,'::before').content !== 'none'")
                self.assertEqual(shaded, view == 'edges')
                self.assertTrue(page.evaluate('document.documentElement.scrollWidth <= innerWidth'))
                page.keyboard.press('ArrowRight')
        page.locator('.channels summary').focus()
        page.keyboard.press('Space')
        page.keyboard.press('Tab')
        self.assertTrue(page.locator('.channels .tall').is_visible())
        self.assertIn('1 possible text overlap', page.locator('.channels .tall').inner_text())
        for channel in ('instagram_grid', 'instagram_profile', 'instagram_reels', 'tiktok', 'youtube_shorts', 'full'):
            self.assertEqual(channel, page.locator(':focus:checked').input_value())
            box = page.locator('.phone img:visible').bounding_box()
            self.assertAlmostEqual(box['width'] / box['height'], .75 if channel == 'instagram_grid' else 9/16, places=2)
            areas = json.loads(zones.read_bytes())['channels']
            expected = 0 if channel in ('instagram_grid', 'full') else len(areas[channel]['zones'])
            self.assertEqual(expected, page.locator('.zone:visible').count())
            self.assertTrue(page.evaluate('document.documentElement.scrollWidth <= innerWidth'))
            page.keyboard.press('ArrowRight')
        page.keyboard.press('Tab')
        page.keyboard.press('Space')
        self.assertIn('Text scan unavailable', page.locator('.channels .vertical').inner_text())
        self.assertTrue(page.locator('.phone img:visible').get_attribute('alt').startswith('Vertical cover'))
        self.assertEqual([], self.requests)

    def test_all_states_and_disclosures_at_double_text(self):
        for i, state in enumerate(('Edit on hold', 'Checksums match', 'Check needed', 'Check needed', 'On hold')):
            page = self.open(i)
            self.assertEqual(state, page.locator('.status').text_content())
            self.assertIn('Approval and publication unchecked', page.locator('.scope').inner_text())
            self.assertTrue(page.locator('.scope').evaluate('e => e.getBoundingClientRect().bottom < innerHeight'))
            if i == 2:
                self.assertIn('Writer lock present', page.locator('main').inner_text())
                self.assertIn('Incomplete or changed files', page.locator('main').inner_text())
            self.assertEqual(['loaded'] * 3, page.evaluate('[...document.fonts].map(f => f.status)'))
            for button in page.locator('summary').all():
                button.click()
            for width in (320, 375, 390, 430, 768, 921, 1024, 1280, 1440, 1920):
                page.set_viewport_size({'width': width, 'height': 844})
                for scale in (100, 200):
                    with self.subTest(state=state, width=width, scale=scale):
                        clipped = page.evaluate("""scale => {
                          document.documentElement.style.fontSize = scale + '%'
                          const all = [...document.querySelectorAll('main, main *')]
                          return all.filter(e => {
                            const r = e.getBoundingClientRect()
                            return r.left < -1 || r.right > document.documentElement.clientWidth + 1 ||
                              (e.matches('summary') && (r.height < 44 || r.width < 44))
                          }).map(e=>e.tagName + '.' + e.className)
                        }""", scale)
                        self.assertEqual([], clipped)
                        self.assertEqual(0, page.evaluate('document.documentElement.scrollWidth - document.documentElement.clientWidth'))
            self.assertEqual([], self.requests)

    def test_jump_to_a_held_card_and_check_its_guides_without_scripts(self):
        sys.path.insert(0, str(ROOT / 'scripts'))
        import carousel_review
        group = self.root / 'slides'
        group.mkdir()
        paths = [group / f'{i}.png' for i in range(4)]
        for path in paths:
            Image.new('RGB', (1080, 1350), '#15524c').save(path)
        summary = {'deck_sha256': 'b' * 64, 'slides': [dict(sha256=pack_review.sha256_of(p)) for p in paths]}
        card = dict(size=[1080, 1350], headline_px=70, picture_pct=16, empty_rows_pct=23, smallest_body_ink_px=34)
        slide = dict(template='carousel-body', text={'glance': {'words': 'A <script> tag & a number'}})
        report = carousel_review.save(self.root / 'slides.html', paths, dict(set='synthetic', slides=[slide] * 4),
                                      summary, [card] * 4, ['card 2: type outside the margin'])
        self.documents.append(report.read_text(encoding='utf-8'))
        self.addCleanup(self.documents.pop)
        page = self.open(-1, scripts=False)
        self.assertEqual(page.locator('script').count(), 0)
        self.assertIn('A <script> tag', page.locator('.copy').first.inner_text())
        self.assertEqual('On hold', page.locator('.status').text_content())
        page.focus('#guides')
        page.keyboard.press('Space')
        for width in (320, 1280):
            page.set_viewport_size({'width': width, 'height': 720})
            page.evaluate("document.documentElement.style.fontSize='200%'")
            self.assertTrue(page.evaluate('document.documentElement.scrollWidth <= innerWidth'))
            self.assertEqual(page.locator('.margin').count(), 3)
            image = page.locator('#card-2 img').bounding_box()
            box = page.locator('#card-2 .margin').bounding_box()
            self.assertAlmostEqual((box['x'] - image['x']) / image['width'], 80 / 1080, places=3)
            self.assertAlmostEqual((box['y'] - image['y']) / image['height'], 80 / 1350, places=3)
        page.focus('#larger')
        page.keyboard.press('Space')
        self.assertGreater(page.locator('#card-2 img').bounding_box()['width'], image['width'])
        page.locator('nav a').nth(1).focus()
        page.keyboard.press('Enter')
        self.assertEqual(page.locator(':focus').get_attribute('id'), 'card-2')
        page.keyboard.press('Tab')
        page.keyboard.press('Enter')
        self.assertTrue(page.locator('#card-2 details').evaluate('e=>e.open'))
        page.keyboard.press('Tab')
        page.keyboard.press('Enter')
        self.assertEqual(page.locator(':focus').get_attribute('id'), 'overview')
        self.assertEqual([], self.requests)


if __name__ == '__main__':
    unittest.main()
