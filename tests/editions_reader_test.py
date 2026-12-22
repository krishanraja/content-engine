"""Exercise the September archive in a fresh browser, serving only checked-in files.

Run python tests/editions_reader_test.py after installing Playwright for Python
and Chromium. MYMU_BROWSER selects a system browser as in scripts/pages.
"""
import os
from pathlib import Path
import sys
import unittest
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
ARTICLE = ROOT / 'editions' / '2026-09-who-picks-your-ai' / 'index.html'
URL = 'http://localhost/' + ARTICLE.relative_to(ROOT).as_posix()
sys.path.insert(0, str(ROOT / 'scripts' / 'pages'))
import brand  # noqa: E402

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None


@unittest.skipIf(sync_playwright is None, 'Install Playwright to test the archive in a browser')
class EditionReader(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pw = sync_playwright().start()
        cls.addClassCleanup(pw.stop)
        cls.browser = pw.firefox.launch() if os.getenv('MYMU_BROWSER') == 'firefox' else brand.browser(pw)
        cls.addClassCleanup(cls.browser.close)

    def open_page(self, width=390, *, scripts=True, storage=True, motion='reduce'):
        errors = []

        def serve(route):
            url = urlparse(route.request.url)
            file = (ROOT / url.path.lstrip('/')).resolve()
            allowed = file == ARTICLE or (file.is_relative_to(ROOT / 'assets') and file.suffix in ('.ttf', '.svg'))
            if url.hostname != 'localhost' or not allowed or not file.is_file():
                errors.append(route.request.url)
                route.abort()
                return
            route.fulfill(path=file, content_type='text/html; charset=utf-8' if file == ARTICLE else None)

        page = self.browser.new_page(viewport={'width': width, 'height': 844}, java_script_enabled=scripts,
                                     is_mobile=width < 768 and self.browser.browser_type.name != 'firefox',
                                     reduced_motion=motion)
        self.addCleanup(self.assertEqual, errors, [])
        self.addCleanup(page.close)
        page.route('**/*', serve)
        page.on('pageerror', lambda error: errors.append(str(error)))
        if not storage:
            page.add_init_script("""Object.defineProperty(window, 'localStorage', {
                get() { throw new DOMException('Storage disabled', 'SecurityError') }
            })""")
        page.goto(URL)
        if scripts:
            page.evaluate('document.fonts.ready')
        return page

    def test_reflow_fonts_and_controls(self):
        for widths in [(320, 375, 390, 430), (768, 921, 1024, 1280, 1440, 1920)]:
            page = self.open_page(widths[0])
            self.assertTrue(page.evaluate('[...document.images].every(i => i.naturalWidth > 0)'))
            self.assertTrue(page.evaluate('[...document.fonts].every(f => f.status === "loaded")'))
            self.assertEqual(page.locator('.motion:visible').count(), 0)
            self.assertEqual(page.evaluate('document.getAnimations().length'), 0)
            page.locator('[data-ask=luna]').click()
            page.locator('[data-lane=fast]').click()
            page.locator('[data-ctx=long]').click()
            for width in widths:
                page.set_viewport_size({'width': width, 'height': 844})
                for scale in (100, 200):
                    with self.subTest(width=width, text=scale):
                        page.evaluate('n => document.documentElement.style.fontSize = n + "%"', scale)
                        self.assertEqual(page.evaluate('innerWidth'), width)
                        self.assertLessEqual(page.evaluate('document.documentElement.scrollWidth'), width)
                        # A decoration can cover a heading without causing horizontal scroll.
                        overlaps = page.evaluate("""() => {
                          const pairs = [['.hero-sticker','h1'], ['.menu .new','#menu-h'], ['.bet','#fork-vending']]
                          return pairs.filter(pair => {
                            const [a, b] = pair.map(s => document.querySelector(s).getBoundingClientRect())
                            return a.left < b.right && a.right > b.left && a.top < b.bottom && a.bottom > b.top
                          })
                        }""")
                        self.assertEqual(overlaps, [])
                        small = page.locator('button:visible, input[type=range], .fl').evaluate_all("""
                          els => els.filter(e => {
                            const r = e.getBoundingClientRect()
                            return r.width < 24 || r.height < 24
                          }).map(e => e.id || e.className)
                        """)
                        self.assertEqual(small, [])

    def test_byline_leads_to_the_two_distinct_verdicts_without_script(self):
        for scripts in (False, True):
            p = self.open_page(scripts=scripts)
            p.keyboard.press('Tab')
            p.keyboard.press('Tab')
            self.assertEqual(p.locator(':focus').get_attribute('href'), '#h-checked')
            p.keyboard.press('Enter')
            self.assertTrue(p.locator('#h-checked:focus').count())
            self.assertTrue(p.locator('#h-checked').evaluate('e => e.getBoundingClientRect().top < innerHeight'))
            self.assertEqual(['40', '18', '22', '0'], p.locator('.tally b').all_inner_texts())

    def test_reader_can_distinguish_paired_dates_models_and_prices(self):
        # Adjacent text in a flex row can read as "8 Aug 202512 Aug 2025".
        # Check the exposed reading order even when the controls cannot run.
        p = self.open_page(scripts=False)
        self.assertEqual(1, p.get_by_role('heading', name='Who picks your AI?', exact=True).count())
        groups = [
            ('.byline', ['By Krish Raja', '6 minute read']),
            ('.dates', ['8 Aug 2025', '12 Aug 2025']),
            ('.menu-row', ['GPT-6 Astra', '"Most capable model"', '$50.00']),
            ('.menu-row', ['GPT-6 Sol', 'A tier below Astra', '$10.00']),
            ('.menu-row', ['GPT-6 Luna', '"Most efficient model"', '$0.50']),
            ('.call-meta', ['Check back 30 Sept 2027', 'How sure we are: 75%']),
        ]
        for selector, labels in groups:
            with self.subTest(labels=labels):
                group = p.locator(selector).filter(has_text=labels[0])
                self.assertEqual(labels, group.get_by_role('paragraph').all_text_contents())

    def test_keyboard_through_the_counter_and_back_to_the_story(self):
        p = self.open_page()
        p.keyboard.press('Tab')
        self.assertTrue(p.locator('.skip:focus-visible').count())
        p.keyboard.press('Enter')
        p.keyboard.press('Tab')
        self.assertEqual(p.locator(':focus').get_attribute('data-then'), 'chocolate')
        p.keyboard.press('Space')
        self.assertIn('You got chocolate', p.locator('#then-out').inner_text())
        p.keyboard.press('Tab')
        p.keyboard.press('Tab')
        self.assertEqual(p.locator('.fl').count(), 40)
        self.assertTrue(p.locator('.fl:checked:focus-visible').count())
        p.keyboard.press('ArrowRight')
        self.assertEqual(p.locator('.fl:checked').get_attribute('aria-label'), 'Mini Brain Vanilla')
        p.keyboard.press('Tab')
        self.assertEqual(p.locator(':focus').get_attribute('data-size'), 'Small')
        p.keyboard.press('Enter')
        p.locator('#think').press('Space')
        p.locator('#order').press('Enter')
        message = p.locator('#readout').inner_text()
        self.assertIn('a small Mini Brain Vanilla with the thinking scoop', message)
        self.assertIn('no thinking scoop', message)
        for _ in range(2):
            p.locator('#order').press('Enter')
        self.assertIn('You got it.', p.locator('#readout').inner_text())
        self.assertEqual(p.locator('.fl.routed').count(), 0)
        p.locator('input[value=o1-preview]').press('Space')
        self.assertIn('You got o1-preview', p.locator('#pick24-out').inner_text())
        self.assertTrue(p.locator('input[value=auto]').is_disabled())
        p.locator('[data-gear=Sonnet]').press('Enter')
        self.assertIn('Sonnet, the middle one', p.locator('#gear-out').inner_text())

    def test_only_the_requested_answer_is_visible_and_announced(self):
        p = self.open_page(1280)
        self.assertEqual(p.locator('.bubble:visible').count(), 0)
        self.assertNotIn('Jefferson', p.locator('.ask').aria_snapshot())
        for count, name in enumerate(['luna', 'astra'], 1):
            button = p.locator(f'[data-ask={name}]')
            button.press('Enter')
            self.assertEqual(button.get_attribute('aria-expanded'), 'true')
            self.assertEqual(p.locator('.bubble:visible').count(), count)
            self.assertIn('Thomas Jefferson', p.locator('.ask').aria_snapshot())
        self.assertIn('100 times', p.locator('#ask-out').inner_text())
        p.locator('[data-frost=frosted]').press('Space')
        self.assertNotIn('GPT-5.4 mini', p.locator('#glass').aria_snapshot())
        p.locator('[data-frost=clear]').press('Space')
        self.assertIn('GPT-5.4 mini', p.locator('#glass').aria_snapshot())

    def test_bill_and_all_price_combinations(self):
        p = self.open_page()
        self.assertEqual(p.locator('#bill-v').inner_text(), '$900m')
        # A $5m step must stay visible even above a billion dollars.
        totals = p.evaluate("""() => {
          const staff = document.querySelector('#staff')
          const result = []
          for (let n = 500; n <= 200000; n += 500) {
            staff.value = n
            staff.dispatchEvent(new Event('input'))
            result.push([document.querySelector('#bill-v').textContent, staff.getAttribute('aria-valuetext')])
          }
          return result
        }""")
        for n, (total, spoken) in enumerate(totals, 1):
            million = n * 5
            self.assertEqual(total, f'${million}m' if million < 1000 else f'${million / 1000:g}bn')
            self.assertEqual(spoken, f'{n * 500:,} workers, ${million * 1_000_000:,} a year')
        announcement = p.locator('.menu [aria-live="polite"][aria-atomic="true"]')
        self.assertEqual(announcement.text_content(), '')
        for lane, factor in [('standard', 1), ('fast', 2), ('batch', .5)]:
            p.locator(f'[data-lane={lane}]').press('Enter')
            for context, multiplier in [('short', 1), ('long', 1.5)]:
                p.locator(f'[data-ctx={context}]').press('Enter')
                amounts = p.locator('[data-m]').all_text_contents()
                self.assertEqual([float(v.removeprefix('$')) for v in amounts],
                                 [n * factor * multiplier for n in (50, 10, .50)])
                self.assertEqual(announcement.text_content(),
                                 f'GPT-6 Astra {amounts[0]}. GPT-6 Sol {amounts[1]}. GPT-6 Luna {amounts[2]}.')

    def test_new_and_returning_readers_cannot_change_the_approved_prediction(self):
        p = self.open_page()
        self.assertEqual(p.evaluate('localStorage.length'), 0)
        choice = p.locator('.mine').nth(1)
        choice.press('Enter')
        p.locator('#mine-conf').press('ArrowRight')
        p.reload()
        self.assertEqual(choice.get_attribute('aria-pressed'), 'true')
        self.assertIn('The Secret Menu', p.locator('#your-pick').inner_text())
        self.assertEqual(p.locator('#mine-conf').get_attribute('aria-valuetext'), '55%')
        self.assertIn('How sure we are: 75%', p.locator('.call-card').text_content())
        p.evaluate("""localStorage.setItem('myu-p2-fork','<b>unknown</b>')
                      localStorage.setItem('myu-p2-conf','-10')""")
        p.reload()
        self.assertEqual(p.locator('#your-pick b').text_content(), 'make your mind up')
        self.assertEqual(p.locator('#mine-n').text_content(), '50%')
        self.assertEqual(p.locator('.mine[aria-pressed=true]').count(), 0)

    def test_motion_storage_and_script_fallbacks(self):
        p = self.open_page(storage=False, motion='no-preference')
        p.locator('.motion').first.press('Space')
        states = 'els => els.map(e => getComputedStyle(e).animationPlayState)'
        self.assertEqual(p.locator('.marquee-track').evaluate_all(states), ['paused'] * 2)
        p.locator('.motion').last.press('Enter')
        self.assertEqual(p.locator('.marquee-track').evaluate_all(states), ['running'] * 2)
        p.locator('.mine').last.press('Space')
        self.assertIn('The Group Project', p.locator('#your-pick').inner_text())
        p.locator('#mine-conf').press('End')
        self.assertEqual(p.locator('#mine-n').text_content(), '100%')
        static = self.open_page(scripts=False)
        self.assertEqual(static.locator('button:visible, input:visible').count(), 0)
        self.assertIn('How sure we are: 75%', static.locator('main').text_content())
        self.assertEqual(static.locator('.sources a:visible').count(), 11)


if __name__ == '__main__':
    unittest.main()
