"""The Library page draws a story pack's own numbers and pictures on the cards and data devices make_piece.py fills
(render.py --carousel-pack: "data", "content", "images"), and the template's own when a pack gives none. This opens
docs/ve/cards/library/library.html in Chromium, so it is skipped where Playwright or its browser is absent; it draws
with the Library's own page and never signs, exports or approves anything. Synthetic words and pictures only."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
LIBRARY = ROOT / 'docs' / 've' / 'cards' / 'library'
ITEMS = {i['id']: i for i in json.loads((LIBRARY / 'library.json').read_text(encoding='utf-8'))['items']}


def browser():
    if not importlib.util.find_spec('playwright'):
        return None, None
    from playwright.sync_api import sync_playwright
    engine = sync_playwright().start()
    try:
        return engine, engine.chromium.launch(channel='chromium', headless=True,
                                              args=['--disable-background-networking', '--allow-file-access-from-files'])
    except Exception:  # no browser on this machine
        engine.stop()
        return None, None


class PackDataTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine, cls.browser = browser()
        if cls.browser is None:
            raise unittest.SkipTest('Playwright and its Chromium are not on this machine')
        from PIL import Image
        cls.tmp = tempfile.TemporaryDirectory()
        folder = Path(cls.tmp.name)
        Image.new('RGB', (1600, 1600), (40, 120, 200)).save(folder / 'thing.png')
        Image.new('RGB', (1000, 600), 'white').save(folder / 'proof.png')
        cls.thing, cls.proof = (folder / 'thing.png').as_uri(), (folder / 'proof.png').as_uri()

    @classmethod
    def tearDownClass(cls):
        if getattr(cls, 'browser', None):
            cls.browser.close()
            cls.engine.stop()
            cls.tmp.cleanup()

    def draw(self, template, pack=None):
        """(the text lines drawn, the page's markup) for one template, with a pack's bindings or none."""
        item = ITEMS[template]
        page = self.browser.new_page(viewport={'width': item['width'], 'height': item['height']}, device_scale_factor=1, offline=True)
        try:
            if pack:
                page.add_init_script('Object.assign(window,' + json.dumps(pack) + ')')
            page.goto(f"{(LIBRARY / 'library.html').as_uri()}?item={template}")
            page.evaluate('window.ready')
            return (page.evaluate("[...document.querySelectorAll('main svg text')].map(t=>t.textContent)"),
                    page.evaluate("document.querySelector('main').innerHTML"))
        finally:
            page.close()

    def test_the_number_post_draws_the_pieces_axis_and_the_templates_without_one(self):
        words = {'label_1': 'Share of teams', 'headline_1': '60 %', 'label_4': 'Example Lab survey'}
        lines, markup = self.draw('social-number', {'libraryContent': {'social-number': words}, 'libraryData': {
            'social-number': {'threshold-axis': {'ticks': ['0 %', '20 %', '40 %', '60 %'], 'source': 'maker'}}}})
        self.assertEqual(lines[2:6], ['0 %', '20 %', '40 %', '60 %'])
        # The alignment and spacing gates still find each tick by the template's own name.
        for name in ('0 s', '10 s', '20 s', 'threshold tick'):
            self.assertIn(f'data-align-name="{name}"', markup)
        lines, _ = self.draw('social-number')
        self.assertEqual(lines[2:6], ['0 s', '10 s', '20 s', '30 s'])

    def test_a_scale_and_a_timeline_draw_the_pieces_labels(self):
        lines, _ = self.draw('newsletter-figure-scale', {'libraryData': {'newsletter-figure-scale': {'scale': {'ticks': ['$0', '$5', '$10', '$15']}}}})
        self.assertEqual(lines[2:6], ['$0', '$5', '$10', '$15'])
        lines, markup = self.draw('newsletter-figure-timeline', {'libraryData': {'newsletter-figure-timeline': {'timeline': {'start': '2019', 'end': '2026'}}}})
        self.assertEqual(lines[1:3], ['2019', '2026'])
        self.assertIn('data-align-name="0:30"', markup)
        self.assertEqual(self.draw('newsletter-figure-timeline')[0][1:3], ['0:00', '0:30'])

    def test_two_meters_draw_the_pieces_bar_counts(self):
        words = {'label_1': 'Why 1 of 3', 'headline_2': 'Why 1', 'headline_1': 'Why so few?', 'label_t1': '12 teams asked', 'label_t2': '3 said yes'}
        _, sample = self.draw('carousel-why-1', {'libraryContent': {'carousel-why-1': words}, 'libraryData': {
            'carousel-why-1': {'meter': [{'count': 20, 'played': 20}, {'count': 5, 'played': 5}]}}})
        _, own = self.draw('carousel-why-1', {'libraryContent': {'carousel-why-1': words}, 'libraryData': {
            'carousel-why-1': {'meter': [{'count': 12, 'played': 12}, {'count': 3, 'played': 3}]}}})
        # 20 and 5 bars are the template's own counts; 12 and 3 are ten bars fewer.
        self.assertEqual(sample.count('<rect') - own.count('<rect'), 10)

    def test_the_evidence_card_crops_the_pieces_own_proof(self):
        words = {'label_1': 'Why 3 of 3', 'headline_2': 'Why 3', 'headline_1': 'Who said so?', 'label_m1': '0 sec', 'label_m2': '12 sec'}
        _, markup = self.draw('carousel-why-3', {
            'libraryContent': {'carousel-why-3': words},
            'libraryEvidence': {'screenshots': {'piece-proof': {'name': 'Proof', 'source': 'Example Lab', 'src': self.proof,
                                                                'size': [1000, 600], 'crops': [[0, 0, 1000, 600]]}}},
            'libraryData': {'carousel-why-3': {'evidence': {'value': 'piece-proof', 'crop': [100, 200, 800, 100], 'highlights': [[300, 220, 200, 50]]},
                                               'meter': [{'count': 12, 'played': 0}]}}})
        self.assertIn('viewBox="100 200 800 100"', markup)
        self.assertIn(f'href="{self.proof}" width="1000" height="600"', markup)

    def test_a_single_card_takes_the_storys_credited_picture_and_refuses_one_without_a_credit(self):
        words = {'social-meme': {'headline_1': 'When you realise the meeting was an email:'}}
        record = {'src': self.thing, 'source': 'https://example.com/report', 'credit': 'Example Lab'}
        lines, markup = self.draw('social-meme', {'libraryContent': words, 'libraryImages': {'social-meme': {'photo_1': record}}})
        self.assertEqual(' '.join(lines), 'When you realise the meeting was an email:')
        self.assertIn(self.thing, markup)
        with self.assertRaisesRegex(Exception, 'needs the original photograph and credit'):
            self.draw('social-meme', {'libraryContent': words, 'libraryImages': {'social-meme': {'photo_1': {'src': self.thing}}}})


if __name__ == '__main__':
    unittest.main()
