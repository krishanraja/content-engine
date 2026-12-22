"""Keyboard, no-script and reflow checks for the editor's private review."""
from datetime import date
import os
from pathlib import Path
import sys
import tempfile
import unittest

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
from post_pack_recovery_test import rehearse, ROOT  # noqa: E402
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


if __name__ == '__main__':
    unittest.main()
